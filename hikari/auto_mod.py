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
"""Entities that are used to describe auto-moderation on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "AutoModActionType",
    "AutoModBlockMessage",
    "AutoModEventType",
    "AutoModKeywordPresetType",
    "AutoModRule",
    "AutoModSendAlertMessage",
    "AutoModTimeout",
    "AutoModTriggerType",
    "KeywordPresetTrigger",
    "KeywordTrigger",
    "MemberProfileTrigger",
    "MentionSpamTrigger",
    "PartialAutoModAction",
    "PartialAutoModTrigger",
    "SpamTrigger",
)

import datetime
import typing

import msgspec

from hikari import snowflakes
from hikari import traits
from hikari.internal import enums
from hikari.internal import structs


class AutoModActionType(int, enums.Enum):
    """The type of an auto-moderation rule action."""

    BLOCK_MESSAGE = 1
    """Block the content of the triggering message."""

    SEND_ALERT_MESSAGE = 2
    """Log the triggering user content to a specified channel."""

    TIMEOUT = 3
    """Timeout the triggering message's author for a specified duration.

    This type can only be set for `KEYWORD` and `MENTION_SPAM` rules.

    Requires the `MODERATE_MEMBERS` permission to use.
    """

    BLOCK_MEMBER_INTERACTION = 4
    """Prevents a member from using text, voice, or other interactions."""


class AutoModEventType(int, enums.Enum):
    """Type of event to check for an auto-moderation rule."""

    MESSAGE_SEND = 1
    """When a member sends or edits a message in the guild."""

    MEMBER_UPDATE = 2
    """When a member updates their guild or user profile."""


class AutoModTriggerType(int, enums.Enum):
    """Type of trigger for an auto-moderation rule."""

    KEYWORD = 1
    """Match message content against a list of keywords and regexes."""

    SPAM = 3
    """Discord's guild anti-spam system."""

    KEYWORD_PRESET = 4
    """Discord's preset keyword triggers."""

    MENTION_SPAM = 5
    """Match messages that exceed the allowed limit of role or user mentions."""

    MEMBER_PROFILE = 6
    """Match user profiles against a list of keywords and regexes."""


class AutoModKeywordPresetType(int, enums.Enum):
    """Discord's KEYWORD_PRESET type."""

    PROFANITY = 1
    """Trigger on words which may be considered forms of swearing or cursing."""

    SEXUAL_CONTENT = 2
    """Trigger on words that refer to explicit behaviour or activity."""

    SLURS = 3
    """Trigger on personal insults and words which "may be considered hate speech"."""


class PartialAutoModAction(structs.Model, kw_only=True):
    """Base class for an action which is executed when a rule is triggered."""

    type: AutoModActionType
    """The type of auto-moderation action."""


class AutoModBlockMessage(PartialAutoModAction, kw_only=True):
    """Block the content of the triggering message."""

    custom_message: str | None = None
    """Additional explanation shown to members when their message is blocked."""


class AutoModSendAlertMessage(PartialAutoModAction, kw_only=True):
    """Log the triggering content to a specific channel."""

    channel_id: snowflakes.Snowflake
    """ID of the channel to log trigger events to."""


class AutoModTimeout(PartialAutoModAction, kw_only=True):
    """Timeout the triggering message's author for a specified duration.

    This type can only be set for `KEYWORD` and `MENTION_SPAM` rules.
    """

    duration: datetime.timedelta = msgspec.field(name="duration_seconds")
    """The total seconds to timeout the user for (max 2419200 seconds/4 weeks)."""


class AutoModBlockMemberAction(PartialAutoModAction, kw_only=True):
    """Prevents a member from using text, voice, or other interactions."""


class PartialAutoModTrigger(structs.Model, kw_only=True):
    """Base class representing the content a rule triggers on."""

    __repr_fields__ = ("type",)

    type: AutoModTriggerType
    """The type action this triggers."""


class KeywordTrigger(PartialAutoModTrigger, kw_only=True):
    """A trigger based on matching message content against a list of keywords."""

    keyword_filter: typing.Sequence[str]
    """The filter strings this trigger checks for."""

    regex_patterns: typing.Sequence[str]
    """The filter regexes this trigger checks for."""

    allow_list: typing.Sequence[str]
    """A sequence of filters which will be exempt from triggering the preset trigger."""


class SpamTrigger(PartialAutoModTrigger, kw_only=True):
    """A trigger based on Discord's spam detection."""


class KeywordPresetTrigger(PartialAutoModTrigger, kw_only=True):
    """A trigger based on a predefined set of presets provided by Discord."""

    allow_list: typing.Sequence[str]
    """A sequence of filters which will be exempt from triggering the preset trigger."""

    presets: typing.Sequence[AutoModKeywordPresetType]
    """The predefined presets provided by Discord to match against."""


class MentionSpamTrigger(PartialAutoModTrigger, kw_only=True):
    """A trigger based on matching mention spams in message content."""

    mention_total_limit: int
    """Total number of unique role and user mentions allowed per message."""

    mention_raid_protection_enabled: bool
    """Whether to automatically detect mention raids."""


class MemberProfileTrigger(PartialAutoModTrigger, kw_only=True):
    """A trigger based on matching user profile content against a list of keywords."""

    keyword_filter: typing.Sequence[str]
    """The filter strings this trigger checks for.

    This supports a wildcard matching strategy which is documented at
    <https://discord.com/developers/docs/resources/auto-moderation#auto-moderation-rule-object-keyword-matching-strategies>.
    """

    regex_patterns: typing.Sequence[str]
    """The filter regexes this trigger checks for."""

    allow_list: typing.Sequence[str]
    """A sequence of filters which will be exempt from triggering the preset trigger."""


class AutoModRule(snowflakes.Unique, structs.AppAware, kw_only=True):
    """Auto moderation rule which defines how user content is filtered."""

    __repr_fields__ = ("id", "guild_id", "name", "creator_id", "event_type")

    app: traits.RESTAware = structs.APP_FIELD
    """The client application that models may use for procedures."""

    id: snowflakes.Snowflake
    """The ID of this entity."""

    guild_id: snowflakes.Snowflake
    """ID of the guild this rule belongs to."""

    name: str
    """The rule's name."""

    creator_id: snowflakes.Snowflake
    """ID of the user who originally created this rule."""

    event_type: AutoModEventType
    """The type of event this rule triggers on."""

    trigger: PartialAutoModTrigger
    """The content this rule triggers on."""

    actions: typing.Sequence[PartialAutoModAction]
    """Sequence of the actions which will execute when this rule is triggered."""

    is_enabled: bool = msgspec.field(name="enabled")
    """Whether this rule is enabled."""

    exempt_role_ids: typing.Sequence[snowflakes.Snowflake] = msgspec.field(name="exempt_roles")
    """A sequence of IDs of (up to 50) roles which aren't effected by this rule."""

    exempt_channel_ids: typing.Sequence[snowflakes.Snowflake] = msgspec.field(name="exempt_channels")
    """A sequence of IDs of (up to 20) channels which aren't effected by this rule."""
