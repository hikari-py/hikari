# Copyright (c) 2020 Nekokatt
# Copyright (c) 2021-present davfsa
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
"""A base implementation for an event manager."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("EventManagerBase", "EventStream", "filtered", "raw_consumer")

import asyncio
import dataclasses
import inspect
import itertools
import logging
import sys
import types
import typing
import warnings
import weakref

from hikari import errors
from hikari import iterators
from hikari.api import config
from hikari.api import event_manager as event_manager_
from hikari.events import base_events
from hikari.events import shard_events
from hikari.internal import data_binding
from hikari.internal import fast_protocol
from hikari.internal import typing_extensions
from hikari.internal import ux

if typing.TYPE_CHECKING:
    from typing import Self

    import msgspec

    from hikari import intents as intents_
    from hikari.api import event_factory as event_factory_
    from hikari.api import shard as gateway_shard

    _ConsumerT = typing.Callable[[gateway_shard.GatewayShard, data_binding.JSONObject | msgspec.Raw], None]
    _ListenerMapT = dict[type[base_events.EventT], list[event_manager_.CallbackT[base_events.EventT]]]
    _WaiterT = tuple[event_manager_.PredicateT[base_events.EventT] | None, "asyncio.Future[base_events.EventT]"]
    _WaiterMapT = dict[type[base_events.EventT], set[_WaiterT[base_events.EventT]]]

    _EventManagerBaseT = typing.TypeVar("_EventManagerBaseT", bound="EventManagerBase")
    _UnboundMethodT = typing.Callable[[_EventManagerBaseT, gateway_shard.GatewayShard, data_binding.JSONObject], None]


_UNIONS = frozenset((typing.Union, types.UnionType))
_LOGGER: typing.Final[logging.Logger] = logging.getLogger("hikari.event_manager")


if sys.version_info >= (3, 14):

    def _create_listener_task(coro: typing.Coroutine[typing.Any, typing.Any, None], name: str) -> asyncio.Task[None]:
        return asyncio.create_task(coro, name=name, eager_start=True)

else:

    def _create_listener_task(coro: typing.Coroutine[typing.Any, typing.Any, None], name: str) -> asyncio.Task[None]:
        return asyncio.create_task(coro, name=name)


@typing.runtime_checkable
class _FilteredMethodT(fast_protocol.FastProtocolChecking, typing.Protocol):
    __slots__: typing.Sequence[str] = ()

    def __call__(self, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject) -> None:
        raise NotImplementedError

    @property
    def __cache_components__(self) -> config.CacheComponents:
        raise NotImplementedError

    @property
    def __events_bitmask__(self) -> int:
        raise NotImplementedError

    @property
    def __accepts_raw__(self) -> bool:
        raise NotImplementedError


def _generate_weak_listener(
    reference: weakref.WeakMethod[typing.Any],
) -> typing.Callable[[base_events.Event], typing.Coroutine[typing.Any, typing.Any, None]]:
    async def call_weak_method(event: base_events.Event) -> None:
        method = reference()
        if method is None:
            msg = "dead weak referenced subscriber method cannot be executed, try actually closing your event streamers"
            raise TypeError(msg)

        await method(event)

    return call_weak_method


class EventStream(event_manager_.EventStream[base_events.EventT]):
    """An implementation of an event [`hikari.api.event_manager.EventStream`][] class.

    !!! note
        While calling [`hikari.impl.event_manager_base.EventStream.filter`][] on an active "opened" event stream
        will return a wrapping lazy iterator, calling it on an inactive "closed"
        event stream will return the event stream and add the given predicates
        to the streamer.
    """

    __slots__: typing.Sequence[str] = (
        "__weakref__",
        "_active",
        "_event",
        "_event_manager",
        "_event_type",
        "_filters",
        "_limit",
        "_queue",
        "_registered_listener",
        "_timeout",
    )

    __weakref__: weakref.ref[EventStream[base_events.EventT]] | None

    def __init__(
        self,
        event_manager: event_manager_.EventManager,
        event_type: type[base_events.EventT],
        *,
        timeout: float | None,
        limit: int | None = None,
    ) -> None:
        self._active = False
        self._event: asyncio.Event | None = None
        self._event_manager = event_manager
        self._event_type = event_type
        self._filters: iterators.All[base_events.EventT] = iterators.All(())
        self._limit = limit
        self._queue: list[base_events.EventT] = []
        self._registered_listener: (
            typing.Callable[[base_events.EventT], typing.Coroutine[typing.Any, typing.Any, None]] | None
        ) = None
        # The registered wrapping function for the weak ref to this class's _listener method.
        self._timeout = timeout

    @typing_extensions.override
    def __enter__(self) -> Self:
        self.open()
        return self

    @typing_extensions.override
    def __exit__(
        self, exc_type: type[BaseException] | None, exc_val: BaseException | None, exc_tb: types.TracebackType | None
    ) -> None:
        self.close()

    @typing_extensions.override
    async def __anext__(self) -> base_events.EventT:
        if not self._active:
            msg = "stream must be started with before entering it"
            raise TypeError(msg)

        while not self._queue:
            if not self._event:
                self._event = asyncio.Event()

            try:
                async with asyncio.timeout(self._timeout):
                    await self._event.wait()
            except TimeoutError:
                raise StopAsyncIteration from None

            self._event.clear()

        return self._queue.pop(0)

    @typing_extensions.override
    def __await__(self) -> typing.Generator[None, None, typing.Sequence[base_events.EventT]]:
        return self._await_all().__await__()

    def __del__(self) -> None:
        # For the sake of protecting highly intelligent people who forget to close this, we register the event listener
        # with a weakref then try to close this on deletion. While this may lead to their consoles being spammed, this
        # is a small price to pay as it'll be way more obvious what's wrong than if we just left them with a vague
        # ominous memory leak.
        if self._active:
            _LOGGER.warning("active %r streamer fell out of scope before being closed", self._event_type.__name__)
            self.close()

    async def _await_all(self) -> typing.Sequence[base_events.EventT]:
        self.open()
        result = [event async for event in self]
        self.close()
        return result

    async def _listener(self, event: base_events.EventT) -> None:
        if not self._filters(event) or (self._limit is not None and len(self._queue) >= self._limit):
            return

        self._queue.append(event)
        if self._event:
            self._event.set()

    @typing_extensions.override
    def close(self) -> None:
        if self._active and self._registered_listener is not None:
            try:
                self._event_manager.unsubscribe(self._event_type, self._registered_listener)
            except ValueError:
                pass

            self._registered_listener = None

        self._active = False

    @typing_extensions.override
    def filter(
        self, *predicates: tuple[str, typing.Any] | typing.Callable[[base_events.EventT], bool], **attrs: object
    ) -> Self:
        filter_ = self._map_predicates_and_attr_getters("filter", *predicates, **attrs)
        if self._active:
            self._queue = [entry for entry in self._queue if filter_(entry)]

        self._filters |= filter_
        return self

    @typing_extensions.override
    def open(self) -> None:
        if not self._active:
            # For the sake of protecting highly intelligent people who forget to close this, we register the event
            # listener with a weakref then try to close this on deletion. While this may lead to their consoles being
            # spammed, this is a small price to pay as it'll be way more obvious what's wrong than if we just left them
            # with a vague ominous memory leak.
            reference = weakref.WeakMethod(self._listener)
            listener = _generate_weak_listener(reference)
            self._registered_listener = listener
            self._event_manager.subscribe(self._event_type, listener)
            self._active = True


def _assert_is_listener(parameters: typing.Iterator[inspect.Parameter], /) -> None:
    if next(parameters, None) is None:
        msg = "Event listener must have one positional argument for the event object."
        raise TypeError(msg)

    if any(param.default is inspect.Parameter.empty for param in parameters):
        msg = "Only the first argument for a listener can be required, the event argument."
        raise TypeError(msg)


def filtered(
    event_types: type[base_events.Event] | typing.Sequence[type[base_events.Event]],
    cache_components: config.CacheComponents = config.CacheComponents.NONE,
    /,
    *,
    accepts_raw: bool = False,
) -> typing.Callable[[_UnboundMethodT[_EventManagerBaseT]], _UnboundMethodT[_EventManagerBaseT]]:
    """Add metadata to a consumer method to indicate when it should be unmarshalled and dispatched.

    Parameters
    ----------
    event_types
        Types of the events this raw consumer method may dispatch.
        This may either be a singular type of a sequence of types.
    cache_components
        Bitfield of the cache components this event may make altering calls to.
    accepts_raw
        Whether the consumer can take the undecoded [`msgspec.Raw`][] payload, letting it decode the
        bytes straight into models instead of going through a dict.
    """
    if isinstance(event_types, typing.Sequence):
        # dict.fromkeys is used to remove any duplicate entries here
        event_types = tuple(dict.fromkeys(itertools.chain.from_iterable(e.dispatches() for e in event_types)))

    else:
        event_types = event_types.dispatches()

    bitmask = 0
    for event_type in event_types:
        bitmask |= event_type.bitmask()

    # https://github.com/python/mypy/issues/2087
    def decorator(method: _UnboundMethodT[_EventManagerBaseT], /) -> _UnboundMethodT[_EventManagerBaseT]:
        method.__cache_components__ = cache_components  # type: ignore[attr-defined]
        method.__events_bitmask__ = bitmask  # type: ignore[attr-defined]
        method.__accepts_raw__ = accepts_raw  # type: ignore[attr-defined]
        assert isinstance(method, _FilteredMethodT), "Incorrect attribute(s) set for a filtered method"
        return method  # type: ignore[unreachable]

    return decorator


def raw_consumer(method: _UnboundMethodT[_EventManagerBaseT], /) -> _UnboundMethodT[_EventManagerBaseT]:
    """Mark a consumer method as able to take the undecoded [`msgspec.Raw`][] payload.

    This is for consumers that do their own filtering instead of using
    [`hikari.impl.event_manager_base.filtered`][].
    """
    method.__accepts_raw__ = True  # type: ignore[attr-defined]
    return method


@dataclasses.dataclass(slots=True)
class _Consumer:
    callback: _ConsumerT
    """The callback function for this consumer."""

    events_bitmask: int
    """The registered events bitmask."""

    is_caching: bool
    """Cached value of whether or not this consumer is making cache calls in the current env."""

    accepts_raw: bool = False
    """Whether the callback can take the undecoded [`msgspec.Raw`][] payload."""

    listener_group_count: int = dataclasses.field(init=False, default=0)
    """The number of listener groups registered to this consumer."""

    waiter_group_count: int = dataclasses.field(init=False, default=0)
    """The number of waiters groups registered to this consumer."""

    @property
    def is_enabled(self) -> bool:
        return self.is_caching or self.listener_group_count > 0 or self.waiter_group_count > 0


class EventManagerBase(event_manager_.EventManager):
    """Provides functionality to consume and dispatch events.

    Specific event handlers should be in functions named `on_xxx` where `xxx`
    is the raw event name being dispatched in lower-case.
    """

    __slots__: typing.Sequence[str] = (
        "_consumers",
        "_dispatched_tasks",
        "_event_factory",
        "_intents",
        "_listeners",
        "_waiters",
    )

    def __init__(
        self,
        event_factory: event_factory_.EventFactory,
        intents: intents_.Intents,
        *,
        cache_components: config.CacheComponents = config.CacheComponents.NONE,
    ) -> None:
        self._consumers: dict[str, _Consumer] = {}
        self._event_factory = event_factory
        self._intents = intents
        self._listeners: _ListenerMapT[base_events.Event] = {}
        self._waiters: _WaiterMapT[base_events.Event] = {}
        self._dispatched_tasks: set[asyncio.Task[None]] = set()

        for name, member in inspect.getmembers(self):
            if name.startswith("on_"):
                event_name = name[3:]
                if isinstance(member, _FilteredMethodT):
                    caching = (member.__cache_components__ & cache_components) != 0

                    # Consumers that don't accept raw payloads are never given one.
                    callback = typing.cast("_ConsumerT", member)
                    self._consumers[event_name] = _Consumer(
                        callback, member.__events_bitmask__, caching, member.__accepts_raw__
                    )

                else:
                    self._consumers[event_name] = _Consumer(
                        member, -1, cache_components != cache_components.NONE, getattr(member, "__accepts_raw__", False)
                    )

    def _increment_listener_group_count(
        self, event_type: type[base_events.Event], count: typing.Literal[-1, 1]
    ) -> None:
        event_bitmask = event_type.bitmask()
        for consumer in self._consumers.values():
            if (consumer.events_bitmask & event_bitmask) == event_bitmask:
                consumer.listener_group_count += count

    def _increment_waiter_group_count(self, event_type: type[base_events.Event], count: typing.Literal[-1, 1]) -> None:
        event_bitmask = event_type.bitmask()
        for consumer in self._consumers.values():
            if (consumer.events_bitmask & event_bitmask) == event_bitmask:
                consumer.waiter_group_count += count

    def _enabled_for_event(self, event_type: type[base_events.Event], /) -> bool:
        for cls in event_type.dispatches():
            if cls in self._listeners or cls in self._waiters:
                return True

        return False

    def _check_event(self, event_type: type[typing.Any], nested: int) -> None:
        # Extract the underlying type from generics
        if (origin_type := typing.get_origin(event_type)) is not None:
            event_type = origin_type

        try:
            is_event = issubclass(event_type, base_events.Event)
        except TypeError:
            is_event = False

        if not is_event:
            msg = "'event_type' is a non-Event type"
            raise TypeError(msg)

        # Collection of combined bitfield combinations of intents that
        # could be enabled to receive this event.
        expected_intent_groups = base_events.get_required_intents_for(event_type)

        if expected_intent_groups:
            for expected_intent_group in expected_intent_groups:
                if (self._intents & expected_intent_group) == expected_intent_group:
                    break
            else:
                expected_intents_str = ", ".join(map(str, expected_intent_groups))

                warnings.warn(
                    f"You have tried to listen to {event_type.__name__}, but this will only ever be triggered if "
                    f"you enable one of the following intents: {expected_intents_str}.",
                    category=errors.MissingIntentWarning,
                    stacklevel=nested + 3,
                )

    @typing_extensions.override
    def consume_raw_event(
        self, event_name: str, shard: gateway_shard.GatewayShard, payload: data_binding.JSONObject | msgspec.Raw
    ) -> None:
        consumer = self._consumers.get(event_name.lower())

        if self._enabled_for_event(shard_events.ShardPayloadEvent):
            payload = data_binding.load_json_object(payload)
            payload_event = self._event_factory.deserialize_shard_payload_event(shard, payload, name=event_name)
            self.dispatch(payload_event)

        if consumer is None:
            raise KeyError(event_name.lower())

        if not consumer.is_enabled:
            name = consumer.callback.__name__
            _LOGGER.log(
                ux.TRACE, "Skipping raw dispatch for %s due to lack of any registered listeners or cache need", name
            )
            return

        if not consumer.accepts_raw:
            payload = data_binding.load_json_object(payload)

        try:
            consumer.callback(shard, payload)
        except errors.UnrecognisedEntityError:
            _LOGGER.debug("Event referenced an unrecognised entity, discarding")
        except Exception as ex:  # noqa: BLE001 - Do not catch blind exception
            asyncio.get_running_loop().call_exception_handler(
                {
                    "message": "Exception occurred in raw event dispatch conduit",
                    "payload": payload,
                    "exception": ex,
                    "task": asyncio.current_task(),
                }
            )

    # Yes, this is not generic. The reason for this is MyPy complains about
    # using ABCs that are not concrete in generic types passed to functions.
    # For the sake of UX, I will check this at runtime instead and let the
    # user use a static type checker.
    @typing_extensions.override
    def subscribe(
        self, event_type: type[typing.Any], callback: event_manager_.CallbackT[typing.Any], *, _nested: int = 0
    ) -> None:
        if not (
            inspect.iscoroutinefunction(callback)
            or inspect.iscoroutinefunction(
                getattr(callback, "__call__", None)  # noqa: B004 - False positive
            )
        ):
            msg = "Cannot subscribe a non-coroutine function callback"
            raise TypeError(msg)

        # [`_nested`][] is used to show the correct source code snippet if an intent
        # warning is triggered.
        self._check_event(event_type, _nested)

        _LOGGER.debug(
            "subscribing callback 'async def %s%s' to event-type %s.%s",
            getattr(callback, "__name__", "<anon>"),
            inspect.signature(callback),
            event_type.__module__,
            event_type.__qualname__,
        )

        try:
            self._listeners[event_type].append(callback)
        except KeyError:
            self._listeners[event_type] = [callback]
            self._increment_listener_group_count(event_type, 1)

    @typing_extensions.override
    def get_listeners(
        self, event_type: type[base_events.EventT], /, *, polymorphic: bool = True
    ) -> typing.Collection[event_manager_.CallbackT[base_events.EventT]]:
        if polymorphic:
            listeners: list[event_manager_.CallbackT[base_events.EventT]] = []
            for event in event_type.dispatches():
                if subscribed_listeners := self._listeners.get(event):
                    listeners.extend(subscribed_listeners)

            return listeners

        if items := self._listeners.get(event_type):
            return items.copy()

        return ()

    # Yes, this is not generic. The reason for this is MyPy complains about
    # using ABCs that are not concrete in generic types passed to functions.
    # For the sake of UX, I will check this at runtime instead and let the
    # user use a static type checker.
    @typing_extensions.override
    def unsubscribe(self, event_type: type[typing.Any], callback: event_manager_.CallbackT[typing.Any]) -> None:
        if listeners := self._listeners.get(event_type):
            _LOGGER.debug(
                "unsubscribing callback %s%s from event-type %s.%s",
                getattr(callback, "__name__", "<anon>"),
                inspect.signature(callback),
                event_type.__module__,
                event_type.__qualname__,
            )
            listeners.remove(callback)
            if not listeners:
                del self._listeners[event_type]
                self._increment_listener_group_count(event_type, -1)

    @typing_extensions.override
    def listen(
        self, *event_types: type[base_events.EventT]
    ) -> typing.Callable[[event_manager_.CallbackT[base_events.EventT]], event_manager_.CallbackT[base_events.EventT]]:
        def decorator(
            callback: event_manager_.CallbackT[base_events.EventT],
        ) -> event_manager_.CallbackT[base_events.EventT]:
            # Avoid resolving forward references in the function's signature if
            # event_type was explicitly provided as this may lead to errors.
            if event_types:
                _assert_is_listener(iter(inspect.signature(callback).parameters.values()))
                resolved_types = event_types

            else:
                signature = inspect.signature(callback, eval_str=True)
                params = signature.parameters.values()
                _assert_is_listener(iter(params))
                event_param = next(iter(params))
                annotation = event_param.annotation

                if annotation is event_param.empty:
                    msg = "Must provide the event type in the @listen decorator or as a type hint!"
                    raise TypeError(msg)

                if typing.get_origin(annotation) in _UNIONS:
                    # Resolve the types inside the union
                    resolved_types = typing.get_args(annotation)
                else:
                    # Just pass back the annotation
                    resolved_types = (annotation,)

            for resolved_type in resolved_types:
                self.subscribe(resolved_type, callback, _nested=1)

            return callback

        return decorator

    @typing.overload
    def dispatch(self, event: base_events.Event, *, return_tasks: typing.Literal[False] = False) -> None: ...

    @typing.overload
    def dispatch(
        self, event: base_events.Event, *, return_tasks: typing.Literal[True] = True
    ) -> asyncio.Future[typing.Any]: ...

    @typing.overload
    def dispatch(
        self, event: base_events.Event, *, return_tasks: bool = False
    ) -> asyncio.Future[typing.Any] | None: ...

    @typing_extensions.override
    def dispatch(  # noqa: PLR0912 - Too many branches
        self, event: base_events.Event, *, return_tasks: bool = False
    ) -> asyncio.Future[typing.Any] | None:
        tasks: list[asyncio.Task[None]] = []

        for cls in event.dispatches():
            if cls in self._listeners:
                for c in self._listeners[cls]:
                    task = _create_listener_task(
                        self._invoke_callback(c, event), name=f"handler '{c.__name__}' for '{type(event).__name__}'"
                    )

                    if return_tasks:
                        tasks.append(task)
                    elif not task.done():
                        self._dispatched_tasks.add(task)
                        task.add_done_callback(self._dispatched_tasks.discard)

            if cls not in self._waiters:
                continue

            waiter_set = self._waiters[cls]
            for waiter in tuple(waiter_set):
                predicate, future = waiter
                if not future.done():
                    try:
                        if predicate and not predicate(event):
                            continue
                    # We need to use a blind except here as it is a user provided predicate
                    except Exception as ex:  # noqa: BLE001
                        future.set_exception(ex)
                    else:
                        future.set_result(event)

                waiter_set.remove(waiter)

            if not waiter_set:
                del self._waiters[cls]
                self._increment_waiter_group_count(cls, -1)

        if return_tasks:
            return asyncio.gather(*tasks)

        return None

    @typing_extensions.override
    def stream(
        self, event_type: type[base_events.EventT], /, timeout: float | None, limit: int | None = None
    ) -> event_manager_.EventStream[base_events.EventT]:
        self._check_event(event_type, 1)
        return EventStream(self, event_type, timeout=timeout, limit=limit)

    @typing_extensions.override
    async def wait_for(
        self,
        event_type: type[base_events.EventT],
        /,
        timeout: float | None,  # noqa: ASYNC109
        predicate: event_manager_.PredicateT[base_events.EventT] | None = None,
    ) -> base_events.EventT:
        self._check_event(event_type, 1)

        future: asyncio.Future[base_events.EventT] = asyncio.get_running_loop().create_future()

        waiter_set: typing.MutableSet[_WaiterT[base_events.Event]]
        try:
            waiter_set = self._waiters[event_type]
        except KeyError:
            waiter_set = set()
            self._waiters[event_type] = waiter_set
            self._increment_waiter_group_count(event_type, 1)

        pair = (predicate, future)

        waiter_set.add(pair)  # type: ignore[arg-type]
        try:
            async with asyncio.timeout(timeout):
                return await future
        except TimeoutError:
            waiter_set.remove(pair)  # type: ignore[arg-type]
            if not waiter_set:
                del self._waiters[event_type]
                self._increment_waiter_group_count(event_type, -1)

            raise

    async def _invoke_callback(
        self, callback: event_manager_.CallbackT[base_events.EventT], event: base_events.EventT
    ) -> None:
        try:
            await callback(event)
        except Exception as ex:
            # Skip the first frame in logs if it exists, as it means it wasn't our fault
            trio: tuple[type[Exception], Exception, types.TracebackType | None] | Exception
            trio = (type(ex), ex, ex.__traceback__.tb_next) if ex.__traceback__ else ex

            if base_events.is_no_recursive_throw_event(event):
                _LOGGER.exception(
                    "an exception occurred handling an event (%s), but it has been ignored", type(event).__name__
                )
            else:
                exception_event = base_events.ExceptionEvent(exception=ex, failed_event=event, failed_callback=callback)

                log = _LOGGER.debug if self.get_listeners(type(exception_event), polymorphic=True) else _LOGGER.error
                log("an exception occurred handling an event (%s)", type(event).__name__, exc_info=trio)
                self.dispatch(exception_event)
