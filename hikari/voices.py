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
"""Application and entities that are used to describe voice state on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("VoiceRegion", "VoiceState")

import datetime
import typing

import msgspec

from hikari import guilds
from hikari import snowflakes
from hikari import traits
from hikari.internal import structs
from hikari.internal import typing_extensions


class VoiceState(structs.AppAware, kw_only=True):
    """Represents a user's voice connection status."""

    __repr_fields__ = ("channel_id", "guild_id", "user_id", "session_id", "requested_to_speak_at")

    app: traits.RESTAware = structs.APP_FIELD
    """Client application that models may use for procedures."""

    channel_id: snowflakes.Snowflake | None
    """The ID of the channel this user is connected to.

    This will be [`None`][] if they are leaving voice.
    """

    guild_id: snowflakes.Snowflake
    """The ID of the guild this voice state is in."""

    is_guild_deafened: bool = msgspec.field(name="deaf")
    """Whether this user is deafened by the guild."""

    is_guild_muted: bool = msgspec.field(name="mute")
    """Whether this user is muted by the guild."""

    is_self_deafened: bool = msgspec.field(name="self_deaf")
    """Whether this user is deafened by their client."""

    is_self_muted: bool = msgspec.field(name="self_mute")
    """Whether this user is muted by their client."""

    is_streaming: bool = msgspec.field(default=False, name="self_stream")
    """Whether this user is streaming using "Go Live"."""

    is_suppressed: bool = msgspec.field(name="suppress")
    """Whether this user is considered to be "suppressed" in a voice context.

    In the context of a voice channel this may mean that the user is muted by
    the current user and in the context of a stage channel this means that the
    user is not a speaker."""

    is_video_enabled: bool = msgspec.field(name="self_video")
    """Whether this user's camera is enabled."""

    user_id: snowflakes.Snowflake
    """The ID of the user this voice state is for."""

    member: guilds.Member | None = None
    """The guild member this voice state is for.

    This can be [`None`][] in cases where the Discord backend fails to
    resolve the member object from the user ID. This can sometimes happen
    when a user is kicked from the server.
    """

    session_id: str
    """The string ID of this voice state's session."""

    requested_to_speak_at: datetime.datetime | None = msgspec.field(default=None, name="request_to_speak_timestamp")
    """When the user requested to speak in a stage channel.

    Will be [`None`][] if they have not requested to speak.
    """

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.session_id == other.session_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.session_id)


class VoiceRegion(structs.Model, kw_only=True):
    """Represents a voice region server."""

    __repr_fields__ = ("id", "name")

    id: str
    """The string ID of this region.

    !!! note
        Unlike most parts of this API, this ID will always be a string type.
        This is intentional.
    """

    name: str
    """The name of this region."""

    is_optimal_location: bool = msgspec.field(name="optimal")
    """Whether this region's server is closest to the current user's client."""

    is_deprecated: bool = msgspec.field(name="deprecated")
    """Whether this region is deprecated."""

    is_custom: bool = msgspec.field(name="custom")
    """Whether this region is custom (e.g. used for events)."""

    @typing_extensions.override
    def __str__(self) -> str:
        return self.id

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.id)
