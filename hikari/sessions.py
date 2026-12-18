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
"""Entities directly related to creating and managing gateway shard sessions."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("GatewayBotInfo", "SessionStartLimit")

import datetime
import typing

import msgspec

from hikari.internal import structs
from hikari.internal import time


class SessionStartLimit(structs.Model, kw_only=True):
    """Used to represent information about the current session start limits."""

    total: int
    """The total number of session starts the current bot is allowed."""

    remaining: int
    """The remaining number of session starts this bot has."""

    reset_after: datetime.timedelta
    """When [`hikari.sessions.SessionStartLimit.remaining`][] will reset for the current bot.

    After it resets it will be set to [`hikari.sessions.SessionStartLimit.total`][].
    """

    # This is not documented at the time of writing, but is a confirmed API
    # feature, so I have included it for completeness.
    max_concurrency: int = 1
    """Maximum connection concurrency.

    This defines how many shards can be started at once within a 5 second
    window. For most bots, this will always be `1`, but for very large bots,
    this may be increased to reduce startup times. Contact Discord for
    more information.
    """

    _created_at: datetime.datetime = msgspec.field(default_factory=time.local_datetime, name="__hikari_created_at__")

    def __post_init__(self) -> None:
        if structs.current_context() is None:
            return
        # Discord sends milliseconds, but msgspec reads integers as seconds.
        msgspec.structs.force_setattr(self, "reset_after", self.reset_after / 1000)
        # A concurrency of 0 would hang startup, so never trust Discord to send at least 1.
        msgspec.structs.force_setattr(self, "max_concurrency", max(self.max_concurrency, 1))

    @property
    def used(self) -> int:
        """Return how many times you have sent an IDENTIFY in the window."""
        return self.total - self.remaining

    @property
    def reset_at(self) -> datetime.datetime:
        """Return the approximate time that the IDENTIFY limit resets at."""
        return self._created_at + self.reset_after


class GatewayBotInfo(structs.Model, kw_only=True):
    """Used to represent gateway information for the connected bot."""

    url: str
    """The WSS URL that can be used for connecting to the gateway."""

    shard_count: int = msgspec.field(name="shards")
    """The recommended number of shards to use when connecting to the gateway."""

    session_start_limit: SessionStartLimit
    """Information about the bot's current session start limit."""
