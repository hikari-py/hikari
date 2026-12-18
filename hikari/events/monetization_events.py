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
"""Events fired for monetization related changes."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "EntitlementCreateEvent",
    "EntitlementDeleteEvent",
    "EntitlementEvent",
    "EntitlementUpdateEvent",
)

import typing

from hikari import monetization
from hikari import traits
from hikari.api import shard as gateway_shard
from hikari.events import base_events
from hikari.events import shard_events


class EntitlementEvent(shard_events.ShardEvent, base_events.EventModel, kw_only=True):
    """Base class related to entitlement change events."""

    app: traits.RESTAware
    # <<inherited docstring from Event>>.

    shard: gateway_shard.GatewayShard
    # <<inherited docstring from ShardEvent>>.

    entitlement: monetization.Entitlement
    """The entitlement that changed."""


class EntitlementCreateEvent(EntitlementEvent, kw_only=True):
    """Event fired when an entitlement is created."""


class EntitlementUpdateEvent(EntitlementEvent, kw_only=True):
    """Event fired when an entitlement is updated."""


class EntitlementDeleteEvent(EntitlementEvent, kw_only=True):
    """Event fired when an entitlement is deleted.

    Entitlements are not deleted when they expire, so this event is only
    fired when a refund is issued by Discord or Discord removes the
    entitlement from a user via internal tooling.
    """
