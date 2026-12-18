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
"""Events pertaining to manipulation of roles within guilds."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("RoleCreateEvent", "RoleDeleteEvent", "RoleEvent", "RoleUpdateEvent")

import abc
import typing

from hikari import guilds
from hikari import intents
from hikari import snowflakes
from hikari import traits
from hikari.api import shard as gateway_shard
from hikari.events import base_events
from hikari.events import shard_events
from hikari.internal import typing_extensions


@base_events.requires_intents(intents.Intents.GUILDS)
class RoleEvent(shard_events.ShardEvent, abc.ABC):
    """Event base for any event that involves guild roles."""

    __slots__: typing.Sequence[str] = ()

    @property
    @abc.abstractmethod
    def guild_id(self) -> snowflakes.Snowflake:
        """ID of the guild that this event relates to."""

    @property
    @abc.abstractmethod
    def role_id(self) -> snowflakes.Snowflake:
        """ID of the role that this event relates to."""


@base_events.requires_intents(intents.Intents.GUILDS)
class RoleCreateEvent(RoleEvent, base_events.EventModel, kw_only=True):
    """Event fired when a role is created."""

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    role: guilds.Role
    """Role that was created."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        # <<inherited docstring from Event>>.
        return self.role.app

    @property
    @typing_extensions.override
    def guild_id(self) -> snowflakes.Snowflake:
        # <<inherited docstring from RoleEvent>>.
        return self.role.guild_id

    @property
    @typing_extensions.override
    def role_id(self) -> snowflakes.Snowflake:
        # <<inherited docstring from RoleEvent>>.
        return self.role.id


@base_events.requires_intents(intents.Intents.GUILDS)
class RoleUpdateEvent(RoleEvent, base_events.EventModel, kw_only=True):
    """Event fired when a role is updated."""

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    old_role: guilds.Role | None
    """The old role object.

    This will be [`None`][] if the role missing from the cache.
    """

    role: guilds.Role
    """Role that was updated."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        # <<inherited docstring from Event>>.
        return self.role.app

    @property
    @typing_extensions.override
    def guild_id(self) -> snowflakes.Snowflake:
        # <<inherited docstring from RoleEvent>>.
        return self.role.guild_id

    @property
    @typing_extensions.override
    def role_id(self) -> snowflakes.Snowflake:
        # <<inherited docstring from RoleEvent>>.
        return self.role.id


@base_events.requires_intents(intents.Intents.GUILDS)
class RoleDeleteEvent(RoleEvent, base_events.EventModel, kw_only=True):
    """Event fired when a role is deleted."""

    app: traits.RESTAware
    # <<inherited docstring from Event>>.

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    guild_id: snowflakes.Snowflake
    # <<inherited docstring from RoleEvent>>.

    role_id: snowflakes.Snowflake
    # <<inherited docstring from RoleEvent>>.

    old_role: guilds.Role | None
    """The old role object.

    This will be [`None`][] if the role was missing from the cache.
    """
