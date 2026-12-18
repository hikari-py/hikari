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
"""Events related to polls."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("PollVoteCreateEvent", "PollVoteDeleteEvent")

import typing

from hikari import snowflakes
from hikari import traits
from hikari.api import shard as gateway_shard
from hikari.events import base_events
from hikari.events import shard_events


class BasePollVoteEvent(shard_events.ShardEvent, base_events.EventModel, kw_only=True):
    """Event base for any event that involves a user voting on a poll."""

    app: traits.RESTAware
    # <<inherited docstring from Event>>.

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    user_id: snowflakes.Snowflake
    """ID of the user that added their vote to the poll."""

    channel_id: snowflakes.Snowflake
    """ID of the channel that the poll is in."""

    message_id: snowflakes.Snowflake
    """ID of the message that the poll is in."""

    guild_id: snowflakes.Snowflake | None
    """ID of the guild that the poll is in."""

    answer_id: int
    """ID of the answer that the user voted for."""


class PollVoteCreateEvent(BasePollVoteEvent, kw_only=True):
    """Event that is fired when a user add their vote to a poll.

    If the poll allows multiple selection, one event will be fired for each vote.
    """


class PollVoteDeleteEvent(BasePollVoteEvent, kw_only=True):
    """Event that is fired when a user remove their vote to a poll.

    If the poll allows multiple selection, one event will be fired for each vote.
    """
