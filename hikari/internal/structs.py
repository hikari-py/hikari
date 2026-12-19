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
"""Base classes and decoding helpers for msgspec-backed models."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "APP_FIELD",
    "ABCStructMeta",
    "AppAware",
    "DecodeContext",
    "Model",
    "convert",
    "current_context",
    "dec_hook",
    "load",
    "retype",
    "tag_type_field",
)

import abc
import contextvars
import copy
import operator
import typing

import msgspec

from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from typing import Self

    from hikari import snowflakes
    from hikari import traits
    from hikari.internal import data_binding

    _T = typing.TypeVar("_T")


@typing.dataclass_transform(field_specifiers=(msgspec.field,), frozen_default=True, kw_only_default=True)
class ABCStructMeta(abc.ABCMeta, msgspec.StructMeta):
    """Metaclass that lets Structs implement [`abc.ABC`][] interfaces."""


_SKIP_DEEP_COPY: typing.Final[frozenset[str]] = frozenset(("app", "shard"))


class Model(msgspec.Struct, metaclass=ABCStructMeta, frozen=True, kw_only=True):
    """Base for all frozen models.

    Subclasses must pass `kw_only=True` too: msgspec and mypy only apply it to the class it is set on.
    """

    __repr_fields__: typing.ClassVar[tuple[str, ...] | None] = None
    """Fields to include in the repr. [`None`][] means all fields except `app`."""

    @typing.final
    @typing_extensions.override
    def __repr__(self) -> str:
        names = self.__repr_fields__
        if names is None:
            names = tuple(name for name in self.__struct_fields__ if name != "app")
        args = ", ".join(f"{name}={getattr(self, name)!r}" for name in names)
        return f"{type(self).__name__}({args})"

    def __deepcopy__(self, memo: dict[int, typing.Any]) -> Self:
        # Like the old attrs models: the app and shard are shared, not copied.
        copied = copy.copy(self)
        memo[id(self)] = copied
        for name in self.__struct_fields__:
            if name not in _SKIP_DEEP_COPY:
                msgspec.structs.force_setattr(copied, name, copy.deepcopy(getattr(self, name), memo))
        return copied

    def replace(self, **changes: object) -> Self:
        """Return a copy of this model with the given fields changed."""
        return msgspec.structs.replace(self, **changes)


class DecodeContext(typing.NamedTuple):
    """Values that models fill in during decoding because the payload doesn't carry them."""

    app: traits.RESTAware
    guild_id: snowflakes.Snowflake | None = None


_CONTEXT: contextvars.ContextVar[DecodeContext] = contextvars.ContextVar("hikari_decode_context")


APP_FIELD: typing.Final = msgspec.field(default=typing.cast("traits.RESTAware", None), name="__hikari_app__")
"""Field spec for `app`. Discord never sends this key, so payloads can't set it."""


def tag_type_field(value: _T) -> _T:
    """Field spec for `type` on Structs tagged on `type`: the tag owns the `type` key, the field defaults to `value`."""
    return msgspec.field(default=value, name="__hikari_type__")


class AppAware(Model, kw_only=True):
    """Base for models that keep a reference to the application.

    Subclasses declare `app: traits.RESTAware = structs.APP_FIELD` themselves: a field declared here would be
    shadowed by the abstract `app` property of interfaces like [`hikari.users.PartialUser`][], which come
    earlier in the MRO.
    """

    if typing.TYPE_CHECKING:
        app: traits.RESTAware

    def __post_init__(self) -> None:
        app = typing.cast("traits.RESTAware | None", self.app)
        if app is None and (context := _CONTEXT.get(None)) is not None:
            msgspec.structs.force_setattr(self, "app", context.app)


# The `__class__` setter itself, since older Pythons refuse `object.__setattr__` on types with their own `__setattr__`.
_set_class: typing.Final[typing.Callable[[object, type[typing.Any]], None]] = object.__dict__["__class__"].__set__


def retype(obj: Model, tp: type[Model]) -> None:
    """Turn a freshly decoded wire Struct into `tp`, the public class it subclasses, in place.

    Wire classes only re-annotate fields of `tp` with the shape Discord sends (fixed up in `__post_init__`), so both
    share the same layout and the instance can switch class instead of being copied.
    """
    _set_class(obj, tp)


def current_context() -> DecodeContext | None:
    """Return the context of the decode currently running, if any."""
    return _CONTEXT.get(None)


dec_hook: typing.Final = typing.cast("typing.Callable[[type[typing.Any], typing.Any], typing.Any]", operator.call)
"""Decode hikari's scalar types (snowflakes, enums, flags, colors) as `tp(obj)`.

`operator.call` does this in C, which skips a Python frame per snowflake (the hottest path in decoding).
msgspec checks the result is an instance of the annotated type, and constructor errors become
[`msgspec.ValidationError`][], so unsupported types still fail cleanly.
"""


_DECODERS: dict[type[typing.Any], msgspec.json.Decoder[typing.Any]] = {}


def _decoder_for(tp: type[_T]) -> msgspec.json.Decoder[_T]:
    try:
        return _DECODERS[tp]
    except KeyError:
        decoder = _DECODERS[tp] = msgspec.json.Decoder(tp, dec_hook=dec_hook, strict=False)
        return decoder


def load(payload: data_binding.JSONObject | data_binding.JSONArray | msgspec.Raw, tp: type[_T]) -> _T:
    """Build `tp` from a decoded JSON payload, or from raw JSON bytes, without a decode context.

    Only for types that hold no models, which is what skips the context's cost.
    """
    if isinstance(payload, msgspec.Raw):
        return _decoder_for(tp).decode(payload)
    return msgspec.convert(payload, tp, dec_hook=dec_hook, strict=False)


def convert(
    payload: data_binding.JSONObject | data_binding.JSONArray | msgspec.Raw,
    tp: type[_T],
    app: traits.RESTAware,
    *,
    guild_id: snowflakes.Snowflake | None = None,
) -> _T:
    """Build `tp` from a decoded JSON payload, or from raw JSON bytes, filling in what the payload doesn't carry.

    Raw bytes are decoded straight into `tp`, without building the intermediate dicts.
    """
    context = _CONTEXT.get(None)
    if context is not None and context.app is app and context.guild_id == guild_id:
        # A nested convert during a decode with the same context.
        if isinstance(payload, msgspec.Raw):
            return _decoder_for(tp).decode(payload)
        return msgspec.convert(payload, tp, dec_hook=dec_hook, strict=False)

    token = _CONTEXT.set(DecodeContext(app, guild_id))
    try:
        if isinstance(payload, msgspec.Raw):
            return _decoder_for(tp).decode(payload)
        return msgspec.convert(payload, tp, dec_hook=dec_hook, strict=False)
    finally:
        _CONTEXT.reset(token)
