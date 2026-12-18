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
"""Application and entities that are used to describe stage instances on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("StageInstance", "StageInstancePrivacyLevel")

import typing

import msgspec

from hikari import snowflakes
from hikari import traits
from hikari.internal import enums
from hikari.internal import structs
from hikari.internal import typing_extensions


@typing.final
class StageInstancePrivacyLevel(int, enums.Enum):
    """The privacy level of a stage instance."""

    PUBLIC = 1
    """The Stage instance is visible publicly."""

    GUILD_ONLY = 2
    """The Stage instance is visible to only guild members."""


class StageInstance(snowflakes.Unique, structs.AppAware, kw_only=True):
    """Represents a stage instance."""

    __repr_fields__ = ("id",)

    id: snowflakes.Snowflake
    """ID of the stage instance."""

    app: traits.RESTAware = structs.APP_FIELD
    """The client application that models may use for procedures."""

    channel_id: snowflakes.Snowflake
    """The channel ID of the stage instance."""

    guild_id: snowflakes.Snowflake
    """The guild ID of the stage instance."""

    topic: str
    """The topic of the stage instance."""

    privacy_level: StageInstancePrivacyLevel
    """The privacy level of the stage instance."""

    discoverable_disabled: bool
    """Whether or not stage discovery is disabled."""

    scheduled_event_id: snowflakes.Snowflake | None = msgspec.field(name="guild_scheduled_event_id")
    """The ID of the scheduled event for this stage instance, if it exists."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.channel_id == other.channel_id and self.guild_id == other.guild_id

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.channel_id, self.guild_id))
