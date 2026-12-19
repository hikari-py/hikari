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
    "unwrap_ref_cell",
)

import abc
import dataclasses
import typing

from hikari import embeds as embeds_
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
    from hikari import components as components_
    from hikari import polls as polls_
    from hikari import scheduled_events as scheduled_events_
    from hikari import traits
    from hikari import users as users_
    from hikari.interactions import base_interactions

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


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class MemberData(BaseData[guilds.Member]):
    """A data model for storing member data in an in-memory cache."""

    user: RefCell[users_.User]
    guild_id: snowflakes.Snowflake
    nickname: str | None
    guild_avatar_decoration: users_.AvatarDecoration | None
    guild_avatar_hash: str | None
    guild_banner_hash: str | None
    role_ids: tuple[snowflakes.Snowflake, ...]
    joined_at: datetime.datetime | None
    premium_since: datetime.datetime | None
    is_deaf: undefined.UndefinedOr[bool]
    is_mute: undefined.UndefinedOr[bool]
    is_pending: undefined.UndefinedOr[bool]
    raw_communication_disabled_until: datetime.datetime | None
    guild_flags: guilds.GuildMemberFlags
    # meta-attribute
    has_been_deleted: bool = dataclasses.field(default=False, init=False)

    @classmethod
    @typing_extensions.override
    def build_from_entity(cls, member: guilds.Member, /, *, user: RefCell[users_.User] | None = None) -> MemberData:
        return cls(
            guild_id=member.guild_id,
            nickname=member.nickname,
            joined_at=member.joined_at,
            premium_since=member.premium_since,
            guild_avatar_decoration=member.guild_avatar_decoration,
            guild_avatar_hash=member.guild_avatar_hash,
            guild_banner_hash=member.guild_banner_hash,
            is_deaf=member.is_deaf,
            is_mute=member.is_mute,
            is_pending=member.is_pending,
            user=user or RefCell(member.user),
            raw_communication_disabled_until=member.raw_communication_disabled_until,
            guild_flags=member.guild_flags,
            # role_ids is a special case as it may be mutable so we want to ensure it's
            # immutable when cached.
            role_ids=tuple(member.role_ids),
        )

    @typing_extensions.override
    def build_entity(self, _: traits.RESTAware, /) -> guilds.Member:
        return guilds.Member(
            guild_id=self.guild_id,
            nickname=self.nickname,
            role_ids=self.role_ids,
            joined_at=self.joined_at,
            guild_avatar_decoration=self.guild_avatar_decoration,
            guild_avatar_hash=self.guild_avatar_hash,
            guild_banner_hash=self.guild_banner_hash,
            premium_since=self.premium_since,
            is_deaf=self.is_deaf,
            is_mute=self.is_mute,
            is_pending=self.is_pending,
            raw_communication_disabled_until=self.raw_communication_disabled_until,
            # The user cache shares this cell, and only ever holds full users for members.
            user=typing.cast("users_.UserImpl", self.user.object),
            guild_flags=self.guild_flags,
        )


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class KnownCustomEmojiData(BaseData[emojis.KnownCustomEmoji]):
    """A data model for storing known custom emoji data in an in-memory cache."""

    id: snowflakes.Snowflake
    name: str
    is_animated: bool
    guild_id: snowflakes.Snowflake
    role_ids: tuple[snowflakes.Snowflake, ...]
    user: RefCell[users_.User] | None
    is_colons_required: bool
    is_managed: bool
    is_available: bool

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, emoji: emojis.KnownCustomEmoji, /, *, user: RefCell[users_.User] | None = None
    ) -> KnownCustomEmojiData:
        if not user and emoji.user:
            user = RefCell(emoji.user)

        # We ensure that all emojis that will get cached are guild based
        assert emoji.guild_id is not None

        return cls(
            id=emoji.id,
            name=emoji.name,
            is_animated=emoji.is_animated,
            guild_id=emoji.guild_id,
            is_colons_required=emoji.is_colons_required,
            is_managed=emoji.is_managed,
            is_available=emoji.is_available,
            user=user,
            # role_ids is a special case as it may be a mutable sequence so we want to ensure it's
            # immutable when cached.
            role_ids=tuple(emoji.role_ids),
        )

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> emojis.KnownCustomEmoji:
        return emojis.KnownCustomEmoji(
            id=self.id,
            name=self.name,
            is_animated=self.is_animated,
            guild_id=self.guild_id,
            role_ids=self.role_ids,
            is_colons_required=self.is_colons_required,
            is_managed=self.is_managed,
            is_available=self.is_available,
            app=app,
            # The user cache shares this cell, and only ever holds full users for emojis.
            user=typing.cast("users_.UserImpl", self.user.object) if self.user else None,
        )


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class GuildStickerData(BaseData[stickers_.GuildSticker]):
    """A data model for storing sticker data in an in-memory cache."""

    id: snowflakes.Snowflake
    name: str
    description: str | None
    tag: str
    format_type: stickers_.StickerFormatType | None
    is_available: bool
    guild_id: snowflakes.Snowflake
    user: RefCell[users_.User] | None

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, sticker: stickers_.GuildSticker, /, *, user: RefCell[users_.User] | None = None
    ) -> GuildStickerData:
        if not user and sticker.user:
            user = RefCell(sticker.user)

        return cls(
            id=sticker.id,
            name=sticker.name,
            description=sticker.description,
            guild_id=sticker.guild_id,
            tag=sticker.tag,
            is_available=sticker.is_available,
            format_type=sticker.format_type,
            user=user,
        )

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> stickers_.GuildSticker:
        return stickers_.GuildSticker(
            id=self.id,
            name=self.name,
            description=self.description,
            guild_id=self.guild_id,
            tag=self.tag,
            is_available=self.is_available,
            format_type=self.format_type,
            # The user cache shares this cell, and only ever holds full users for stickers.
            user=typing.cast("users_.UserImpl", self.user.object) if self.user else None,
        )


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class MessageData(BaseData[messages.Message]):
    """A model for storing message data in an in-memory cache."""

    id: snowflakes.Snowflake
    channel_id: snowflakes.Snowflake
    guild_id: snowflakes.Snowflake | None
    channel_type: channels_.ChannelType | None
    author: RefCell[users_.User]
    actor: RefCell[users_.User] | None
    member: RefCell[MemberData] | None
    content: str | None
    timestamp: datetime.datetime
    edited_timestamp: datetime.datetime | None
    is_tts: bool
    user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, RefCell[users_.User]]]
    role_mention_ids: undefined.UndefinedOr[tuple[snowflakes.Snowflake, ...]]
    channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]]
    mentions_everyone: undefined.UndefinedOr[bool]
    attachments: tuple[messages.Attachment, ...]
    embeds: tuple[embeds_.Embed, ...]
    reactions: tuple[messages.Reaction, ...]
    poll: polls_.Poll | None
    is_pinned: bool
    webhook_id: snowflakes.Snowflake | None
    type: messages.MessageType
    activity: messages.MessageActivity | None
    application: messages.MessageApplication | None
    message_reference: messages.MessageReference | None
    flags: messages.MessageFlag
    stickers: tuple[stickers_.PartialSticker, ...]
    nonce: str | int | None
    referenced_message: RefCell[MessageData] | None
    message_snapshots: tuple[messages.MessageSnapshot, ...]
    application_id: snowflakes.Snowflake | None
    components: tuple[components_.TopLevelComponentTypesT, ...]
    thread: channels_.GuildThreadChannel | None
    interaction_metadata: base_interactions.PartialInteractionMetadata | None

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

        channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]] = (
            dict(message.channel_mentions)
            if message.channel_mentions is not undefined.UNDEFINED
            else undefined.UNDEFINED
        )
        role_mention_ids: undefined.UndefinedOr[tuple[snowflakes.Snowflake, ...]] = (
            tuple(message.role_mention_ids)
            if message.role_mention_ids is not undefined.UNDEFINED
            else undefined.UNDEFINED
        )

        return cls(
            id=message.id,
            channel_id=message.channel_id,
            guild_id=message.guild_id,
            channel_type=message.channel_type,
            author=author or RefCell(message.author),
            actor=actor,
            member=member,
            content=message.content,
            timestamp=message.timestamp,
            edited_timestamp=message.edited_timestamp,
            is_tts=message.is_tts,
            user_mentions=user_mentions,
            channel_mentions=channel_mentions,
            role_mention_ids=role_mention_ids,
            mentions_everyone=message.mentions_everyone,
            attachments=tuple(message.attachments),
            embeds=tuple(message.embeds),
            poll=message.poll,
            reactions=tuple(message.reactions),
            is_pinned=message.is_pinned,
            webhook_id=message.webhook_id,
            type=message.type,
            activity=message.activity,
            application=message.application,
            message_reference=message.message_reference,
            flags=message.flags,
            stickers=tuple(message.stickers),
            nonce=message.nonce,
            referenced_message=referenced_message,
            message_snapshots=tuple(message.message_snapshots),
            application_id=message.application_id,
            components=tuple(message.components),
            thread=message.thread,
            interaction_metadata=message.interaction_metadata,
        )

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> messages.Message:
        channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]] = (
            dict(self.channel_mentions) if self.channel_mentions is not undefined.UNDEFINED else undefined.UNDEFINED
        )
        user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, users_.UserImpl]] = (
            {user_id: typing.cast("users_.UserImpl", user.object) for user_id, user in self.user_mentions.items()}
            if self.user_mentions is not undefined.UNDEFINED
            else undefined.UNDEFINED
        )

        return messages.Message(
            id=self.id,
            app=app,
            channel_id=self.channel_id,
            guild_id=self.guild_id,
            channel_type=self.channel_type,
            author=typing.cast("users_.UserImpl", self.author.object),
            actor=typing.cast("users_.UserImpl", self.actor.object) if self.actor else None,
            member=self.member.object.build_entity(app) if self.member else None,
            content=self.content,
            timestamp=self.timestamp,
            edited_timestamp=self.edited_timestamp,
            is_tts=self.is_tts,
            user_mentions=user_mentions,
            channel_mentions=channel_mentions,
            role_mention_ids=self.role_mention_ids,
            mentions_everyone=self.mentions_everyone,
            attachments=self.attachments,
            embeds=tuple(self.embeds),
            poll=self.poll,
            reactions=self.reactions,
            is_pinned=self.is_pinned,
            webhook_id=self.webhook_id,
            type=self.type,
            activity=self.activity,
            application=self.application,
            message_reference=self.message_reference,
            flags=self.flags,
            stickers=self.stickers,
            nonce=self.nonce,
            referenced_message=self.referenced_message.object.build_entity(app) if self.referenced_message else None,
            message_snapshots=self.message_snapshots,
            application_id=self.application_id,
            components=self.components,
            thread=self.thread,
            interaction_metadata=self.interaction_metadata,
        )

    def update(
        self,
        message: messages.PartialMessage,
        /,
        *,
        user_mentions: undefined.UndefinedOr[
            typing.Mapping[snowflakes.Snowflake, RefCell[users_.User]]
        ] = undefined.UNDEFINED,
    ) -> None:
        if message.content is not undefined.UNDEFINED:
            self.content = message.content

        if message.edited_timestamp is not undefined.UNDEFINED:
            self.edited_timestamp = message.edited_timestamp

        if message.is_pinned is not undefined.UNDEFINED:
            self.is_pinned = message.is_pinned

        if message.attachments is not undefined.UNDEFINED:
            self.attachments = tuple(message.attachments)

        if message.embeds is not undefined.UNDEFINED:
            self.embeds = tuple(message.embeds)

        if message.components is not undefined.UNDEFINED:
            self.components = tuple(message.components)

        if user_mentions is not undefined.UNDEFINED:
            self.user_mentions = user_mentions
        elif message.user_mentions is not undefined.UNDEFINED:
            self.user_mentions = {user_id: RefCell(user) for user_id, user in message.user_mentions.items()}

        if message.role_mention_ids is not undefined.UNDEFINED:
            self.role_mention_ids = tuple(message.role_mention_ids)

        if message.channel_mentions is not undefined.UNDEFINED:
            self.channel_mentions = dict(message.channel_mentions)

        if message.mentions_everyone is not undefined.UNDEFINED:
            self.mentions_everyone = message.mentions_everyone


@dataclasses.dataclass(slots=True, kw_only=True, repr=False)
class VoiceStateData(BaseData[voices.VoiceState]):
    """A data model for storing voice state data in an in-memory cache."""

    channel_id: snowflakes.Snowflake | None
    guild_id: snowflakes.Snowflake
    user_id: snowflakes.Snowflake
    is_guild_deafened: bool
    is_guild_muted: bool
    is_self_deafened: bool
    is_self_muted: bool
    is_streaming: bool
    is_suppressed: bool
    is_video_enabled: bool
    member: RefCell[MemberData] | None
    session_id: str
    requested_to_speak_at: datetime.datetime | None

    @typing_extensions.override
    def build_entity(self, app: traits.RESTAware, /) -> voices.VoiceState:
        member = self.member.object.build_entity(app) if self.member else None
        return voices.VoiceState(
            app=app,
            channel_id=self.channel_id,
            guild_id=self.guild_id,
            is_guild_deafened=self.is_guild_deafened,
            is_guild_muted=self.is_guild_muted,
            is_self_deafened=self.is_self_deafened,
            is_self_muted=self.is_self_muted,
            is_streaming=self.is_streaming,
            is_suppressed=self.is_suppressed,
            is_video_enabled=self.is_video_enabled,
            user_id=self.user_id,
            session_id=self.session_id,
            member=member,
            requested_to_speak_at=self.requested_to_speak_at,
        )

    @classmethod
    @typing_extensions.override
    def build_from_entity(
        cls, voice_state: voices.VoiceState, /, *, member: RefCell[MemberData] | None = None
    ) -> VoiceStateData:
        return cls(
            channel_id=voice_state.channel_id,
            guild_id=voice_state.guild_id,
            user_id=voice_state.user_id,
            is_self_deafened=voice_state.is_self_deafened,
            is_self_muted=voice_state.is_self_muted,
            is_guild_deafened=voice_state.is_guild_deafened,
            is_guild_muted=voice_state.is_guild_muted,
            is_streaming=voice_state.is_streaming,
            is_suppressed=voice_state.is_suppressed,
            is_video_enabled=voice_state.is_video_enabled,
            member=member,
            session_id=voice_state.session_id,
            requested_to_speak_at=voice_state.requested_to_speak_at,
        )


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
