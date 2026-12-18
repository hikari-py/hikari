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
"""Events that fire for auto-moderation related changes."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "AutoModActionExecutionEvent",
    "AutoModEvent",
    "AutoModRuleCreateEvent",
    "AutoModRuleDeleteEvent",
    "AutoModRuleUpdateEvent",
)

import abc
import typing

from hikari import auto_mod
from hikari import intents
from hikari import snowflakes
from hikari import traits
from hikari.api import shard as gateway_shard
from hikari.events import base_events
from hikari.events import shard_events
from hikari.internal import typing_extensions


@base_events.requires_intents(intents.Intents.AUTO_MODERATION_CONFIGURATION, intents.Intents.AUTO_MODERATION_EXECUTION)
class AutoModEvent(shard_events.ShardEvent, abc.ABC):
    """Base class for auto-moderation gateway events."""

    __slots__: typing.Sequence[str] = ()


@base_events.requires_intents(intents.Intents.AUTO_MODERATION_CONFIGURATION)
class AutoModRuleCreateEvent(AutoModEvent, base_events.EventModel, kw_only=True):
    """Event that's fired when an auto-moderation rule is created."""

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    rule: auto_mod.AutoModRule
    """Object of the auto-moderation rule which was created."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        # <<inherited docstring from BaseEvent>>.
        return self.rule.app


@base_events.requires_intents(intents.Intents.AUTO_MODERATION_CONFIGURATION)
class AutoModRuleUpdateEvent(AutoModEvent, base_events.EventModel, kw_only=True):
    """Event that's fired when an auto-moderation rule is updated."""

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    rule: auto_mod.AutoModRule
    """Object of the auto-moderation rule which was updated."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        # <<inherited docstring from BaseEvent>>.
        return self.rule.app


@base_events.requires_intents(intents.Intents.AUTO_MODERATION_CONFIGURATION)
class AutoModRuleDeleteEvent(AutoModEvent, base_events.EventModel, kw_only=True):
    """Event that's fired when an auto-moderation rule is deleted."""

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    rule: auto_mod.AutoModRule
    """Object of the auto-moderation rule which was deleted."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        # <<inherited docstring from BaseEvent>>.
        return self.rule.app


@base_events.requires_intents(intents.Intents.AUTO_MODERATION_EXECUTION)
class AutoModActionExecutionEvent(AutoModEvent, base_events.EventModel, kw_only=True):
    """Event that's fired when an auto-mod action is executed."""

    __repr_fields__: typing.ClassVar[tuple[str, ...]] = ("shard", "guild_id", "rule_id")

    app: traits.RESTAware
    # <<inherited docstring from Event>>.

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    guild_id: snowflakes.Snowflake
    """ID of the guild this action was executed in."""

    action: auto_mod.PartialAutoModAction
    """Object of the action which was executed."""

    rule_id: snowflakes.Snowflake
    """ID of the rule which was triggered."""

    rule_trigger_type: int | auto_mod.AutoModTriggerType | None
    """Type of the rule which was triggered."""

    user_id: snowflakes.Snowflake
    """ID of the user who generated the context which triggered this."""

    channel_id: snowflakes.Snowflake | None
    """ID of the channel the matching context was sent to.

    This will be [`None`][] if the message was blocked by auto-moderation
    of the matched content wasn't in a channel.
    """

    message_id: snowflakes.Snowflake | None
    """ID of the message the matching context was sent in.

    This will be [`None`][] if the message was blocked by auto-moderation
    or the matched content wasn't in a message.
    """

    alert_system_message_id: snowflakes.Snowflake | None
    """ID of any system auto-moderation messages posted as a result of this action.

    This will only be provided for `SEND_ALERT_MESSAGE` actions.
    """

    content: str | None
    """The user generated content which matched this rule.

    This will only be provided if the `MESSAGE_CONTENT` intent has
    been declared.
    """

    matched_keyword: str | None
    """The word or phrase configured in the rule which was triggered, if it's a keyword trigger."""

    matched_content: str | None
    """The substring in content which triggered the rule.

    This will only be provided if the `MESSAGE_CONTENT` intent has
    been declared and this is a keyword or keyword preset trigger.
    """
