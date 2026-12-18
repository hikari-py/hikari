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
"""Models for monetized apps & premium features."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("SKU", "Entitlement", "EntitlementOwnerType", "EntitlementType", "SKUFlags", "SKUType")

import datetime
import typing

import msgspec

from hikari import snowflakes
from hikari.internal import enums
from hikari.internal import structs


@typing.final
class SKUType(int, enums.Enum):
    """Represents the type of a SKU."""

    DURABLE = 2
    """Durable one-time purchase"""

    CONSUMABLE = 3
    """Consumable one-time purchase"""

    SUBSCRIPTION = 5
    """Represents a recurring subscription"""

    SUBSCRIPTION_GROUP = 6
    """System-generated group for each SUBSCRIPTION SKU created"""


@typing.final
class SKUFlags(enums.Flag):
    """Represents the flags of a SKU."""

    NONE = 0
    """No flags set"""

    AVAILABLE = 1 << 2
    """SKU is available for purchase"""

    GUILD_SUBSCRIPTION = 1 << 7
    """	Recurring SKU that can be purchased by a user and applied to a single server.

    Grants access to every user in that server.
    """

    USER_SUBSCRIPTION = 1 << 8
    """Recurring SKU purchased by a user for themselves.

    Grants access to the purchasing user in every server.
    """


@typing.final
class EntitlementType(int, enums.Enum):
    """Represents the type of an entitlement."""

    PURCHASE = 1
    """Entitlement was purchased by user"""

    PREMIUM_SUBSCRIPTION = 2
    """Entitlement for Discord Nitro subscription"""

    DEVELOPER_GIFT = 3
    """Entitlement was gifted by developer"""

    TEST_MODE_PURCHASE = 4
    """Entitlement was purchased by a dev in application test mode"""

    FREE_PURCHASE = 5
    """Entitlement was granted when the SKU was free"""

    USER_GIFT = 6
    """Entitlement was gifted by another user"""

    PREMIUM_PURCHASE = 7
    """Entitlement was claimed by user for free as a Nitro Subscriber"""

    APPLICATION_SUBSCRIPTION = 8
    """Entitlement was purchased as an app subscription"""


@typing.final
class EntitlementOwnerType(int, enums.Enum):
    """Represents the type of an entitlement owner."""

    GUILD = 1
    """Entitlement is owned by a guild"""

    USER = 2
    """Entitlement is owned by a user"""


class SKU(snowflakes.Unique, structs.Model, kw_only=True):
    """Represents an SKU (stock-keeping unit).

    SKUs on Discord represent premium offerings that can be
    made available to your application's users or guilds.
    """

    id: snowflakes.Snowflake
    """The ID of the SKU"""

    type: SKUType
    """The type of the SKU"""

    application_id: snowflakes.Snowflake
    """The ID of the parent application"""

    name: str
    """Customer-facing name of the SKU"""

    slug: str
    """Discord-generated URL slug based on the SKU's name"""

    flags: SKUFlags
    """The flags for the SKU"""


class Entitlement(snowflakes.Unique, structs.Model, kw_only=True):
    """An entitlement represents that a user or guild has access to a premium offering in your application."""

    __repr_fields__ = ("id", "sku_id", "application_id", "user_id", "type")

    id: snowflakes.Snowflake
    """ID of the entitlement"""

    sku_id: snowflakes.Snowflake
    """ID of the SKU"""

    application_id: snowflakes.Snowflake
    """ID of the parent application"""

    user_id: snowflakes.Snowflake | None = None
    """ID of the user that is granted access to the entitlement's SKU"""

    type: EntitlementType
    """Type of entitlement"""

    is_deleted: bool = msgspec.field(name="deleted")
    """Whether the entitlement has been deleted"""

    is_consumed: bool = msgspec.field(default=False, name="consumed")
    """For consumable items, whether the entitlement has been consumed"""

    starts_at: datetime.datetime | None = None
    """Start date at which the entitlement is valid. Not present when using test entitlements."""

    ends_at: datetime.datetime | None = None
    """Date at which the entitlement is no longer valid. Not present when using test entitlements."""

    guild_id: snowflakes.Snowflake | None = None
    """ID of the guild that is granted access to the entitlement's SKU"""

    # Only partially documented by Discord
    subscription_id: snowflakes.Snowflake | None = None
    """The ID of the subscription that this entitlement is associated with.

    Not present when using test entitlements.
    """
