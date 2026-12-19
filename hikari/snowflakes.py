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
"""Implementation of a Snowflake type."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "SearchableSnowflakeish",
    "SearchableSnowflakeishOr",
    "Snowflake",
    "Snowflakeish",
    "SnowflakeishIterable",
    "SnowflakeishOr",
    "SnowflakeishSequence",
    "Unique",
    "calculate_shard_id",
    "created_at",
    "increment",
    "internal_process_id",
    "internal_worker_id",
)

import abc
import typing

from hikari.internal import time
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    import datetime

    from hikari import guilds
    from hikari import traits


class _SnowflakeMeta(type):
    @typing_extensions.override
    def __instancecheck__(cls, instance: object) -> bool:
        return isinstance(instance, int) and not isinstance(instance, bool)


if typing.TYPE_CHECKING:
    _SnowflakeBase = int
else:
    _SnowflakeBase = object


@typing.final
class Snowflake(_SnowflakeBase, metaclass=_SnowflakeMeta):
    """A concrete representation of a unique ID for an entity on Discord.

    At runtime this is a plain [`int`][]: `Snowflake(x)` returns `int(x)` and any non-bool [`int`][] is an
    instance. Type checkers still see it as its own subtype of [`int`][]. Use
    [`hikari.snowflakes.created_at`][] and friends for the parts of an ID.
    """

    __slots__: typing.Sequence[str] = ()

    # msgspec unwraps types carrying this like a `typing.NewType`, so it decodes snowflakes as ints in C.
    __supertype__: typing.ClassVar[type[int]] = int

    def __new__(cls, value: typing.SupportsInt | str | bytes, /) -> Snowflake:
        return int(value)  # type: ignore[return-value]

    @classmethod
    def from_datetime(cls, timestamp: datetime.datetime) -> Snowflake:
        """Get a snowflake object from a datetime object."""
        return cls.from_data(timestamp, 0, 0, 0)

    @classmethod
    def min(cls) -> Snowflake:
        """Minimum value for a snowflakes."""
        return cls(0)

    @classmethod
    def max(cls) -> Snowflake:
        """Maximum value for a snowflakes."""
        return cls((1 << 63) - 1)

    @classmethod
    def from_data(cls, timestamp: datetime.datetime, worker_id: int, process_id: int, increment: int) -> Snowflake:
        """Convert the pieces of info that comprise an ID into a Snowflake."""
        return cls(
            (time.datetime_to_discord_epoch(timestamp) << 22) | (worker_id << 17) | (process_id << 12) | increment
        )


def created_at(snowflake: Snowflakeish, /) -> datetime.datetime:
    """When the object with this ID was created."""
    return time.discord_epoch_to_datetime(int(snowflake) >> 22)


def internal_worker_id(snowflake: Snowflakeish, /) -> int:
    """ID of the worker that created this snowflake on Discord's systems."""
    return (int(snowflake) & 0x3E0_000) >> 17


def internal_process_id(snowflake: Snowflakeish, /) -> int:
    """ID of the process that created this snowflake on Discord's systems."""
    return (int(snowflake) & 0x1F_000) >> 12


def increment(snowflake: Snowflakeish, /) -> int:
    """Increment of Discord's system when this object was made."""
    return int(snowflake) & 0xFFF


class Unique(abc.ABC):
    """Mixin for a class that enforces uniqueness by a snowflake ID."""

    __slots__: typing.Sequence[str] = ()

    @property
    @abc.abstractmethod
    def id(self) -> Snowflake:
        """ID of this entity."""

    @property
    def created_at(self) -> datetime.datetime:
        """When the object was created."""
        return created_at(self.id)

    @typing.final
    def __index__(self) -> int:
        return int(self.id)

    @typing.final
    def __int__(self) -> int:
        return int(self.id)

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.id)

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        # NotImplemented lets the other side's __eq__ run (like Member comparing equal to its user).
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result


def calculate_shard_id(app_or_count: traits.ShardAware | int, guild: SnowflakeishOr[guilds.PartialGuild]) -> int:
    """Calculate the shard ID for a guild based on it's shard aware app or shard count.

    Parameters
    ----------
    app_or_count
        The shard aware app of the current application or the integer count of
        the current app's shards.
    guild
        The object or ID of the guild to get the shard ID of.

    Returns
    -------
    int
        The zero-indexed integer ID of the shard that should cover this guild.
    """
    shard_count = app_or_count if isinstance(app_or_count, int) else app_or_count.shard_count
    return (int(guild) >> 22) % shard_count


Snowflakeish = Snowflake | int
"""Type hint for a value that resembles a [`hikari.snowflakes.Snowflake`][] object functionally.

This is a value that is [`hikari.snowflakes.Snowflake`][]-ish.

A value is [`hikari.snowflakes.Snowflake`][]-ish if casting it to an [`int`][] allows it to be cast to
a [`hikari.snowflakes.Snowflake`][].

The valid types for this type hint are:

- [`int`][]
- [`hikari.snowflakes.Snowflake`][]
"""

SearchableSnowflakeish = typing.Union[Snowflakeish, "datetime.datetime"]
"""Type hint for a snowflakeish that can be searched for in history.

This is just a [`hikari.snowflakes.Snowflakeish`][] that can alternatively be some form of
[`datetime.datetime`][] instance.

The valid types for this type hint are:

- [`str`][] containing digits.
- [`int`][]
- [`hikari.snowflakes.Snowflake`][]
- [`datetime.datetime`][]
"""

T_co = typing.TypeVar("T_co", covariant=True, bound=Unique)

SnowflakeishOr: typing.TypeAlias = T_co | Snowflakeish
"""Type hint representing a unique object entity.

This is a value that is [`hikari.snowflakes.Snowflake`][]-ish or a specific type covariant.

If you see `SnowflakeishOr[Foo]` anywhere as a type hint, it means the value
may be a `Foo` instance, a [`hikari.snowflakes.Snowflake`][], an [`int`][] or a [`str`][]
with numeric digits only.

Essentially this represents any concrete object, or ID of that object. It is
used across Hikari's API to allow use of functions when information is only
partially available (due to Discord inconsistencies, edge case behaviour, or
use of intents).

The valid types for this type hint are:

- [`int`][]
- [`hikari.snowflakes.Snowflake`][]
"""

SearchableSnowflakeishOr: typing.TypeAlias = T_co | SearchableSnowflakeish
"""Type hint for a unique object entity that can be searched for.

This is a variant of [`hikari.snowflakes.SnowflakeishOr`][] that also allows an alternative value
of a [`datetime.datetime`][] to be specified.

Essentially this represents any concrete object, or ID of that object. It is
used across Hikari's API to allow use of functions when information is only
partially available (due to Discord inconsistencies, edge case behaviour, or
use of intents).

The valid types for this type hint are:

- [`int`][]
- [`hikari.snowflakes.Snowflake`][]
- [`datetime.datetime`][]
"""

SnowflakeishIterable = typing.Iterable[SnowflakeishOr[T_co]]
"""Type hint representing an iterable of unique object entities."""


SnowflakeishSequence = typing.Sequence[SnowflakeishOr[T_co]]
"""Type hint representing a collection of unique object entities."""
