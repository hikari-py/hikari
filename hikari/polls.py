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
"""Entities that are used to describe polls on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("Poll", "PollAnswer", "PollAnswerCount", "PollLayoutType", "PollMedia", "PollResult")

import datetime
import typing

from hikari import emojis
from hikari.internal import enums
from hikari.internal import structs


class PollMedia(structs.Model, kw_only=True):
    """Common object backing a poll's questions and answers."""

    text: str | None = None
    """The text of the element, or [`None`][] if not present."""

    emoji: emojis.Emoji | None = None
    """The emoji of the element, or [`None`][] if not present."""


class PollAnswer(structs.Model, kw_only=True):
    """Represents an answer to a poll."""

    answer_id: int
    """The ID that labels this answer."""

    poll_media: PollMedia
    """The [media][hikari.polls.PollMedia] associated with this answer."""


class PollResult(structs.Model, kw_only=True):
    """Represents a poll result."""

    is_finalized: bool
    """Whether the poll is finalized and the votes are precisely counted."""

    answer_counts: typing.Sequence[PollAnswerCount]
    """The counts for each answer."""


class PollAnswerCount(structs.Model, kw_only=True):
    """Represents the count of a poll answer."""

    id: int
    """The ID of the answer."""

    count: int
    """The number of votes for this answer."""

    me_voted: bool
    """Whether the current user voted for this answer."""


class PollLayoutType(int, enums.Enum):
    """Layout of a poll."""

    DEFAULT = 1
    """The default layout of a poll."""


class Poll(structs.Model, kw_only=True):
    """Represents an existing poll."""

    question: PollMedia
    """The question of the poll."""

    answers: typing.Sequence[PollAnswer]
    """The answers attached to the poll."""

    expiry: datetime.datetime | None
    """The expiry time for the poll."""

    allow_multiselect: bool
    """Whether a user can select multiple answers."""

    layout_type: PollLayoutType
    """The type of layout the poll uses."""

    results: PollResult | None = None
    """The results of the poll."""
