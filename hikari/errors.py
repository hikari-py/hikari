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
"""Exceptions and warnings that can be thrown by this library."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "BadRequestError",
    "BulkDeleteError",
    "ClientHTTPResponseError",
    "ComponentStateConflictError",
    "ForbiddenError",
    "GatewayConnectionError",
    "GatewayError",
    "GatewayServerClosedConnectionError",
    "GatewayTransportError",
    "HTTPError",
    "HTTPResponseError",
    "HikariError",
    "HikariInterrupt",
    "HikariWarning",
    "InternalServerError",
    "MissingIntentError",
    "MissingIntentWarning",
    "NotFoundError",
    "RateLimitTooLongError",
    "SearchNotIndexedError",
    "ShardCloseCode",
    "UnauthorizedError",
    "UnrecognisedEntityError",
    "VoiceError",
)

import copy
import http
import typing

import msgspec.json

from hikari.internal import data_binding
from hikari.internal import enums
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import intents as intents_
    from hikari import messages
    from hikari import snowflakes
    from hikari.internal import routes


_ErrorT = typing.TypeVar("_ErrorT", bound=BaseException)


def _copy_error(error: _ErrorT) -> _ErrorT:
    copied = type(error).__new__(type(error), *error.args)
    copied.__dict__.update(error.__dict__)
    return copied


def _deepcopy_error(error: _ErrorT, memo: dict[int, typing.Any]) -> _ErrorT:
    copied = type(error).__new__(type(error), *copy.deepcopy(error.args, memo))
    memo[id(error)] = copied
    copied.__dict__.update(copy.deepcopy(error.__dict__, memo))
    return copied


class HikariError(RuntimeError):
    """Base for an error raised by this API.

    Any exceptions should derive from this.

    !!! note
        You should never initialize this exception directly.
    """

    __match_args__: typing.ClassVar[tuple[str, ...]] = ()

    __copy__ = _copy_error
    __deepcopy__ = _deepcopy_error


class HikariWarning(RuntimeWarning):
    """Base for a warning raised by this API.

    Any warnings should derive from this.

    !!! note
        You should never initialize this warning directly.
    """

    __match_args__: typing.ClassVar[tuple[str, ...]] = ()

    __copy__ = _copy_error
    __deepcopy__ = _deepcopy_error


class HikariInterrupt(KeyboardInterrupt):
    """Exception raised when a kill signal is handled internally."""

    signum: int
    """The signal number that was raised."""

    signame: str
    """The signal name that was raised."""

    __match_args__ = ("signum", "signame")

    def __init__(self, signum: int, signame: str) -> None:
        self.signum = signum
        self.signame = signame
        BaseException.__init__(self, signum, signame)

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Signal {self.signum} ({self.signame}) received"


class ComponentStateConflictError(HikariError):
    """Exception thrown when an action cannot be executed in the component's current state.

    Dependent on context this will be thrown for components which are already
    running or haven't been started yet.
    """

    reason: str
    """A string to explain the issue."""

    __match_args__ = ("reason",)

    def __init__(self, reason: str) -> None:
        self.reason = reason
        BaseException.__init__(self, reason)

    @typing_extensions.override
    def __str__(self) -> str:
        return self.reason


class UnrecognisedEntityError(HikariError):
    """An exception thrown when an unrecognised entity is found."""

    reason: str
    """A string to explain the issue."""

    __match_args__ = ("reason",)

    def __init__(self, reason: str) -> None:
        self.reason = reason
        BaseException.__init__(self, reason)

    @typing_extensions.override
    def __str__(self) -> str:
        return self.reason


class GatewayError(HikariError):
    """A base exception type for anything that can be thrown by the Gateway."""

    reason: str
    """A string to explain the issue."""

    __match_args__ = ("reason",)

    def __init__(self, reason: str) -> None:
        self.reason = reason
        BaseException.__init__(self, reason)

    @typing_extensions.override
    def __str__(self) -> str:
        return self.reason


@typing.final
class ShardCloseCode(int, enums.Enum):
    """Reasons for a shard connection closure."""

    NORMAL_CLOSURE = 1_000
    """A code indicating that the connection has been closed normally."""

    GOING_AWAY = 1_001
    """A code indicating that the server is going down or the gateway is restarting."""

    PROTOCOL_ERROR = 1_002
    """A code indicating that a protocol error has occurred."""

    TYPE_ERROR = 1_003
    """A code indicating that unsupported data was received."""

    ENCODING_ERROR = 1_007
    """A code indicating that invalid data was received."""

    POLICY_VIOLATION = 1_008
    """A code indicating that a policy has been violated."""

    TOO_BIG = 1_009
    """A code indicating that the message sent was too large."""

    UNEXPECTED_CONDITION = 1_011
    """
    A code indicating that an unexpected condition was encountered, which prevented the request from being fulfilled.
    """

    UNKNOWN_ERROR = 4_000
    """A code indicating that something unknown has gone awry."""

    UNKNOWN_OPCODE = 4_001
    """A code indicating that an unknown opcode was sent."""

    DECODE_ERROR = 4_002
    """A code indicating that an invalid payload was sent."""

    NOT_AUTHENTICATED = 4_003
    """A code indicating that either a payload was sent before identifying, or the session has been invalidated."""

    AUTHENTICATION_FAILED = 4_004
    """A code indicating that the token sent for identifying is incorrect."""

    ALREADY_AUTHENTICATED = 4_005
    """A code indicating that more than one identifying payload were sent."""

    INVALID_SEQ = 4_007
    """A code indicating that the sequence sent when resuming the session is invalid."""

    RATE_LIMITED = 4_008
    """A code indicating that payloads were sent too quickly resulting in a disconnect."""

    SESSION_TIMEOUT = 4_009
    """A code indicating that the session has timed out."""

    INVALID_SHARD = 4_010
    """A code indicating that an invalid shard was sent for identifying."""

    SHARDING_REQUIRED = 4_011
    """A code indicating that sharding is required due to having too many guilds."""

    INVALID_VERSION = 4_012
    """A code indicating that an invalid API version was sent."""

    INVALID_INTENT = 4_013
    """A code indicating that invalid intents were sent."""

    DISALLOWED_INTENT = 4_014
    """A code indicating that (a) disallowed intent(s) had been sent."""

    @property
    def is_standard(self) -> bool:
        """Return [`True`][] if this is a standard code."""
        return (self.value // 1000) == 1


class GatewayTransportError(GatewayError):
    """An exception thrown if an issue occurs at the transport layer."""

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Gateway transport error: {self.reason}"


class GatewayConnectionError(GatewayError):
    """An exception thrown if a connection issue occurs."""

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Failed to connect to server: {self.reason!r}"


class GatewayServerClosedConnectionError(GatewayError):
    """An exception raised when the server closes the connection."""

    code: ShardCloseCode | int | None
    """Return the close code that was received, if there is one."""

    can_reconnect: bool
    """Return [`True`][] if we can recover from this closure.

    If [`True`][], it will try to reconnect after this is raised rather
    than it being propagated to the caller. If [`False`][], this will
    be raised, thus stopping the application unless handled explicitly by the
    user.
    """

    __match_args__ = ("reason", "code", "can_reconnect")

    def __init__(self, reason: str, code: ShardCloseCode | int | None = None, can_reconnect: bool = False) -> None:  # noqa: FBT001, FBT002
        self.reason = reason
        self.code = code
        self.can_reconnect = can_reconnect
        BaseException.__init__(self, reason, code, can_reconnect)

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Server closed connection with code {self.code} ({self.reason})"


class HTTPError(HikariError):
    """Base exception raised if an HTTP error occurs while making a request."""

    message: str
    """The error message."""

    __match_args__ = ("message",)

    def __init__(self, message: str) -> None:
        self.message = message
        BaseException.__init__(self, message)


class HTTPResponseError(HTTPError):
    """Base exception for an erroneous HTTP response."""

    url: str
    """The URL that produced this error message."""

    status: http.HTTPStatus | int
    """The HTTP status code for the response.

    This will be [`int`][] if it's outside the range of status codes in the HTTP
    specification (e.g. one of Cloudflare's non-standard status codes).
    """

    headers: data_binding.Headers
    """The headers received in the error response."""

    raw_body: typing.Any
    """The response body."""

    message: str
    """The error message."""

    code: int
    """The error code."""

    __match_args__ = ("url", "status", "headers", "raw_body", "message", "code")

    def __init__(
        self,
        url: str,
        status: http.HTTPStatus | int,
        headers: data_binding.Headers,
        raw_body: typing.Any,  # noqa: ANN401
        message: str = "",
        code: int = 0,
    ) -> None:
        self.url = url
        self.status = status
        self.headers = headers
        self.raw_body = raw_body
        self.message = message
        self.code = code
        BaseException.__init__(self, url, status, headers, raw_body, message, code)

    @typing_extensions.override
    def __str__(self) -> str:
        if isinstance(self.status, http.HTTPStatus):
            name = self.status.name.replace("_", " ").title()
            name_value = f"{name} {self.status.value}"

        else:
            name_value = f"Unknown Status {self.status}"

        code_str = f" ({self.code})" if self.code else ""

        if self.message:
            body = self.message
        else:
            try:
                body = self.raw_body.decode("utf-8")
            except (AttributeError, UnicodeDecodeError, TypeError, ValueError):
                body = str(self.raw_body)

        chomped = len(body) > 200

        return f"{name_value}:{code_str} '{body[:200]}{'...' if chomped else ''}' for {self.url}"


class ClientHTTPResponseError(HTTPResponseError):
    """Base exception for an erroneous HTTP response that is a client error.

    All exceptions derived from this base should be treated as 4xx client
    errors when encountered.
    """


def _dump_errors(obj: data_binding.JSONObject, obj_string: str = "") -> str:
    string = ""
    for key, value in obj.items():
        if isinstance(value, typing.Sequence):
            string += (obj_string or "root") + ":"

            for item in value:
                string += f"\n - {item['message']}"

            string += "\n\n"

            continue

        current_obj_string = f"{obj_string}{'.' if obj_string else ''}{key}"
        string += _dump_errors(value, current_obj_string)

    return string


class BadRequestError(ClientHTTPResponseError):
    """Raised when you send an invalid request somehow."""

    status: http.HTTPStatus
    """The HTTP status code for the response."""

    errors: typing.Mapping[str, data_binding.JSONObject] | None
    """Dict of top level field names to field specific error paths.

    For more information, this error format is loosely defined at
    <https://discord.com/developers/docs/reference#error-messages> and is commonly
    returned for 50035 errors.
    """

    _cached_str: str | None

    __match_args__ = ("url", "headers", "raw_body", "message", "code")

    def __init__(
        self,
        url: str,
        headers: data_binding.Headers,
        raw_body: typing.Any,  # noqa: ANN401
        message: str = "",
        code: int = 0,
        *,
        errors: typing.Mapping[str, data_binding.JSONObject] | None = None,
    ) -> None:
        self.url = url
        self.headers = headers
        self.raw_body = raw_body
        self.message = message
        self.code = code
        self.status = http.HTTPStatus.BAD_REQUEST
        self.errors = errors
        self._cached_str = None
        BaseException.__init__(self, url, headers, raw_body, message, code, errors)

    @typing_extensions.override
    def __str__(self) -> str:
        if self._cached_str:
            return self._cached_str

        value = super().__str__()
        if self.errors:
            value += "\n\n"

            try:
                value += _dump_errors(self.errors).strip("\n")
            except KeyError:
                value += msgspec.json.format(data_binding.default_json_dumps(self.errors), indent=2).decode()

        self._cached_str = value
        return value


class UnauthorizedError(ClientHTTPResponseError):
    """Raised when you are not authorized to access a specific resource."""

    status: http.HTTPStatus
    """The HTTP status code for the response."""

    __match_args__ = ("url", "headers", "raw_body", "message", "code")

    def __init__(
        self,
        url: str,
        headers: data_binding.Headers,
        raw_body: typing.Any,  # noqa: ANN401
        message: str = "",
        code: int = 0,
    ) -> None:
        self.url = url
        self.headers = headers
        self.raw_body = raw_body
        self.message = message
        self.code = code
        self.status = http.HTTPStatus.UNAUTHORIZED
        BaseException.__init__(self, url, headers, raw_body, message, code)


class ForbiddenError(ClientHTTPResponseError):
    """Raised when you are not allowed to access a specific resource.

    This means you lack the permissions to do something, either because of
    permissions set in a guild, or because your application is not whitelisted
    to use a specific endpoint.
    """

    status: http.HTTPStatus
    """The HTTP status code for the response."""

    __match_args__ = ("url", "headers", "raw_body", "message", "code")

    def __init__(
        self,
        url: str,
        headers: data_binding.Headers,
        raw_body: typing.Any,  # noqa: ANN401
        message: str = "",
        code: int = 0,
    ) -> None:
        self.url = url
        self.headers = headers
        self.raw_body = raw_body
        self.message = message
        self.code = code
        self.status = http.HTTPStatus.FORBIDDEN
        BaseException.__init__(self, url, headers, raw_body, message, code)


class NotFoundError(ClientHTTPResponseError):
    """Raised when something is not found."""

    status: http.HTTPStatus
    """The HTTP status code for the response."""

    __match_args__ = ("url", "headers", "raw_body", "message", "code")

    def __init__(
        self,
        url: str,
        headers: data_binding.Headers,
        raw_body: typing.Any,  # noqa: ANN401
        message: str = "",
        code: int = 0,
    ) -> None:
        self.url = url
        self.headers = headers
        self.raw_body = raw_body
        self.message = message
        self.code = code
        self.status = http.HTTPStatus.NOT_FOUND
        BaseException.__init__(self, url, headers, raw_body, message, code)


class RateLimitTooLongError(HTTPError):
    """Internal error raised if the wait for a rate limit is too long.

    This is similar to [`TimeoutError`][] in the way that it is used,
    but this will be raised preemptively and immediately if the period
    of time needed to wait is greater than a user-defined limit.

    This will almost always be route-specific. If you receive this, it is
    unlikely that performing the same call for a different channel/guild/user
    will also have this rate limit.
    """

    route: routes.CompiledRoute
    """The route that produced this error."""

    is_global: bool
    """Whether the ratelimit is global."""

    retry_after: float
    """How many seconds to wait before you can retry this specific request."""

    max_retry_after: float
    """How long the client is allowed to wait for at a maximum before raising."""

    reset_at: float
    """UNIX timestamp of when this limit will be lifted."""

    limit: int | None
    """The maximum number of calls per window for this rate limit, if known."""

    period: float | None
    """How long the rate limit window lasts for from start to end, if known."""

    message: str
    """The error message."""

    __match_args__ = ()

    def __init__(
        self,
        *,
        route: routes.CompiledRoute,
        is_global: bool,
        retry_after: float,
        max_retry_after: float,
        reset_at: float,
        limit: int | None,
        period: float | None,
    ) -> None:
        self.route = route
        self.is_global = is_global
        self.retry_after = retry_after
        self.max_retry_after = max_retry_after
        self.reset_at = reset_at
        self.limit = limit
        self.period = period
        self.message = (
            "The request has been rejected, as you would be waiting for more than "
            f"the max retry-after ({max_retry_after}) on route '{route}' "
            f"[is_global={is_global}]"
        )
        BaseException.__init__(self, route, is_global, retry_after, max_retry_after, reset_at, limit, period)

    # This may support other types of limits in the future, this currently
    # exists to be self-documenting to the user and for future compatibility
    # only.
    @property
    def remaining(self) -> typing.Literal[0]:
        """Remaining requests in this window.

        This will always be `0` symbolically.
        """
        return 0

    @typing_extensions.override
    def __str__(self) -> str:
        return self.message


class InternalServerError(HTTPResponseError):
    """Base exception for an erroneous HTTP response that is a server error.

    All exceptions derived from this base should be treated as 5xx server
    errors when encountered. If you get one of these, it is not your fault!
    """


class MissingIntentWarning(HikariWarning):
    """Warning raised when subscribing to an event that cannot be fired.

    This is caused by your application missing certain intents.
    """


class BulkDeleteError(HikariError):
    """Exception raised when a bulk delete fails midway through a call.

    This will contain the list of message items that failed to be deleted,
    and will have a cause containing the initial exception.
    """

    deleted_messages: snowflakes.SnowflakeishSequence[messages.PartialMessage]
    """Any message objects that were deleted before an exception occurred."""

    __match_args__ = ("deleted_messages",)

    def __init__(self, deleted_messages: snowflakes.SnowflakeishSequence[messages.PartialMessage]) -> None:
        self.deleted_messages = deleted_messages
        BaseException.__init__(self, deleted_messages)

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Error encountered when bulk deleting messages ({len(self.deleted_messages)} messages deleted)"


class SearchNotIndexedError(HikariError):
    """An exception thrown when the search index for the entity is not yet available.

    The request should be retried after
    [`hikari.errors.SearchNotIndexedError.retry_after`][] seconds.
    """

    documents_indexed: int
    """The number of documents that have been indexed so far."""

    retry_after: float
    """How many seconds to wait before the request should be retried.

    If this is `0`, the request should be retried after a short delay.
    """

    __match_args__ = ("documents_indexed", "retry_after")

    def __init__(self, documents_indexed: int, retry_after: float) -> None:
        self.documents_indexed = documents_indexed
        self.retry_after = retry_after
        BaseException.__init__(self, documents_indexed, retry_after)

    @typing_extensions.override
    def __str__(self) -> str:
        return (
            f"The search index is not yet available, retry after {self.retry_after}s "
            f"[documents_indexed={self.documents_indexed}]"
        )


class VoiceError(HikariError):
    """Error raised when a problem occurs with the voice subsystem."""


class MissingIntentError(HikariError, ValueError):
    """Error raised when you try to perform an action without an intent.

    This is usually raised when querying the cache for something that is
    unavailable due to certain intents being disabled.
    """

    intents: intents_.Intents
    """The combination of intents that are missing."""

    __match_args__ = ("intents",)

    def __init__(self, intents: intents_.Intents) -> None:
        self.intents = intents
        BaseException.__init__(self, intents)

    @typing_extensions.override
    def __str__(self) -> str:
        return "You are missing the following intent(s): " + ", ".join(map(str, self.intents.split()))
