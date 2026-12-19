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
"""Various utilities that may be used in a cache-impl."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "BaseData",
    "CacheMappingView",
    "DataT",
    "EmptyCacheView",
    "GuildRecord",
    "InviteData",
    "KeyT",
    "KnownCustomEmojiData",
    "MemberData",
    "MessageData",
    "RefCell",
    "ValueT",
    "VoiceStateData",
    "copy_guild_channel",
    "same_member",
    "same_model",
    "same_user",
    "share",
    "unwrap_ref_cell",
)

import abc
import dataclasses
import typing

import msgspec

from hikari import emojis
from hikari import guilds
from hikari import invites
from hikari import messages
from hikari import presences
from hikari import snowflakes
from hikari import stickers as stickers_
from hikari import undefined
from hikari import voices
from hikari.api import cache
from hikari.internal import collections

if not typing.TYPE_CHECKING:
    # This is insanely hacky, but it is needed for ruff to not complain until it gets type inference
    from hikari.internal import typing_extensions


if typing.TYPE_CHECKING:
    import datetime
    from typing import Self

    import typing_extensions  # noqa: TC004

    from hikari import applications
    from hikari import channels as channels_
    from hikari import scheduled_events as scheduled_events_
    from hikari import traits
    from hikari import users as users_

ChannelT = typing.TypeVar("ChannelT", bound="channels_.PermissibleGuildChannel")
DataT = typing.TypeVar("DataT", bound="BaseData[typing.Any]")
"""Type-hint for "data" objects used for storing and building entities."""
KeyT = typing.TypeVar("KeyT", bound=typing.Hashable)
"""Type-hint for mapping keys."""
ValueT = typing.TypeVar("ValueT")
"""Type-hint for mapping values."""


class CacheMappingView(cache.CacheView[KeyT, ValueT]):
    """A cache mapping view implementation used for representing cached data.

    Parameters
    ----------
    items
        A mapping of keys to the values in their raw forms, wrapped by a ref
        wrapper or in a data form.
    builder
        The callable used to build entities before they're returned by the
        mapping. This is used to cover the case when items stores [`DataT`][] objects.
    """

    __slots__: typing.Sequence[str] = ("_builder", "_data")

    @typing.overload
    def __init__(self, items: typing.Mapping[KeyT, ValueT]) -> None: ...

    @typing.overload
    def __init__(self, items: typing.Mapping[KeyT, DataT], *, builder: typing.Callable[[DataT], ValueT]) -> None: ...

    def __init__(
        self,
        items: typing.Mapping[KeyT, ValueT] | typing.Mapping[KeyT, DataT],
        *,
        builder: typing.Callable[[DataT], ValueT] | None = None,
    ) -> None:
        self._builder = builder
        self._data = items

    @typing_extensions.override
    def __contains__(self, key: object) -> bool:
        return key in self._data

    @typing_extensions.override
    def __getitem__(self, key: KeyT) -> ValueT:
        entry = self._data[key]

        if self._builder:
            return self._builder(entry)  # type: ignore[arg-type]

        return entry  # type: ignore[return-value]

    @typing_extensions.override
    def __iter__(self) -> typing.Iterator[KeyT]:
        return iter(self._data)

    @typing_extensions.override
    def __len__(self) -> int:
        return len(self._data)

    @typing.overload
    def get_item_at(self, index: int, /) -> ValueT: ...

    @typing.overload
    def get_item_at(self, index: slice, /) -> typing.Sequence[ValueT]: ...

    @typing_extensions.override
    def get_item_at(self, index: slice | int, /) -> ValueT | typing.Sequence[ValueT]:
        return collections.get_index_or_slice(self, index)


class EmptyCacheView(cache.CacheView[typing.Any, typing.Any]):
    """An empty cache view implementation."""

    __slots__: typing.Sequence[str] = ()

    @typing_extensions.override
    def __contains__(self, _: object) -> typing.Literal[False]:
        return False

    @typing_extensions.override
    def __getitem__(self, key: object) -> typing.NoReturn:
        raise KeyError(key)

    @typing_extensions.override
    def __iter__(self) -> typing.Iterator[typing.Any]:
        yield from ()

    @typing_extensions.override
    def __len__(self) -> typing.Literal[0]:
        return 0

    @typing_extensions.override
    def get_item_at(self, index: slice | int) -> typing.NoReturn:
        raise IndexError(index)


@dataclasses.dataclass(slots=True, repr=False)
class GuildRecord:
    """An object used for storing guild specific cached information in-memory.

    This includes references to the cached entities that "belong" to the guild
    by ID if it's globally unique or by object if it's only unique within the
    guild.
    """

    is_available: bool | None = None
    """Whether the cached guild is available or not.

    This will be [`None`][] when no `guild` is also
    [`None`][] else [`bool`][].
    """

    guild: guilds.GatewayGuild | None = None
    """A cached guild object.

    This will be [`None`][] if not cached.
    """

    channels: typing.MutableSet[snowflakes.Snowflake] | None = None
    """A set of the IDs of the guild channels cached for this guild.

    This will be [`None`][] if no channels are cached for this guild.
    """

    threads: typing.MutableSet[snowflakes.Snowflake] | None = None
    """A set of the IDs of the guild threads cached for this guild.

    This will be [`None`][] if no threads are cached for this guild.
    """

    emojis: typing.MutableSet[snowflakes.Snowflake] | None = None
    """A set of the IDs of the emojis cached for this guild.

    This will be [`None`][] if no emojis are cached for this guild.
    """

    stickers: typing.MutableSet[snowflakes.Snowflake] | None = None
    """A sequence of sticker IDs cached for this guild.

    This will be [`None`][] if no stickers are cached for this guild.
    """

    invites: typing.MutableSequence[str] | None = None
    """A set of the [`str`][] codes of the invites cached for this guild.

    This will be [`None`][] if no invites are cached for this guild.
    """

    members: collections.ExtendedMutableMapping[snowflakes.Snowflake, RefCell[MemberData]] | None = None
    """A mapping of user IDs to the objects of members cached for this guild.

    This will be [`None`][] if no members are cached for this guild.
    """

    presences: collections.ExtendedMutableMapping[snowflakes.Snowflake, presences.MemberPresence] | None = None
    """A mapping of user IDs to objects of the presences cached for this guild.

    This will be [`None`][] if no presences are cached for this guild.
    """

    roles: typing.MutableSet[snowflakes.Snowflake] | None = None
    """A set of the IDs of the roles cached for this guild.

    This will be [`None`][] if no roles are cached for this guild.
    """

    voice_states: collections.ExtendedMutableMapping[snowflakes.Snowflake, VoiceStateData] | None = None
    """A mapping of user IDs to objects of the voice states cached for this guild.

    This will be [`None`][] if no voice states are cached for this guild.
    """

    def empty(self) -> bool:
        """Check whether this guild record has any resources attached to it.

        Returns
        -------
        bool
            Whether this guild record has any resources attached to it.
        """
        # As `.is_available` should be paired with `.guild`, we don't need to check both.
        return not any(
            (
                self.channels,
                self.emojis,
                self.guild,
                self.invites,
                self.members,
                self.presences,
                self.roles,
                self.stickers,
                self.threads,
                self.voice_states,
            )
        )


class BaseData(abc.ABC, typing.Generic[ValueT]):
    """A data class used for in-memory storage of entities in a more primitive form.

    !!! note
        This base implementation assumes that all the fields it'll handle will
        be immutable and to handle mutable fields you'll have to override
        build_entity and build_from_entity to explicitly copy them.
    """

    __slots__: typing.Sequence[str] = ()

    @abc.abstractmethod
    def build_entity(self, app: traits.RESTAware, /) -> ValueT:
        """Build an entity object from this data object.

        Parameters
        ----------
        app
            The hikari application the built object should be bound to.

        Returns
        -------
        ValueT
            The initialised entity object.
        """

    @classmethod
    @abc.abstractmethod
    def build_from_entity(cls, entity: ValueT, /) -> Self:
        """Build a data object from an initialised entity.

        Parameters
        ----------
        entity
            The entity object to build a data class from.

        Returns
        -------
        DataT
            The built data class.
        """


def same_model(cached: object, model: object) -> bool:
    """Whether `model` carries exactly the same data as `cached`, which most models' `==` doesn't check."""
    if cached is model:
        return True
    if type(cached) is not type(model) or not isinstance(type(cached), msgspec.StructMeta):
        return False
    return msgspec.structs.astuple(cached) == msgspec.structs.astuple(model)  # type: ignore[arg-type]


def same_user(cached: users_.User, user: users_.User) -> bool:
    """Whether `user` carries exactly the same data as the `cached` user (users compare equal by ID only)."""
    return same_model(cached, user)


def same_member(cached: guilds.Member, member: guilds.Member) -> bool:
    """Whether `member` carries exactly the same data as the `cached` member, down to the same user object."""
    return cached is member or (cached.user is member.user and same_model(cached, member))


def share(model: object, field: str, shared: object) -> None:
    """Point `model.field` at `shared`, an object with the same data as what it holds now."""
    # `shared` carries the same data as what `model` holds (see `same_user`/`same_member`), so swapping it in is
    # invisible to anyone holding `model` and lets the cache keep a single copy.
    if isinstance(type(model), msgspec.StructMeta) and getattr(model, field) is not shared:
        msgspec.structs.force_setattr(typing.cast("msgspec.Struct", model), field, shared)


def _share_user(model: object, field: str, cell: RefCell[users_.User] | None) -> None:
    if cell is not None and getattr(model, field) is not cell.object:
        share(model, field, cell.object)


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class InviteData(BaseData[invites.InviteWithMetadata]):
    """A data model for storing invite data in an in-memory cache."""

    code: str
    type: invites.InviteType
    guild_id: snowflakes.Snowflake | None
    channel_id: snowflakes.Snowflake | None
    inviter: RefCell[users_.User] | None
    target_type: invites.TargetType | None
    target_user: RefCell[users_.User] | None
    target_application: applications.InviteApplication | None
    guild_scheduled_event: scheduled_events_.ScheduledEvent | None
    flags: invites.InviteFlags
    roles: tuple[invites.InviteRole, ...]
    role_ids: tuple[snowflakes.Snowflake, ...]
    uses: int
    max_uses: int | None
    max_age: datetime.timedelta | None
    is_temporary: bool
    created_at: datetime.datetime

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> invites.InviteWithMetadata:
        return invites.InviteWithMetadata(
            code=self.code,
            type=self.type,
            guild_id=self.guild_id,
            channel_id=self.channel_id,
            target_type=self.target_type,
            target_application=self.target_application,
            guild_scheduled_event=self.guild_scheduled_event,
            flags=self.flags,
            roles=self.roles,
            role_ids=self.role_ids,
            uses=self.uses,
            max_uses=self.max_uses,
            max_age=self.max_age,
            is_temporary=self.is_temporary,
            created_at=self.created_at,
            approximate_member_count=None,
            approximate_active_member_count=None,
            channel=None,
            guild=None,
            app=app,
            inviter=typing.cast("users_.UserImpl", self.inviter.object) if self.inviter else None,
            target_user=typing.cast("users_.UserImpl", self.target_user.object) if self.target_user else None,
            expires_at=self.created_at + self.max_age if self.max_age else None,
        )

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls,
        invite: invites.InviteWithMetadata,
        /,
        *,
        inviter: RefCell[users_.User] | None = None,
        target_user: RefCell[users_.User] | None = None,
    ) -> InviteData:
        if not inviter and invite.inviter:
            inviter = RefCell(invite.inviter)

        if not target_user and invite.target_user:
            target_user = RefCell(invite.target_user)

        return cls(
            code=invite.code,
            type=invite.type,
            guild_id=invite.guild_id,
            channel_id=invite.channel_id,
            target_type=invite.target_type,
            target_application=invite.target_application,
            guild_scheduled_event=invite.guild_scheduled_event,
            flags=invite.flags,
            roles=tuple(invite.roles),
            role_ids=tuple(invite.role_ids),
            uses=invite.uses,
            max_uses=invite.max_uses,
            max_age=invite.max_age,
            is_temporary=invite.is_temporary,
            created_at=invite.created_at,
            inviter=inviter,
            target_user=target_user,
        )


@dataclasses.dataclass(slots=True, repr=False)
class MemberData(BaseData[guilds.Member]):
    """A data model for storing member data in an in-memory cache."""

    member: guilds.Member
    user: RefCell[users_.User]
    # meta-attribute
    has_been_deleted: bool = dataclasses.field(default=False, init=False)

    @classmethod
    @typing_extensions.override
    def build_from_entity(cls, member: guilds.Member, /, *, user: RefCell[users_.User] | None = None) -> MemberData:
        _share_user(member, "user", user)
        return cls(member, user or RefCell(member.user))

    @typing_extensions.override
    def build_entity(self, _: traits.RESTAware, /) -> guilds.Member:
        # The user cache shares this cell, and only ever holds full users for members.
        user = typing.cast("users_.UserImpl", self.user.object)
        if self.member.user is not user:
            self.member = self.member.replace(user=user)

        return self.member


@dataclasses.dataclass(slots=True, repr=False)
class KnownCustomEmojiData(BaseData[emojis.KnownCustomEmoji]):
    """A data model for storing known custom emoji data in an in-memory cache."""

    emoji: emojis.KnownCustomEmoji
    user: RefCell[users_.User] | None

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, emoji: emojis.KnownCustomEmoji, /, *, user: RefCell[users_.User] | None = None
    ) -> KnownCustomEmojiData:
        if not user and emoji.user:
            user = RefCell(emoji.user)

        _share_user(emoji, "user", user)
        # We ensure that all emojis that will get cached are guild based
        assert emoji.guild_id is not None

        return cls(emoji, user)

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> emojis.KnownCustomEmoji:
        # The user cache shares this cell, and only ever holds full users for emojis.
        user = typing.cast("users_.UserImpl", self.user.object) if self.user else None
        if self.emoji.user is not user or self.emoji.app is not app:
            self.emoji = self.emoji.replace(app=app, user=user)

        return self.emoji


@dataclasses.dataclass(slots=True, repr=False)
class GuildStickerData(BaseData[stickers_.GuildSticker]):
    """A data model for storing sticker data in an in-memory cache."""

    sticker: stickers_.GuildSticker
    user: RefCell[users_.User] | None

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, sticker: stickers_.GuildSticker, /, *, user: RefCell[users_.User] | None = None
    ) -> GuildStickerData:
        if not user and sticker.user:
            user = RefCell(sticker.user)

        _share_user(sticker, "user", user)
        return cls(sticker, user)

    @typing_extensions.override
    def build_entity(self, _: traits.RESTAware, /) -> stickers_.GuildSticker:
        # The user cache shares this cell, and only ever holds full users for stickers.
        user = typing.cast("users_.UserImpl", self.user.object) if self.user else None
        if self.sticker.user is not user:
            self.sticker = self.sticker.replace(user=user)

        return self.sticker


_PARTIAL_MESSAGE_UPDATE_FIELDS: typing.Final[typing.Sequence[str]] = (
    "content",
    "edited_timestamp",
    "is_pinned",
    "attachments",
    "embeds",
    "components",
    "user_mentions",
    "role_mention_ids",
    "channel_mentions",
    "mentions_everyone",
)


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class MessageData(BaseData[messages.Message]):
    """A model for storing message data in an in-memory cache.

    The parts shared with other cache entries live in reference cells and are
    swapped into the stored message when they change.
    """

    message: messages.Message
    author: RefCell[users_.User]
    actor: RefCell[users_.User] | None
    member: RefCell[MemberData] | None
    user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, RefCell[users_.User]]]
    referenced_message: RefCell[MessageData] | None

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls,
        message: messages.Message,
        /,
        *,
        author: RefCell[users_.User] | None = None,
        actor: RefCell[users_.User] | None = None,
        member: RefCell[MemberData] | None = None,
        user_mentions: undefined.UndefinedOr[
            typing.Mapping[snowflakes.Snowflake, RefCell[users_.User]]
        ] = undefined.UNDEFINED,
        referenced_message: RefCell[MessageData] | None = None,
    ) -> MessageData:
        if not actor and message.actor:
            actor = RefCell(message.actor)

        if not member and message.member:
            member = RefCell(MemberData.build_from_entity(message.member))

        if not user_mentions and message.user_mentions is not undefined.UNDEFINED:
            user_mentions = {user_id: RefCell(user) for user_id, user in message.user_mentions.items()}

        _share_user(message, "author", author)
        _share_user(message, "actor", actor)
        if member is not None:
            share(message, "member", member.object.member)
        if user_mentions is not undefined.UNDEFINED and message.user_mentions is not undefined.UNDEFINED:
            mentioned = message.user_mentions
            for user_id, cell in user_mentions.items():
                if isinstance(mentioned, dict) and mentioned.get(user_id) is not cell.object:
                    mentioned[user_id] = typing.cast("users_.UserImpl", cell.object)  # same data, see `share`

        if message.referenced_message is not None:
            # Reads build it from the cached referenced message (or leave it out when that isn't cached).
            message = message.replace(referenced_message=None)

        return cls(
            message=message,
            author=author or RefCell(message.author),
            actor=actor,
            member=member,
            user_mentions=user_mentions,
            referenced_message=referenced_message,
        )

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> messages.Message:
        # The user cache shares these cells, and only ever holds full users for messages.
        message = self.message
        author = typing.cast("users_.UserImpl", self.author.object)
        actor = typing.cast("users_.UserImpl", self.actor.object) if self.actor else None
        member = self.member.object.build_entity(app) if self.member else None
        referenced_message = self.referenced_message.object.build_entity(app) if self.referenced_message else None

        mention_cells = self.user_mentions
        user_mentions = message.user_mentions
        if mention_cells is undefined.UNDEFINED:
            mentions_changed = user_mentions is not undefined.UNDEFINED
        else:
            mentions_changed = (
                user_mentions is undefined.UNDEFINED
                or len(user_mentions) != len(mention_cells)
                or any(user_mentions.get(user_id) is not cell.object for user_id, cell in mention_cells.items())
            )

        if (
            mentions_changed
            or message.app is not app
            or message.author is not author
            or message.actor is not actor
            or message.member is not member
            or message.referenced_message is not referenced_message
        ):
            if mentions_changed:
                user_mentions = (
                    {user_id: typing.cast("users_.UserImpl", cell.object) for user_id, cell in mention_cells.items()}
                    if mention_cells is not undefined.UNDEFINED
                    else undefined.UNDEFINED
                )

            message = self.message = message.replace(
                app=app,
                author=author,
                actor=actor,
                member=member,
                user_mentions=user_mentions,
                referenced_message=referenced_message,
            )

        return message

    def update(
        self,
        message: messages.PartialMessage,
        /,
        *,
        user_mentions: undefined.UndefinedOr[
            typing.Mapping[snowflakes.Snowflake, RefCell[users_.User]]
        ] = undefined.UNDEFINED,
    ) -> None:
        changes = {
            field: value
            for field in _PARTIAL_MESSAGE_UPDATE_FIELDS
            if (value := getattr(message, field)) is not undefined.UNDEFINED
        }

        if user_mentions is not undefined.UNDEFINED:
            self.user_mentions = user_mentions
        elif message.user_mentions is not undefined.UNDEFINED:
            self.user_mentions = {user_id: RefCell(user) for user_id, user in message.user_mentions.items()}

        if changes:
            self.message = self.message.replace(**changes)


@dataclasses.dataclass(slots=True, repr=False)
class VoiceStateData(BaseData[voices.VoiceState]):
    """A data model for storing voice state data in an in-memory cache."""

    voice_state: voices.VoiceState
    member: RefCell[MemberData] | None

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> voices.VoiceState:
        member = self.member.object.build_entity(app) if self.member else None
        if self.voice_state.member is not member or self.voice_state.app is not app:
            self.voice_state = self.voice_state.replace(app=app, member=member)

        return self.voice_state

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, voice_state: voices.VoiceState, /, *, member: RefCell[MemberData] | None = None
    ) -> VoiceStateData:
        if member is not None:
            share(voice_state, "member", member.object.member)
        return cls(voice_state, member)


@dataclasses.dataclass(slots=True, repr=False)
class RefCell(typing.Generic[ValueT]):
    """Object used to track mutable references to a value in multiple places.

    This is intended to enable reference counting for entities that are only kept
    alive by reference (e.g. user objects) without the use of a "Data" object which
    lowers the time spent building these entities for the objects that reference them.
    """

    object: ValueT
    ref_count: int = dataclasses.field(default=0, kw_only=True)


def unwrap_ref_cell(cell: RefCell[ValueT]) -> ValueT:
    """Unwrap a [`RefCell`][] instance to it's contents.

    Parameters
    ----------
    cell
        The reference cell instance to unwrap.

    Returns
    -------
    ValueT
        The reference cell's content.
    """
    return cell.object


def copy_guild_channel(channel: ChannelT) -> ChannelT:
    """Logic for handling the copying of guild channel objects.

    This exists to copy the permission overwrites mapping attached to guild
    channel objects, since the (frozen) channel only holds a reference to it.
    """
    return channel.replace(permission_overwrites=dict(channel.permission_overwrites))
