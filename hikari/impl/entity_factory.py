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
"""Basic implementation of an entity factory for general bots and HTTP apps."""

from __future__ import annotations

__all__: typing.Sequence[str] = ("EntityFactoryImpl",)

import datetime
import logging
import typing

import msgspec

from hikari import applications as application_models
from hikari import audit_logs as audit_log_models
from hikari import auto_mod as auto_mod_models
from hikari import channels as channel_models
from hikari import colors as color_models
from hikari import commands
from hikari import components as component_models
from hikari import embeds as embed_models
from hikari import emojis as emoji_models
from hikari import errors
from hikari import files
from hikari import guilds as guild_models
from hikari import invites as invite_models
from hikari import messages as message_models
from hikari import monetization as monetization_models
from hikari import permissions as permission_models
from hikari import polls as poll_models
from hikari import presences as presence_models
from hikari import scheduled_events as scheduled_events_models
from hikari import sessions as gateway_models
from hikari import snowflakes
from hikari import stage_instances
from hikari import stickers as sticker_models
from hikari import templates as template_models
from hikari import traits
from hikari import undefined
from hikari import users as user_models
from hikari import voices as voice_models
from hikari import webhooks as webhook_models
from hikari.api import entity_factory
from hikari.interactions import base_interactions
from hikari.interactions import command_interactions
from hikari.interactions import component_interactions
from hikari.interactions import modal_interactions
from hikari.internal import data_binding
from hikari.internal import structs
from hikari.internal import time
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    ValueT = typing.TypeVar("ValueT")
    EntityT = typing.TypeVar("EntityT")
    UndefinedSnowflakeMapping = undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, EntityT]]
    PermissibleGuildChannelT = typing.TypeVar("PermissibleGuildChannelT", bound=channel_models.PermissibleGuildChannel)
    ThreadChannelT = typing.TypeVar("ThreadChannelT", bound=channel_models.GuildThreadChannel)
    InviteT = typing.TypeVar("InviteT", bound=invite_models.Invite)
    InteractionT = typing.TypeVar("InteractionT", bound=base_interactions.PartialInteraction)
    EmojiModelT = typing.TypeVar("EmojiModelT", component_models.ButtonComponent, component_models.SelectMenuOption)


_LOGGER: typing.Final[logging.Logger] = logging.getLogger("hikari.entity_factory")

_interaction_option_type_mapping: dict[int, typing.Callable[[typing.Any], typing.Any]] = {
    commands.OptionType.USER: snowflakes.Snowflake,
    commands.OptionType.CHANNEL: snowflakes.Snowflake,
    commands.OptionType.ROLE: snowflakes.Snowflake,
    commands.OptionType.MENTIONABLE: snowflakes.Snowflake,
    commands.OptionType.ATTACHMENT: snowflakes.Snowflake,
}


def _with_int_cast(cast: typing.Callable[[int], ValueT]) -> typing.Callable[[typing.Any], ValueT]:
    """Wrap a cast to ensure the value passed to it will first be cast to int."""
    return lambda value: cast(int(value))


def _deserialize_seconds_timedelta(seconds: str | int) -> datetime.timedelta:
    return datetime.timedelta(seconds=int(seconds))


def _split_sticker_tags(payload: data_binding.JSONObject) -> data_binding.JSONObject:
    return {**payload, "tags": [tag.strip() for tag in payload["tags"].split(",")]}


def _deserialize_color_gradient(payload: data_binding.JSONObject) -> color_models.ColorGradient:
    return color_models.ColorGradient.of(
        payload["primary_color"], payload.get("secondary_color"), payload.get("tertiary_color")
    )


def _deserialize_day_timedelta(days: str | int) -> datetime.timedelta:
    return datetime.timedelta(days=int(days))


def _deserialize_max_uses(age: int) -> int | None:
    return age if age > 0 else None


def _deserialize_max_age(seconds: int) -> datetime.timedelta | None:
    return datetime.timedelta(seconds=seconds) if seconds > 0 else None


def _by_id(payloads: data_binding.JSONArray) -> dict[str, typing.Any]:
    return {payload["id"]: payload for payload in payloads}


def _role_payload(payload: data_binding.JSONObject) -> data_binding.JSONObject:
    reshaped = {**payload, "colors": payload.get("colors") or {"primary_color": payload["color"]}}
    if tags := payload.get("tags"):
        reshaped.update(tags)
        # These tags are null when set, so only their presence matters.
        for key in ("premium_subscriber", "available_for_purchase", "guild_connections"):
            if key in tags:
                reshaped[key] = True

    return reshaped


def _application_payload(payload: data_binding.JSONObject) -> data_binding.JSONObject:
    reshaped = {**payload, "description": payload["description"] or None}
    if "verify_key" in payload:
        reshaped["verify_key"] = bytes.fromhex(payload["verify_key"])

    return reshaped


def _from_millis(millis: int | None) -> datetime.datetime | None:
    return None if millis is None else time.unix_epoch_to_datetime(millis)


class _UserIdPayload(msgspec.Struct, gc=False):
    id: snowflakes.Snowflake


class _ActivityTimestampsPayload(msgspec.Struct, kw_only=True, gc=False):
    start: int | None = None
    end: int | None = None


class _ActivityPartyPayload(msgspec.Struct, kw_only=True, gc=False):
    id: str | None = None
    size: tuple[int, int] | None = None


class _RichActivityPayload(msgspec.Struct, kw_only=True, gc=False):
    # Discord sends millisecond timestamps, the party size as a pair and the application ID outside the assets.
    name: str
    type: presence_models.ActivityType = presence_models.ActivityType.PLAYING
    created_at: int
    state: str | None = None
    url: str | None = None
    timestamps: _ActivityTimestampsPayload | None = None
    application_id: snowflakes.Snowflake | None = None
    details: str | None = None
    emoji: dict[str, typing.Any] | None = None
    party: _ActivityPartyPayload | None = None
    assets: presence_models.ActivityAssets | None = None
    secrets: presence_models.ActivitySecret | None = None
    instance: bool | None = None
    flags: presence_models.ActivityFlag | None = None
    buttons: list[str] = msgspec.field(default_factory=list[str])

    def build(self, factory: EntityFactoryImpl) -> presence_models.RichActivity:
        timestamps = party = None
        if self.timestamps is not None:
            timestamps = presence_models.ActivityTimestamps(
                start=_from_millis(self.timestamps.start), end=_from_millis(self.timestamps.end)
            )

        if self.party is not None:
            current_size, max_size = self.party.size or (None, None)
            party = presence_models.ActivityParty(id=self.party.id, current_size=current_size, max_size=max_size)

        return presence_models.RichActivity(
            name=self.name,
            state=self.state,
            url=self.url,
            type=self.type,
            created_at=time.unix_epoch_to_datetime(self.created_at),
            timestamps=timestamps,
            application_id=self.application_id,
            details=self.details,
            emoji=factory.deserialize_emoji(self.emoji) if self.emoji else None,
            party=party,
            assets=None if self.assets is None else self.assets.replace(application_id=self.application_id),
            secrets=self.secrets,
            is_instance=self.instance,
            flags=self.flags,
            buttons=self.buttons,
        )


class _MemberPresencePayload(msgspec.Struct, kw_only=True, gc=False):
    user: _UserIdPayload
    guild_id: snowflakes.Snowflake | None = None
    status: presence_models.Status
    activities: list[_RichActivityPayload]
    client_status: presence_models.ClientStatus

    def build(
        self, factory: EntityFactoryImpl, guild_id: undefined.UndefinedOr[snowflakes.Snowflake]
    ) -> presence_models.MemberPresence:
        if guild_id is undefined.UNDEFINED:
            if self.guild_id is None:
                msg = "guild_id"
                raise KeyError(msg)

            guild_id = self.guild_id

        return presence_models.MemberPresence(
            user_id=self.user.id,
            guild_id=guild_id,
            visible_status=self.status,
            activities=[activity.build(factory) for activity in self.activities],
            client_status=self.client_status,
        )


def _load_array(payload: data_binding.JSONArray | msgspec.Raw) -> data_binding.JSONArray:
    if isinstance(payload, msgspec.Raw):
        return typing.cast("data_binding.JSONArray", data_binding.default_json_loads(payload))
    return payload


class _WireBuilders(typing.NamedTuple):
    """The parts of a wire payload the factory running the decode still builds by hand."""

    components: typing.Callable[[data_binding.JSONArray], typing.Sequence[component_models.TopLevelComponentTypesT]]
    interaction_metadata: typing.Callable[[data_binding.JSONObject], base_interactions.PartialInteractionMetadata]
    poll: typing.Callable[[data_binding.JSONObject], poll_models.Poll]
    guild_thread: typing.Callable[..., channel_models.GuildThreadChannel]
    modal_components: typing.Callable[
        [data_binding.JSONArray], typing.Sequence[component_models.ModalActionRowComponent]
    ]
    role: typing.Callable[..., guild_models.Role]


_DEFAULT_AUTO_ARCHIVE_DURATION: typing.Final[datetime.timedelta] = datetime.timedelta(days=1)


class _BuildersRef:
    # Set by every entity factory: the builders don't depend on factory state, so any instance's will do.
    __slots__: typing.Sequence[str] = ("builders",)

    def __init__(self) -> None:
        self.builders: _WireBuilders | None = None


_BUILDERS: typing.Final[_BuildersRef] = _BuildersRef()


def _builders() -> _WireBuilders:
    builders = _BUILDERS.builders
    assert builders is not None, "only set while a wire class decodes"
    return builders


# Wire classes are private subclasses that decode the shape Discord sends (from a dict or straight from JSON bytes),
# fix it up in `__post_init__` and then become the public class with `structs.retype`. They only re-annotate fields,
# never add any, and the re-annotations are hidden from type checkers (they're incompatible overrides on purpose).
# `wire: typing.Any = self` reads those fields while they still hold the wire shape.


class _EmojiWire(emoji_models.CustomEmoji, kw_only=True):
    if not typing.TYPE_CHECKING:
        id: snowflakes.Snowflake | None = None

    def __post_init__(self) -> None:
        if typing.cast("snowflakes.Snowflake | None", self.id) is not None:
            structs.retype(self, emoji_models.CustomEmoji)


def _emoji_from_wire(emoji: _EmojiWire) -> emoji_models.UnicodeEmoji | emoji_models.CustomEmoji:
    # A unicode emoji is a str subclass, so it can't take over the wire instance.
    wire: typing.Any = emoji
    return emoji_models.UnicodeEmoji(wire.name) if wire.id is None else emoji


class _ReactionWire(message_models.Reaction, kw_only=True):
    if not typing.TYPE_CHECKING:
        count_details: message_models.ReactionCountDetails | None = None
        emoji: _EmojiWire
        is_me: bool = msgspec.field(name="me")
        is_me_burst: bool = msgspec.field(default=False, name="me_burst")
        burst_colors: list[str] = []

    def __post_init__(self) -> None:
        wire: typing.Any = self
        if wire.count_details is None:
            count_details = message_models.ReactionCountDetails(burst=0, normal=self.count)
            msgspec.structs.force_setattr(self, "count_details", count_details)

        msgspec.structs.force_setattr(self, "emoji", _emoji_from_wire(wire.emoji))
        burst_colors = [color_models.Color.from_hex_code(color) for color in wire.burst_colors]
        msgspec.structs.force_setattr(self, "burst_colors", burst_colors)
        structs.retype(self, message_models.Reaction)


class _EmbedImageWire(embed_models.EmbedImage, kw_only=True):
    if not typing.TYPE_CHECKING:
        resource: files.URL | None = msgspec.field(default=None, name="url")

    def __post_init__(self) -> None:
        structs.retype(self, embed_models.EmbedImage)


class _EmbedVideoWire(embed_models.EmbedVideo, kw_only=True):
    if not typing.TYPE_CHECKING:
        resource: files.URL | None = msgspec.field(default=None, name="url")

    def __post_init__(self) -> None:
        structs.retype(self, embed_models.EmbedVideo)


class _EmbedFooterWire(msgspec.Struct, kw_only=True, gc=False):
    text: str | None = None
    icon_url: str | None = None
    proxy_icon_url: str | None = None


class _EmbedAuthorWire(msgspec.Struct, kw_only=True, gc=False):
    name: str | None = None
    url: str | None = None
    icon_url: str | None = None
    proxy_icon_url: str | None = None


def _embed_icon(url: str | None, proxy_url: str | None) -> embed_models.EmbedResourceWithProxy | None:
    if url is None:
        return None

    # Decoded embed resources are URLs, like the ones msgspec builds for `url` fields.
    resource = typing.cast("files.Resource[files.AsyncReader]", files.URL(url))
    proxy_resource = (
        None if proxy_url is None else typing.cast("files.Resource[files.AsyncReader]", files.URL(proxy_url))
    )
    return embed_models.EmbedResourceWithProxy(resource=resource, proxy_resource=proxy_resource)


class _EmbedWire(embed_models.Embed, kw_only=True):
    # Empty parts and media without a URL mean "not set", and Discord flattens the author and footer icons.
    if not typing.TYPE_CHECKING:
        image: _EmbedImageWire | None = None
        thumbnail: _EmbedImageWire | None = None
        video: _EmbedVideoWire | None = None
        author: _EmbedAuthorWire | None = None
        footer: _EmbedFooterWire | None = None

    @typing_extensions.override
    def __post_init__(self) -> None:
        wire: typing.Any = self
        for key in ("image", "thumbnail", "video"):
            if (media := getattr(wire, key)) is not None and media.resource is None:
                msgspec.structs.force_setattr(self, key, None)

        if (provider := self.provider) is not None and provider.name is None and provider.url is None:
            msgspec.structs.force_setattr(self, "provider", None)

        if (author := wire.author) is not None:
            if author.name is None and author.url is None and author.icon_url is None:
                msgspec.structs.force_setattr(self, "author", None)
            else:
                icon = _embed_icon(author.icon_url, author.proxy_icon_url)
                msgspec.structs.force_setattr(
                    self, "author", embed_models.EmbedAuthor(name=author.name, url=author.url, icon=icon)
                )

        if (footer := wire.footer) is not None:
            if footer.text is None and footer.icon_url is None:
                msgspec.structs.force_setattr(self, "footer", None)
            else:
                icon = _embed_icon(footer.icon_url, footer.proxy_icon_url)
                msgspec.structs.force_setattr(self, "footer", embed_models.EmbedFooter(text=footer.text, icon=icon))

        structs.retype(self, embed_models.Embed)


class _ButtonWire(component_models.ButtonComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        emoji: _EmojiWire | None = None

    def __post_init__(self) -> None:
        if (emoji := typing.cast("_EmojiWire | None", self.emoji)) is not None:
            msgspec.structs.force_setattr(self, "emoji", _emoji_from_wire(emoji))

        structs.retype(self, component_models.ButtonComponent)


class _SelectMenuOptionWire(component_models.SelectMenuOption, kw_only=True):
    if not typing.TYPE_CHECKING:
        emoji: _EmojiWire | None = None

    def __post_init__(self) -> None:
        if (emoji := typing.cast("_EmojiWire | None", self.emoji)) is not None:
            msgspec.structs.force_setattr(self, "emoji", _emoji_from_wire(emoji))

        structs.retype(self, component_models.SelectMenuOption)


class _TextSelectMenuWire(component_models.TextSelectMenuComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        options: list[_SelectMenuOptionWire] = []

    def __post_init__(self) -> None:
        structs.retype(self, component_models.TextSelectMenuComponent)


class _SelectMenuWire(component_models.SelectMenuComponent, kw_only=True):
    # SelectMenuComponent covers the user, role and mentionable menus, so each gets a tagged wire class.
    def __post_init__(self) -> None:
        structs.retype(self, component_models.SelectMenuComponent)


class _UserSelectMenuWire(
    _SelectMenuWire, kw_only=True, tag_field="type", tag=component_models.ComponentType.USER_SELECT_MENU.value
):
    if not typing.TYPE_CHECKING:
        type: component_models.ComponentType = structs.tag_type_field(component_models.ComponentType.USER_SELECT_MENU)


class _RoleSelectMenuWire(
    _SelectMenuWire, kw_only=True, tag_field="type", tag=component_models.ComponentType.ROLE_SELECT_MENU.value
):
    if not typing.TYPE_CHECKING:
        type: component_models.ComponentType = structs.tag_type_field(component_models.ComponentType.ROLE_SELECT_MENU)


class _MentionableSelectMenuWire(
    _SelectMenuWire, kw_only=True, tag_field="type", tag=component_models.ComponentType.MENTIONABLE_SELECT_MENU.value
):
    if not typing.TYPE_CHECKING:
        type: component_models.ComponentType = structs.tag_type_field(
            component_models.ComponentType.MENTIONABLE_SELECT_MENU
        )


class _ContentScanWire(msgspec.Struct, gc=False):
    flags: component_models.ContentScanFlag | None = None


class _MediaWire(component_models.MediaResource, kw_only=True):
    if not typing.TYPE_CHECKING:
        resource: str = msgspec.field(name="url")
        proxy_resource: str | None = msgspec.field(default=None, name="proxy_url")
        width: undefined.UndefinedNoneOr[int] = undefined.UNDEFINED
        height: undefined.UndefinedNoneOr[int] = undefined.UNDEFINED
        content_type: undefined.UndefinedNoneOr[str] = undefined.UNDEFINED
        loading_state: undefined.UndefinedNoneOr[component_models.MediaLoadingType] = undefined.UNDEFINED
        content_scan_flags: _ContentScanWire | None = msgspec.field(
            default=undefined.UNDEFINED, name="content_scan_metadata"
        )

    def __post_init__(self) -> None:
        wire: typing.Any = self
        msgspec.structs.force_setattr(self, "resource", files.ensure_resource(wire.resource))
        if wire.proxy_resource is not None:
            msgspec.structs.force_setattr(self, "proxy_resource", files.ensure_resource(wire.proxy_resource))

        # An unknown (0) loading state means none.
        if wire.loading_state == 0:
            msgspec.structs.force_setattr(self, "loading_state", None)

        if (scan := wire.content_scan_flags) is not undefined.UNDEFINED:
            flags = undefined.UNDEFINED if scan is None or scan.flags is None else scan.flags
            msgspec.structs.force_setattr(self, "content_scan_flags", flags)

        structs.retype(self, component_models.MediaResource)


class _ThumbnailWire(component_models.ThumbnailComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        media: _MediaWire

    def __post_init__(self) -> None:
        structs.retype(self, component_models.ThumbnailComponent)


class _MediaGalleryItemWire(component_models.MediaGalleryItem, kw_only=True):
    if not typing.TYPE_CHECKING:
        media: _MediaWire

    def __post_init__(self) -> None:
        structs.retype(self, component_models.MediaGalleryItem)


class _MediaGalleryWire(component_models.MediaGalleryComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        items: list[_MediaGalleryItemWire]

    def __post_init__(self) -> None:
        structs.retype(self, component_models.MediaGalleryComponent)


class _FileWire(component_models.FileComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        file: _MediaWire

    def __post_init__(self) -> None:
        structs.retype(self, component_models.FileComponent)


class _SectionWire(component_models.SectionComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        components: list[component_models.TextDisplayComponent]
        accessory: _ButtonWire | _ThumbnailWire

    def __post_init__(self) -> None:
        structs.retype(self, component_models.SectionComponent)


_MessageActionRowWire = component_models.ActionRowComponent[
    _ButtonWire
    | _TextSelectMenuWire
    | _UserSelectMenuWire
    | _RoleSelectMenuWire
    | _MentionableSelectMenuWire
    | component_models.ChannelSelectMenuComponent
]
_ContainerChildWire = (
    _MessageActionRowWire
    | component_models.TextDisplayComponent
    | _SectionWire
    | _MediaGalleryWire
    | component_models.SeparatorComponent
    | _FileWire
)


class _ContainerWire(component_models.ContainerComponent, kw_only=True):
    if not typing.TYPE_CHECKING:
        id: int | None = None
        accent_color: color_models.Color | None = None
        components: list[_ContainerChildWire]

    def __post_init__(self) -> None:
        if not self.accent_color:
            msgspec.structs.force_setattr(self, "accent_color", None)

        structs.retype(self, component_models.ContainerComponent)


# Component trees decode in one pass, dispatched on their `type` tags. A type missing from these (unknown, or not
# allowed there) fails the whole tree, which the factory then builds one component at a time, skipping those.
class _TopLevelComponentsWire(msgspec.Struct, gc=False):
    if typing.TYPE_CHECKING:
        components: list[component_models.TopLevelComponentTypesT]
    else:
        components: list[_ContainerChildWire | _ContainerWire]


class _ModalComponentsWire(msgspec.Struct, gc=False):
    components: list[component_models.ModalActionRowComponent]


# Guild channels and threads are tagged on `type` too, so channel lists decode in one pass.


def _finish_guild_channel(
    channel: channel_models.PermissibleGuildChannel, tp: type[channel_models.PermissibleGuildChannel]
) -> None:
    # Discord sends a list, the model maps each overwrite by its ID.
    wire: typing.Any = channel
    overwrites = {overwrite.id: overwrite for overwrite in wire.permission_overwrites}
    msgspec.structs.force_setattr(channel, "permission_overwrites", overwrites)
    structs.retype(channel, tp)


def _fix_default_auto_archive_duration(
    channel: channel_models.GuildTextChannel
    | channel_models.GuildNewsChannel
    | channel_models.GuildForumChannel
    | channel_models.GuildMediaChannel,
) -> None:
    # Discord sends minutes, msgspec reads integers as seconds. Old channels leave it out.
    minutes = typing.cast("datetime.timedelta | None", channel.default_auto_archive_duration)
    duration = _DEFAULT_AUTO_ARCHIVE_DURATION if minutes is None else minutes * 60
    msgspec.structs.force_setattr(channel, "default_auto_archive_duration", duration)


class _GuildCategoryWire(
    channel_models.GuildCategory, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_CATEGORY.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_CATEGORY)
        permission_overwrites: list[channel_models.PermissionOverwrite]

    def __post_init__(self) -> None:
        _finish_guild_channel(self, channel_models.GuildCategory)


class _GuildTextChannelWire(
    channel_models.GuildTextChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_TEXT.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_TEXT)
        permission_overwrites: list[channel_models.PermissionOverwrite]

    def __post_init__(self) -> None:
        _fix_default_auto_archive_duration(self)
        _finish_guild_channel(self, channel_models.GuildTextChannel)


class _GuildNewsChannelWire(
    channel_models.GuildNewsChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_NEWS.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_NEWS)
        permission_overwrites: list[channel_models.PermissionOverwrite]

    def __post_init__(self) -> None:
        _fix_default_auto_archive_duration(self)
        _finish_guild_channel(self, channel_models.GuildNewsChannel)


class _GuildVoiceChannelWire(
    channel_models.GuildVoiceChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_VOICE.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_VOICE)
        permission_overwrites: list[channel_models.PermissionOverwrite]

    def __post_init__(self) -> None:
        _finish_guild_channel(self, channel_models.GuildVoiceChannel)


class _GuildStageChannelWire(
    channel_models.GuildStageChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_STAGE.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_STAGE)
        permission_overwrites: list[channel_models.PermissionOverwrite]

    def __post_init__(self) -> None:
        _finish_guild_channel(self, channel_models.GuildStageChannel)


class _DefaultReactionWire(msgspec.Struct, gc=False):
    emoji_id: snowflakes.Snowflake | None = None
    emoji_name: str | None = None


class _ForumTagWire(msgspec.Struct, gc=False):
    id: snowflakes.Snowflake
    name: str
    moderated: bool = False
    emoji_id: snowflakes.Snowflake | None = None
    emoji_name: str | None = None

    def build(self) -> channel_models.ForumTag:
        emoji = int(self.emoji_id) if self.emoji_id else self.emoji_name or None
        return channel_models.ForumTag(id=self.id, name=self.name, moderated=self.moderated, emoji=emoji)


def _finish_thread_only_channel(
    channel: channel_models.GuildForumChannel | channel_models.GuildMediaChannel,
    tp: type[channel_models.GuildForumChannel | channel_models.GuildMediaChannel],
) -> None:
    wire: typing.Any = channel
    # Discord may send None here for old channels, but they are just LATEST_ACTIVITY
    if wire.default_sort_order is None:
        msgspec.structs.force_setattr(channel, "default_sort_order", channel_models.ForumSortOrderType.LATEST_ACTIVITY)

    # The ID's slot holds the whole default reaction until here.
    reaction: _DefaultReactionWire | None = wire.default_reaction_emoji_id
    emoji_id = reaction.emoji_id or None if reaction else None
    emoji_name = emoji_models.UnicodeEmoji(reaction.emoji_name) if reaction and reaction.emoji_name else None
    msgspec.structs.force_setattr(channel, "default_reaction_emoji_id", emoji_id)
    msgspec.structs.force_setattr(channel, "default_reaction_emoji_name", emoji_name)
    msgspec.structs.force_setattr(channel, "available_tags", [tag.build() for tag in wire.available_tags])
    _fix_default_auto_archive_duration(channel)
    _finish_guild_channel(channel, tp)


class _GuildForumChannelWire(
    channel_models.GuildForumChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_FORUM.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_FORUM)
        permission_overwrites: list[channel_models.PermissionOverwrite]
        default_sort_order: channel_models.ForumSortOrderType | None = None
        default_reaction_emoji_id: _DefaultReactionWire | None = msgspec.field(
            default=None, name="default_reaction_emoji"
        )
        available_tags: list[_ForumTagWire] = []

    def __post_init__(self) -> None:
        _finish_thread_only_channel(self, channel_models.GuildForumChannel)


class _GuildMediaChannelWire(
    channel_models.GuildMediaChannel, kw_only=True, tag_field="type", tag=channel_models.ChannelType.GUILD_MEDIA.value
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_MEDIA)
        permission_overwrites: list[channel_models.PermissionOverwrite]
        default_sort_order: channel_models.ForumSortOrderType | None = None
        default_reaction_emoji_id: _DefaultReactionWire | None = msgspec.field(
            default=None, name="default_reaction_emoji"
        )
        available_tags: list[_ForumTagWire] = []

    def __post_init__(self) -> None:
        _finish_thread_only_channel(self, channel_models.GuildMediaChannel)


class _ThreadMemberWire(channel_models.ThreadMember, kw_only=True):
    # The thread fills in its ID; the user ID is missing in GUILD_CREATE, where the caller fills it in.
    if not typing.TYPE_CHECKING:
        thread_id: snowflakes.Snowflake | None = msgspec.field(default=None, name="id")
        user_id: snowflakes.Snowflake | None = None


def _finish_thread(thread: channel_models.GuildThreadChannel, tp: type[channel_models.GuildThreadChannel]) -> None:
    if (member := thread.member) is not None:
        msgspec.structs.force_setattr(member, "thread_id", thread.id)
        structs.retype(member, channel_models.ThreadMember)

    # Discord sends minutes, msgspec reads integers as seconds.
    metadata = thread.metadata
    msgspec.structs.force_setattr(metadata, "auto_archive_duration", metadata.auto_archive_duration * 60)
    structs.retype(thread, tp)


class _GuildNewsThreadWire(
    channel_models.GuildNewsThread,
    kw_only=True,
    tag_field="type",
    tag=channel_models.ChannelType.GUILD_NEWS_THREAD.value,
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_NEWS_THREAD)
        member: _ThreadMemberWire | None = None

    def __post_init__(self) -> None:
        _finish_thread(self, channel_models.GuildNewsThread)


class _GuildPublicThreadWire(
    channel_models.GuildPublicThread,
    kw_only=True,
    tag_field="type",
    tag=channel_models.ChannelType.GUILD_PUBLIC_THREAD.value,
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_PUBLIC_THREAD)
        member: _ThreadMemberWire | None = None

    def __post_init__(self) -> None:
        _finish_thread(self, channel_models.GuildPublicThread)


class _GuildPrivateThreadWire(
    channel_models.GuildPrivateThread,
    kw_only=True,
    tag_field="type",
    tag=channel_models.ChannelType.GUILD_PRIVATE_THREAD.value,
):
    if not typing.TYPE_CHECKING:
        type: channel_models.ChannelType = structs.tag_type_field(channel_models.ChannelType.GUILD_PRIVATE_THREAD)
        member: _ThreadMemberWire | None = None

    def __post_init__(self) -> None:
        _finish_thread(self, channel_models.GuildPrivateThread)


if typing.TYPE_CHECKING:
    _GUILD_CHANNEL_LIST: type[list[channel_models.PermissibleGuildChannel]]
    _GUILD_THREAD_LIST: type[list[channel_models.GuildThreadChannel]]
else:
    _GUILD_CHANNEL_LIST = list[
        _GuildCategoryWire
        | _GuildTextChannelWire
        | _GuildNewsChannelWire
        | _GuildVoiceChannelWire
        | _GuildStageChannelWire
        | _GuildForumChannelWire
        | _GuildMediaChannelWire
    ]
    _GUILD_THREAD_LIST = list[_GuildNewsThreadWire | _GuildPublicThreadWire | _GuildPrivateThreadWire]


class _MessageApplicationWire(message_models.MessageApplication, kw_only=True):
    def __post_init__(self) -> None:
        if self.description == "":
            msgspec.structs.force_setattr(self, "description", None)

        structs.retype(self, message_models.MessageApplication)


class _NestedMemberWire(guild_models.Member, kw_only=True):
    # Discord sends the guild ID next to the member, so the payload holding it calls `finish`.
    def finish(self, guild_id: snowflakes.Snowflake) -> None:
        """Fill in the guild ID and become a [`hikari.guilds.Member`][]. Only valid while decoding."""
        structs.retype(self, guild_models.Member)
        structs.fix_member(self, guild_id)


class _MessageMemberWire(_NestedMemberWire, kw_only=True):
    # Discord sends the user next to the member too, so the message fills it in.
    if not typing.TYPE_CHECKING:
        user: user_models.UserImpl | None = None


class _RoleTagsWire(msgspec.Struct, kw_only=True, gc=False):
    bot_id: snowflakes.Snowflake | None = None
    integration_id: snowflakes.Snowflake | None = None
    subscription_listing_id: snowflakes.Snowflake | None = None
    # These are null when set, so only their presence matters.
    premium_subscriber: msgspec.UnsetType | None = msgspec.UNSET
    available_for_purchase: msgspec.UnsetType | None = msgspec.UNSET
    guild_connections: msgspec.UnsetType | None = msgspec.UNSET


class _RoleWire(guild_models.Role, kw_only=True):
    if not typing.TYPE_CHECKING:
        # `bot_id` only comes inside `tags`, so its slot takes the `tags` until `__post_init__`.
        bot_id: _RoleTagsWire | None = msgspec.field(default=None, name="tags")
        colors: color_models.ColorGradient | None = None

    def __post_init__(self) -> None:
        wire: typing.Any = self
        if wire.colors is None:
            msgspec.structs.force_setattr(self, "colors", color_models.ColorGradient(primary_color=self.color))

        if (tags := wire.bot_id) is not None:
            msgspec.structs.force_setattr(self, "bot_id", tags.bot_id)
            for key in ("integration_id", "subscription_listing_id"):
                if (value := getattr(tags, key)) is not None:
                    msgspec.structs.force_setattr(self, key, value)

            msgspec.structs.force_setattr(self, "is_premium_subscriber_role", tags.premium_subscriber is None)
            msgspec.structs.force_setattr(self, "is_available_for_purchase", tags.available_for_purchase is None)
            msgspec.structs.force_setattr(self, "is_guild_linked_role", tags.guild_connections is None)

        structs.retype(self, guild_models.Role)


class _VoiceStateWire(voice_models.VoiceState, kw_only=True):
    if not typing.TYPE_CHECKING:
        guild_id: snowflakes.Snowflake | None = None
        is_streaming: bool | None = msgspec.field(default=False, name="self_stream")
        member: _NestedMemberWire | None = None

    # The guild ID (and with it the member) is finished by the factory, which may be passed one.
    def __post_init__(self) -> None:
        wire: typing.Any = self
        if wire.is_streaming is None:
            msgspec.structs.force_setattr(self, "is_streaming", False)

        structs.retype(self, voice_models.VoiceState)


class _GuildCreateVoiceStateWire(_VoiceStateWire, kw_only=True):
    # The member comes from the guild's members, so the payload's is skipped.
    if not typing.TYPE_CHECKING:
        member: guild_models.Member | None = msgspec.field(default=None, name="__hikari_member__")


class _MessageSnapshotWire(msgspec.Struct, kw_only=True, gc=False):
    # Not a subclass: it needs a field for the legacy `stickers` key, which MessageSnapshot has no slot to borrow.
    type: message_models.MessageType
    content: str | None = None
    embeds: list[_EmbedWire] = []
    attachments: list[message_models.Attachment] = []
    timestamp: undefined.UndefinedOr[datetime.datetime] = undefined.UNDEFINED
    edited_timestamp: datetime.datetime | None = None
    flags: undefined.UndefinedOr[message_models.MessageFlag] = undefined.UNDEFINED
    sticker_items: list[sticker_models.PartialSticker] | None = None
    stickers: list[sticker_models.PartialSticker] | None = None
    mentions: list[user_models.UserImpl] | None = None
    mention_roles: list[snowflakes.Snowflake] | None = None
    components: list[typing.Any] | None = None


class _MessageSnapshotEnvelope(msgspec.Struct, kw_only=True, gc=False):
    message: _MessageSnapshotWire

    def build(self, builders: _WireBuilders) -> message_models.MessageSnapshot:
        wire = self.message
        stickers = wire.sticker_items if wire.sticker_items is not None else wire.stickers
        return message_models.MessageSnapshot(
            type=wire.type,
            content=wire.content or None,
            embeds=wire.embeds,
            attachments=wire.attachments,
            timestamp=wire.timestamp,
            edited_timestamp=wire.edited_timestamp,
            flags=wire.flags,
            stickers=stickers or [],
            user_mentions={user.id: user for user in wire.mentions} if wire.mentions else {},
            role_mention_ids=wire.mention_roles or [],
            components=builders.components(wire.components) if wire.components else [],
        )


def _fix_message_wire(message: message_models.PartialMessage, *, partial: bool) -> None:
    # Empty mentions and components are left unset, which partial messages expose.
    wire: typing.Any = message
    author = wire.author
    guild_id = wire.guild_id
    member = wire.member
    if member and guild_id is not None and author is not undefined.UNDEFINED:
        msgspec.structs.force_setattr(member, "user", author)
        member.finish(guild_id)
    elif member or guild_id is None or author is undefined.UNDEFINED:
        msgspec.structs.force_setattr(message, "member", None)
    elif partial:
        # A guild message with an author but no member (webhooks)
        msgspec.structs.force_setattr(message, "member", undefined.UNDEFINED)

    if wire.content == "":
        msgspec.structs.force_setattr(message, "content", None)

    for key in ("user_mentions", "channel_mentions"):
        mentions = getattr(wire, key)
        by_id = {mention.id: mention for mention in mentions} if mentions else undefined.UNDEFINED if partial else {}
        msgspec.structs.force_setattr(message, key, by_id)

    if not wire.role_mention_ids:
        msgspec.structs.force_setattr(message, "role_mention_ids", undefined.UNDEFINED if partial else [])

    builders = _builders()
    if components := wire.components:
        msgspec.structs.force_setattr(message, "components", builders.components(components))
    else:
        msgspec.structs.force_setattr(message, "components", undefined.UNDEFINED if partial else [])

    if (poll := wire.poll) is not None and poll is not undefined.UNDEFINED:
        msgspec.structs.force_setattr(message, "poll", builders.poll(poll))

    snapshots = wire.message_snapshots
    msgspec.structs.force_setattr(
        message, "message_snapshots", [snapshot.build(builders) for snapshot in snapshots] if snapshots else []
    )

    # Old messages still send `stickers` instead of `sticker_items`.
    if wire.stickers is None:
        legacy = wire._legacy_stickers  # noqa: SLF001 - our own decoding slot
        stickers: typing.Any = legacy if legacy is not None else undefined.UNDEFINED if partial else []
        msgspec.structs.force_setattr(message, "stickers", stickers)

    msgspec.structs.force_setattr(message, "_legacy_stickers", None)

    if metadata := wire.interaction_metadata:
        msgspec.structs.force_setattr(message, "interaction_metadata", builders.interaction_metadata(metadata))


class _PartialMessageWire(message_models.PartialMessage, kw_only=True):
    if not typing.TYPE_CHECKING:
        _legacy_stickers: list[sticker_models.PartialSticker] | None = msgspec.field(default=None, name="stickers")
        stickers: list[sticker_models.PartialSticker] | None = msgspec.field(default=None, name="sticker_items")
        member: _MessageMemberWire | None = undefined.UNDEFINED
        user_mentions: list[user_models.UserImpl] | None = msgspec.field(default=None, name="mentions")
        role_mention_ids: list[snowflakes.Snowflake] | None = msgspec.field(default=None, name="mention_roles")
        channel_mentions: list[channel_models.PartialChannel] | None = msgspec.field(
            default=None, name="mention_channels"
        )
        embeds: list[_EmbedWire] = undefined.UNDEFINED
        poll: typing.Any = undefined.UNDEFINED
        reactions: list[_ReactionWire] = undefined.UNDEFINED
        application: _MessageApplicationWire | None = undefined.UNDEFINED
        # Discord sends the full message
        referenced_message: _MessageWire | None = undefined.UNDEFINED
        message_snapshots: list[_MessageSnapshotEnvelope] | None = None
        components: list[typing.Any] | None = None
        interaction_metadata: typing.Any = None

    def __post_init__(self) -> None:
        _fix_message_wire(self, partial=True)
        structs.retype(self, message_models.PartialMessage)


class _MessageWire(message_models.Message, kw_only=True):
    if not typing.TYPE_CHECKING:
        _legacy_stickers: list[sticker_models.PartialSticker] | None = msgspec.field(default=None, name="stickers")
        stickers: list[sticker_models.PartialSticker] | None = msgspec.field(default=None, name="sticker_items")
        member: _MessageMemberWire | None = None
        user_mentions: list[user_models.UserImpl] | None = msgspec.field(default=None, name="mentions")
        role_mention_ids: list[snowflakes.Snowflake] | None = msgspec.field(default=None, name="mention_roles")
        channel_mentions: list[channel_models.PartialChannel] | None = msgspec.field(
            default=None, name="mention_channels"
        )
        embeds: list[_EmbedWire]
        poll: typing.Any = None
        reactions: list[_ReactionWire] = []
        application: _MessageApplicationWire | None = None
        referenced_message: _PartialMessageWire | None = None
        message_snapshots: list[_MessageSnapshotEnvelope] | None = None
        components: list[typing.Any] | None = None
        interaction_metadata: typing.Any = None
        # Threads are dispatched on their type
        thread: typing.Any = None

    def __post_init__(self) -> None:
        _fix_message_wire(self, partial=False)
        wire: typing.Any = self
        if thread := wire.thread:
            msgspec.structs.force_setattr(self, "thread", _builders().guild_thread(thread))
        else:
            msgspec.structs.force_setattr(self, "thread", None)

        structs.retype(self, message_models.Message)


class _InteractionMemberWire(base_interactions.InteractionMember, kw_only=True):
    # The interaction fills in the guild ID, and the user for resolved members.
    if not typing.TYPE_CHECKING:
        user: user_models.UserImpl | None = None


def _fix_interaction_member(
    member: base_interactions.InteractionMember, guild_id: snowflakes.Snowflake | None
) -> base_interactions.InteractionMember:
    structs.retype(member, base_interactions.InteractionMember)
    structs.fix_member(member, guild_id)
    return member


class _ResolvedWire(base_interactions.ResolvedOptionData, kw_only=True):
    if not typing.TYPE_CHECKING:
        attachments: dict[snowflakes.Snowflake, message_models.Attachment] | None = None
        channels: dict[snowflakes.Snowflake, base_interactions.InteractionChannel] | None = None
        members: dict[snowflakes.Snowflake, _InteractionMemberWire] | None = None
        messages: dict[snowflakes.Snowflake, _MessageWire] | None = None
        roles: dict[snowflakes.Snowflake, typing.Any] | None = None
        users: dict[snowflakes.Snowflake, user_models.UserImpl] | None = None

    def __post_init__(self) -> None:
        for key in ("attachments", "channels", "members", "messages", "roles", "users"):
            if getattr(self, key) is None:
                msgspec.structs.force_setattr(self, key, {})


def _fix_interaction_channel(channel: base_interactions.InteractionChannel | None) -> None:
    # Discord sends minutes, msgspec reads integers as seconds.
    if channel is not None and (metadata := channel.thread_metadata) is not None:
        msgspec.structs.force_setattr(metadata, "auto_archive_duration", metadata.auto_archive_duration * 60)


def _fix_resolved(
    resolved: base_interactions.ResolvedOptionData | None,
    guild_id: snowflakes.Snowflake | None,
    role: typing.Callable[..., guild_models.Role],
) -> None:
    # Members get their user from the resolved users, and members and roles the interaction's guild ID.
    if resolved is None:
        return

    for channel in resolved.channels.values():
        _fix_interaction_channel(channel)

    users = resolved.users
    for member_id, member in resolved.members.items():
        msgspec.structs.force_setattr(member, "user", users[member_id])
        _fix_interaction_member(member, guild_id)

    if roles := resolved.roles:
        by_id = {role_id: role(payload, guild_id=guild_id) for role_id, payload in roles.items()}
        msgspec.structs.force_setattr(resolved, "roles", by_id)

    structs.retype(resolved, base_interactions.ResolvedOptionData)


class _CommandOptionWire(command_interactions.CommandInteractionOption, kw_only=True):
    if not typing.TYPE_CHECKING:
        value: str | int | float | bool | None = None
        options: list[_CommandOptionWire] | None = None

    def __post_init__(self) -> None:
        if not self.options:
            msgspec.structs.force_setattr(self, "options", None)

        if modifier := _interaction_option_type_mapping.get(self.type):
            msgspec.structs.force_setattr(self, "value", modifier(self.value))

        structs.retype(self, command_interactions.CommandInteractionOption)


class _AutocompleteOptionWire(command_interactions.AutocompleteInteractionOption, kw_only=True):
    if not typing.TYPE_CHECKING:
        value: str | int | float | bool | None = None
        options: list[_AutocompleteOptionWire] | None = None
        is_focused: bool = msgspec.field(default=False, name="focused")

    def __post_init__(self) -> None:
        if not self.options:
            msgspec.structs.force_setattr(self, "options", None)

        # Only the focused option's value is parsed, the others are whatever the user typed.
        if self.is_focused and (modifier := _interaction_option_type_mapping.get(self.type)):
            msgspec.structs.force_setattr(self, "value", modifier(self.value))

        structs.retype(self, command_interactions.AutocompleteInteractionOption)


class _CommandDataWire(msgspec.Struct, kw_only=True, gc=False):
    id: snowflakes.Snowflake
    name: str
    type: commands.CommandType | None = None
    guild_id: snowflakes.Snowflake | None = None
    target_id: snowflakes.Snowflake | None = None
    options: list[_CommandOptionWire] = []
    resolved: _ResolvedWire | None = None


class _AutocompleteDataWire(msgspec.Struct, kw_only=True, gc=False):
    id: snowflakes.Snowflake
    name: str
    type: commands.CommandType | None = None
    guild_id: snowflakes.Snowflake | None = None
    options: list[_AutocompleteOptionWire]


class _ComponentDataWire(msgspec.Struct, kw_only=True, gc=False):
    custom_id: str
    component_type: component_models.ComponentType
    values: list[str] | None = None
    resolved: _ResolvedWire | None = None


class _ModalDataWire(msgspec.Struct, kw_only=True, gc=False):
    custom_id: str
    components: list[typing.Any]


def _fix_interaction_wire(
    interaction: base_interactions.PartialInteraction, interaction_type: base_interactions.InteractionType
) -> snowflakes.Snowflake | None:
    # `data` decodes into a field the interaction doesn't get from the payload, and then fills the others from it.
    wire: typing.Any = interaction
    if wire.type is None:
        msgspec.structs.force_setattr(interaction, "type", interaction_type)
    owners = {
        application_models.ApplicationIntegrationType(integration_type): owner_id
        for integration_type, owner_id in wire.authorizing_integration_owners.items()
    }
    msgspec.structs.force_setattr(interaction, "authorizing_integration_owners", owners)
    guild_id: snowflakes.Snowflake | None = wire.guild_id
    _fix_interaction_channel(wire.channel)
    if (member := wire.member) is not None:
        _fix_interaction_member(member, guild_id)

    return guild_id


def _finish_interaction(interaction: base_interactions.PartialInteraction, tp: type[structs.Model]) -> None:
    structs.retype(interaction, tp)
    base_interactions.PartialInteraction.__post_init__(interaction)


_TYPE_FIELD: typing.Final = msgspec.field(default=None, name="__hikari_type__")
_OWNERS_FIELD: typing.Final = msgspec.field(name="authorizing_integration_owners")


class _CommandInteractionWire(command_interactions.CommandInteraction, kw_only=True):
    if not typing.TYPE_CHECKING:
        authorizing_integration_owners: dict[int, snowflakes.Snowflake] = _OWNERS_FIELD
        member: _InteractionMemberWire | None = None
        command_id: _CommandDataWire = msgspec.field(name="data")
        command_name: str = ""
        options: list[_CommandOptionWire] = []

    @typing_extensions.override
    def __post_init__(self) -> None:
        guild_id = _fix_interaction_wire(self, base_interactions.InteractionType.APPLICATION_COMMAND)
        data = typing.cast("_CommandDataWire", self.command_id)
        msgspec.structs.force_setattr(self, "command_id", data.id)
        msgspec.structs.force_setattr(self, "command_name", data.name)
        msgspec.structs.force_setattr(self, "options", data.options)
        if data.type is not None:
            msgspec.structs.force_setattr(self, "command_type", data.type)
        msgspec.structs.force_setattr(self, "registered_guild_id", data.guild_id)
        msgspec.structs.force_setattr(self, "target_id", data.target_id)
        _fix_resolved(data.resolved, guild_id, _builders().role)
        msgspec.structs.force_setattr(self, "resolved", data.resolved)
        _finish_interaction(self, command_interactions.CommandInteraction)


class _AutocompleteInteractionWire(command_interactions.AutocompleteInteraction, kw_only=True):
    if not typing.TYPE_CHECKING:
        authorizing_integration_owners: dict[int, snowflakes.Snowflake] = _OWNERS_FIELD
        member: _InteractionMemberWire | None = None
        command_id: _AutocompleteDataWire = msgspec.field(name="data")
        command_name: str = ""
        options: list[_AutocompleteOptionWire] = []

    @typing_extensions.override
    def __post_init__(self) -> None:
        _fix_interaction_wire(self, base_interactions.InteractionType.AUTOCOMPLETE)
        data = typing.cast("_AutocompleteDataWire", self.command_id)
        msgspec.structs.force_setattr(self, "command_id", data.id)
        msgspec.structs.force_setattr(self, "command_name", data.name)
        msgspec.structs.force_setattr(self, "options", data.options)
        if data.type is not None:
            msgspec.structs.force_setattr(self, "command_type", data.type)
        msgspec.structs.force_setattr(self, "registered_guild_id", data.guild_id)
        _finish_interaction(self, command_interactions.AutocompleteInteraction)


class _ComponentInteractionWire(component_interactions.ComponentInteraction, kw_only=True):
    if not typing.TYPE_CHECKING:
        authorizing_integration_owners: dict[int, snowflakes.Snowflake] = _OWNERS_FIELD
        member: _InteractionMemberWire | None = None
        custom_id: _ComponentDataWire = msgspec.field(name="data")
        component_type: component_models.ComponentType = component_models.ComponentType.ACTION_ROW
        message: _MessageWire

    @typing_extensions.override
    def __post_init__(self) -> None:
        guild_id = _fix_interaction_wire(self, base_interactions.InteractionType.MESSAGE_COMPONENT)
        data = typing.cast("_ComponentDataWire", self.custom_id)
        msgspec.structs.force_setattr(self, "custom_id", data.custom_id)
        msgspec.structs.force_setattr(self, "component_type", data.component_type)
        if data.values:
            msgspec.structs.force_setattr(self, "values", data.values)
        _fix_resolved(data.resolved, guild_id, _builders().role)
        msgspec.structs.force_setattr(self, "resolved", data.resolved)
        _finish_interaction(self, component_interactions.ComponentInteraction)


class _ModalInteractionWire(modal_interactions.ModalInteraction, kw_only=True):
    if not typing.TYPE_CHECKING:
        authorizing_integration_owners: dict[int, snowflakes.Snowflake] = _OWNERS_FIELD
        member: _InteractionMemberWire | None = None
        custom_id: _ModalDataWire = msgspec.field(name="data")
        message: _MessageWire | None = None
        components: list[typing.Any] = []

    @typing_extensions.override
    def __post_init__(self) -> None:
        _fix_interaction_wire(self, base_interactions.InteractionType.MODAL_SUBMIT)
        data = typing.cast("_ModalDataWire", self.custom_id)
        msgspec.structs.force_setattr(self, "custom_id", data.custom_id)
        msgspec.structs.force_setattr(self, "components", _builders().modal_components(data.components))
        _finish_interaction(self, modal_interactions.ModalInteraction)


# Tagged on `type` so a raw payload is dispatched while decoding, which needs the attribute renamed off the key.


class _TaggedCommandInteractionWire(
    _CommandInteractionWire,
    kw_only=True,
    tag_field="type",
    tag=int(base_interactions.InteractionType.APPLICATION_COMMAND),
):
    if not typing.TYPE_CHECKING:
        type: base_interactions.InteractionType = _TYPE_FIELD


class _TaggedAutocompleteInteractionWire(
    _AutocompleteInteractionWire,
    kw_only=True,
    tag_field="type",
    tag=int(base_interactions.InteractionType.AUTOCOMPLETE),
):
    if not typing.TYPE_CHECKING:
        type: base_interactions.InteractionType = _TYPE_FIELD


class _TaggedComponentInteractionWire(
    _ComponentInteractionWire,
    kw_only=True,
    tag_field="type",
    tag=int(base_interactions.InteractionType.MESSAGE_COMPONENT),
):
    if not typing.TYPE_CHECKING:
        type: base_interactions.InteractionType = _TYPE_FIELD


class _TaggedModalInteractionWire(
    _ModalInteractionWire, kw_only=True, tag_field="type", tag=int(base_interactions.InteractionType.MODAL_SUBMIT)
):
    if not typing.TYPE_CHECKING:
        type: base_interactions.InteractionType = _TYPE_FIELD


_INTERACTION_WIRES: typing.Final = (
    _TaggedCommandInteractionWire
    | _TaggedComponentInteractionWire
    | _TaggedAutocompleteInteractionWire
    | _TaggedModalInteractionWire
)


class _InteractionType(msgspec.Struct, gc=False):
    type: int


_INTERACTION_TYPE_DECODER: typing.Final = msgspec.json.Decoder(_InteractionType)


def _deserialize_guild_channels(
    factory: EntityFactoryImpl, payload: data_binding.JSONArray | msgspec.Raw, guild_id: snowflakes.Snowflake
) -> list[channel_models.PermissibleGuildChannel]:
    try:
        decoded = structs.convert(payload, _GUILD_CHANNEL_LIST)
    except msgspec.ValidationError:
        pass
    else:
        # Discord leaves the guild ID out in GUILD_CREATE.
        structs.fill_guild_id(decoded, guild_id)
        return decoded

    # An unknown channel type: deserialize them one at a time, skipping those (already logged).
    channels: list[channel_models.PermissibleGuildChannel] = []
    for channel_payload in _load_array(payload):
        try:
            channel = factory.deserialize_channel(channel_payload, guild_id=guild_id)
        except errors.UnrecognisedEntityError:
            continue

        assert isinstance(channel, channel_models.PermissibleGuildChannel)
        channels.append(channel)

    return channels


def _deserialize_guild_threads(
    factory: EntityFactoryImpl,
    payload: data_binding.JSONArray | msgspec.Raw,
    guild_id: snowflakes.Snowflake,
    user_id: snowflakes.Snowflake,
) -> list[channel_models.GuildThreadChannel]:
    try:
        decoded = structs.convert(payload, _GUILD_THREAD_LIST)
    except msgspec.ValidationError:
        pass
    else:
        structs.fill_guild_id(decoded, guild_id)
        # The thread members in GUILD_CREATE are the bot's, without its user ID.
        for thread in decoded:
            if thread.member is not None:
                msgspec.structs.force_setattr(thread.member, "user_id", user_id)

        return decoded

    # An unknown thread type: deserialize them one at a time, skipping those (already logged).
    threads: list[channel_models.GuildThreadChannel] = []
    for thread_payload in _load_array(payload):
        try:
            threads.append(factory.deserialize_guild_thread(thread_payload, guild_id=guild_id, user_id=user_id))
        except errors.UnrecognisedEntityError:
            continue

    return threads


class _GatewayGuildWire(guild_models.GatewayGuild, kw_only=True):
    if not typing.TYPE_CHECKING:
        incidents: guild_models.GuildIncidents | None = msgspec.field(default=None, name="incidents_data")

    def __post_init__(self) -> None:
        if typing.cast("guild_models.GuildIncidents | None", self.incidents) is None:
            msgspec.structs.force_setattr(self, "incidents", guild_models.GuildIncidents())

        structs.retype(self, guild_models.GatewayGuild)


class _RESTGuildWire(guild_models.RESTGuild, kw_only=True):
    # The roles and emojis don't carry the guild ID, so it's filled in from the guild's.
    if not typing.TYPE_CHECKING:
        incidents: guild_models.GuildIncidents | None = msgspec.field(default=None, name="incidents_data")
        emojis: list[emoji_models.KnownCustomEmoji]
        stickers: list[sticker_models.GuildSticker]
        roles: list[_RoleWire]

    def __post_init__(self) -> None:
        wire: typing.Any = self
        if wire.incidents is None:
            msgspec.structs.force_setattr(self, "incidents", guild_models.GuildIncidents())

        for emoji in wire.emojis:
            if emoji.guild_id is None:
                msgspec.structs.force_setattr(emoji, "guild_id", self.id)

        for role in wire.roles:
            msgspec.structs.force_setattr(role, "guild_id", self.id)

        msgspec.structs.force_setattr(self, "emojis", {emoji.id: emoji for emoji in wire.emojis})
        msgspec.structs.force_setattr(self, "stickers", {sticker.id: sticker for sticker in wire.stickers})
        msgspec.structs.force_setattr(self, "roles", {role.id: role for role in wire.roles})
        structs.retype(self, guild_models.RESTGuild)


class _GatewayGuildDefinition(entity_factory.GatewayGuildDefinition):
    # The event manager leaves the collections in the payload as `msgspec.Raw`, the rest is decoded.
    __slots__: typing.Sequence[str] = (
        "_channels",
        "_emojis",
        "_entity_factory",
        "_guild",
        "_members",
        "_payload",
        "_presences",
        "_roles",
        "_stickers",
        "_threads",
        "_user_id",
        "_voice_states",
        "id",
    )

    id: snowflakes.Snowflake

    def __init__(
        self,
        guild_id: snowflakes.Snowflake,
        payload: data_binding.JSONObject,
        factory: EntityFactoryImpl,
        user_id: snowflakes.Snowflake,
    ) -> None:
        self.id = guild_id
        self._payload = payload
        self._entity_factory = factory
        self._user_id = user_id
        # These get deserialized as needed
        self._channels: UndefinedSnowflakeMapping[channel_models.PermissibleGuildChannel] = undefined.UNDEFINED
        self._guild: undefined.UndefinedOr[guild_models.GatewayGuild] = undefined.UNDEFINED
        self._emojis: UndefinedSnowflakeMapping[emoji_models.KnownCustomEmoji] = undefined.UNDEFINED
        self._stickers: UndefinedSnowflakeMapping[sticker_models.GuildSticker] = undefined.UNDEFINED
        self._members: UndefinedSnowflakeMapping[guild_models.Member] = undefined.UNDEFINED
        self._presences: UndefinedSnowflakeMapping[presence_models.MemberPresence] = undefined.UNDEFINED
        self._roles: UndefinedSnowflakeMapping[guild_models.Role] = undefined.UNDEFINED
        self._threads: UndefinedSnowflakeMapping[channel_models.GuildThreadChannel] = undefined.UNDEFINED
        self._voice_states: UndefinedSnowflakeMapping[voice_models.VoiceState] = undefined.UNDEFINED

    @typing_extensions.override
    def channels(self) -> typing.Mapping[snowflakes.Snowflake, channel_models.PermissibleGuildChannel]:
        if self._channels is undefined.UNDEFINED:
            if "channels" not in self._payload:
                msg = "'channels' not in payload"
                raise LookupError(msg)

            channels = _deserialize_guild_channels(self._entity_factory, self._payload["channels"], self.id)
            self._channels = {channel.id: channel for channel in channels}

        return self._channels

    @typing_extensions.override
    def emojis(self) -> typing.Mapping[snowflakes.Snowflake, emoji_models.KnownCustomEmoji]:
        if self._emojis is undefined.UNDEFINED:
            emojis = structs.convert(self._payload["emojis"], list[emoji_models.KnownCustomEmoji])
            structs.fill_guild_id(emojis, self.id)
            self._emojis = {emoji.id: emoji for emoji in emojis}

        return self._emojis

    @typing_extensions.override
    def stickers(self) -> typing.Mapping[snowflakes.Snowflake, sticker_models.GuildSticker]:
        if self._stickers is undefined.UNDEFINED:
            stickers = structs.convert(self._payload["stickers"], list[sticker_models.GuildSticker])
            self._stickers = {sticker.id: sticker for sticker in stickers}

        return self._stickers

    @typing_extensions.override
    def guild(self) -> guild_models.GatewayGuild:
        if self._guild is undefined.UNDEFINED:
            self._guild = structs.convert(self._payload, _GatewayGuildWire)

        return self._guild

    @typing_extensions.override
    def members(self) -> typing.Mapping[snowflakes.Snowflake, guild_models.Member]:
        if self._members is undefined.UNDEFINED:
            if "members" not in self._payload:
                msg = "'members' not in payload"
                raise LookupError(msg)

            members = structs.convert(self._payload["members"], list[guild_models.Member])
            for member in members:
                structs.fix_member(member, self.id)
            self._members = {member.user.id: member for member in members}

        return self._members

    @typing_extensions.override
    def presences(self) -> typing.Mapping[snowflakes.Snowflake, presence_models.MemberPresence]:
        if self._presences is undefined.UNDEFINED:
            if "presences" not in self._payload:
                msg = "'presences' not in payload"
                raise LookupError(msg)

            presences = structs.convert(self._payload["presences"], list[_MemberPresencePayload])
            self._presences = {
                presence.user.id: presence.build(self._entity_factory, self.id) for presence in presences
            }

        return self._presences

    @typing_extensions.override
    def roles(self) -> typing.Mapping[snowflakes.Snowflake, guild_models.Role]:
        if self._roles is undefined.UNDEFINED:
            roles = structs.convert(self._payload["roles"], list[_RoleWire])
            structs.fill_guild_id(roles, self.id)
            self._roles = {role.id: role for role in roles}

        return self._roles

    @typing_extensions.override
    def threads(self) -> typing.Mapping[snowflakes.Snowflake, channel_models.GuildThreadChannel]:
        if self._threads is undefined.UNDEFINED:
            if "threads" not in self._payload:
                msg = "'threads' not in payload"
                raise LookupError(msg)

            threads = _deserialize_guild_threads(self._entity_factory, self._payload["threads"], self.id, self._user_id)
            self._threads = {thread.id: thread for thread in threads}

        return self._threads

    @typing_extensions.override
    def voice_states(self) -> typing.Mapping[snowflakes.Snowflake, voice_models.VoiceState]:
        if self._voice_states is undefined.UNDEFINED:
            if "voice_states" not in self._payload:
                msg = "'voice_states' not in payload"
                raise LookupError(msg)

            members = self.members()
            voice_states = structs.convert(self._payload["voice_states"], list[_GuildCreateVoiceStateWire])
            self._voice_states = {}
            for voice_state in voice_states:
                # Freshly decoded, so nothing else holds it yet.
                msgspec.structs.force_setattr(voice_state, "guild_id", self.id)
                msgspec.structs.force_setattr(voice_state, "member", members[voice_state.user_id])
                self._voice_states[voice_state.user_id] = voice_state

        return self._voice_states


class EntityFactoryImpl(entity_factory.EntityFactory):
    """Standard implementation for a serializer/deserializer.

    This will convert objects to/from JSON compatible representations.
    """

    __slots__: typing.Sequence[str] = (
        "_action_row_component_type_mapping",
        "_app",
        "_audit_log_entry_converters",
        "_audit_log_event_mapping",
        "_auto_mod_action_mapping",
        "_auto_mod_trigger_mapping",
        "_command_mapping",
        "_container_component_mapping",
        "_dm_channel_type_mapping",
        "_guild_channel_type_mapping",
        "_interaction_metadata_mapping",
        "_interaction_type_mapping",
        "_modal_component_type_mapping",
        "_scheduled_event_type_mapping",
        "_section_accessory_mapping",
        "_section_component_mapping",
        "_thread_channel_type_mapping",
        "_top_level_components_mapping",
        "_webhook_type_mapping",
        "_wire_builders",
    )

    def __init__(self, app: traits.RESTAware) -> None:
        self._app = app
        self._audit_log_entry_converters: dict[str, typing.Callable[[typing.Any], typing.Any]] = {
            audit_log_models.AuditLogChangeKey.OWNER_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.AFK_CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.AFK_TIMEOUT: _deserialize_seconds_timedelta,
            audit_log_models.AuditLogChangeKey.RULES_CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.PUBLIC_UPDATES_CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.MFA_LEVEL: guild_models.GuildMFALevel,
            audit_log_models.AuditLogChangeKey.VERIFICATION_LEVEL: guild_models.GuildVerificationLevel,
            audit_log_models.AuditLogChangeKey.EXPLICIT_CONTENT_FILTER: guild_models.GuildExplicitContentFilterLevel,
            audit_log_models.AuditLogChangeKey.DEFAULT_MESSAGE_NOTIFICATIONS: guild_models.GuildMessageNotificationsLevel,  # noqa: E501
            audit_log_models.AuditLogChangeKey.PRUNE_DELETE_DAYS: _deserialize_day_timedelta,
            audit_log_models.AuditLogChangeKey.WIDGET_CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.POSITION: int,
            audit_log_models.AuditLogChangeKey.BITRATE: int,
            audit_log_models.AuditLogChangeKey.DEFAULT_AUTO_ARCHIVE_DURATION: lambda v: datetime.timedelta(minutes=v),
            audit_log_models.AuditLogChangeKey.AUTO_ARCHIVE_DURATION: lambda v: datetime.timedelta(minutes=v),
            audit_log_models.AuditLogChangeKey.APPLICATION_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.PERMISSIONS: _with_int_cast(permission_models.Permissions),
            audit_log_models.AuditLogChangeKey.COLOR: color_models.Color,
            audit_log_models.AuditLogChangeKey.COLORS: _deserialize_color_gradient,
            audit_log_models.AuditLogChangeKey.COMMAND_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.ALLOW: _with_int_cast(permission_models.Permissions),
            audit_log_models.AuditLogChangeKey.DENY: _with_int_cast(permission_models.Permissions),
            audit_log_models.AuditLogChangeKey.CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.INVITER_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.MAX_USES: _deserialize_max_uses,
            audit_log_models.AuditLogChangeKey.USES: int,
            audit_log_models.AuditLogChangeKey.MAX_AGE: _deserialize_max_age,
            audit_log_models.AuditLogChangeKey.ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.TYPE: str,
            audit_log_models.AuditLogChangeKey.ENABLE_EMOTICONS: bool,
            audit_log_models.AuditLogChangeKey.EXPIRE_BEHAVIOR: guild_models.IntegrationExpireBehaviour,
            audit_log_models.AuditLogChangeKey.EXPIRE_GRACE_PERIOD: _deserialize_day_timedelta,
            audit_log_models.AuditLogChangeKey.RATE_LIMIT_PER_USER: _deserialize_seconds_timedelta,
            audit_log_models.AuditLogChangeKey.SYSTEM_CHANNEL_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.FORMAT_TYPE: sticker_models.StickerFormatType,
            audit_log_models.AuditLogChangeKey.GUILD_ID: snowflakes.Snowflake,
            audit_log_models.AuditLogChangeKey.ADD_ROLE_TO_MEMBER: self._deserialize_audit_log_change_roles,
            audit_log_models.AuditLogChangeKey.REMOVE_ROLE_FROM_MEMBER: self._deserialize_audit_log_change_roles,
            audit_log_models.AuditLogChangeKey.PERMISSION_OVERWRITES: self._deserialize_audit_log_overwrites,
            audit_log_models.AuditLogChangeKey.COMMUNICATION_DISABLED_UNTIL: time.iso8601_datetime_string_to_datetime,
        }
        self._audit_log_event_mapping: dict[
            int | audit_log_models.AuditLogEventType,
            typing.Callable[[data_binding.JSONObject], audit_log_models.BaseAuditLogEntryInfo],
        ] = {
            audit_log_models.AuditLogEventType.CHANNEL_OVERWRITE_CREATE: self._deserialize_channel_overwrite_entry_info,
            audit_log_models.AuditLogEventType.CHANNEL_OVERWRITE_UPDATE: self._deserialize_channel_overwrite_entry_info,
            audit_log_models.AuditLogEventType.CHANNEL_OVERWRITE_DELETE: self._deserialize_channel_overwrite_entry_info,
            audit_log_models.AuditLogEventType.CHANNEL_POSITION_UPDATE: self._deserialize_channel_position_update_entry_info,  # noqa: E501
            audit_log_models.AuditLogEventType.MESSAGE_PIN: self._deserialize_message_pin_entry_info,
            audit_log_models.AuditLogEventType.MESSAGE_UNPIN: self._deserialize_message_pin_entry_info,
            audit_log_models.AuditLogEventType.MEMBER_PRUNE: self._deserialize_member_prune_entry_info,
            audit_log_models.AuditLogEventType.MESSAGE_BULK_DELETE: self._deserialize_message_bulk_delete_entry_info,
            audit_log_models.AuditLogEventType.MESSAGE_DELETE: self._deserialize_message_delete_entry_info,
            audit_log_models.AuditLogEventType.MEMBER_DISCONNECT: self._deserialize_member_disconnect_entry_info,
            audit_log_models.AuditLogEventType.MEMBER_MOVE: self._deserialize_member_move_entry_info,
            audit_log_models.AuditLogEventType.ROLE_POSITION_UPDATE: self._deserialize_role_position_update_entry_info,
            audit_log_models.AuditLogEventType.VOICE_CHANNEL_STATUS_CREATE: self._deserialize_voice_channel_status_create_entry_info,  # noqa: E501
            audit_log_models.AuditLogEventType.VOICE_CHANNEL_STATUS_DELETE: self._deserialize_voice_channel_status_delete_entry_info,  # noqa: E501
        }
        self._auto_mod_action_mapping = {
            auto_mod_models.AutoModActionType.BLOCK_MESSAGE: self._deserialize_auto_mod_block_message,
            auto_mod_models.AutoModActionType.SEND_ALERT_MESSAGE: self._deserialize_auto_mod_block_send_alert_message,
            auto_mod_models.AutoModActionType.TIMEOUT: self._deserialize_auto_mod_timeout,
        }
        self._auto_mod_trigger_mapping = {
            auto_mod_models.AutoModTriggerType.KEYWORD: self._deserialize_auto_mod_keyword_trigger,
            auto_mod_models.AutoModTriggerType.SPAM: self._deserialize_auto_mod_spam_trigger,
            auto_mod_models.AutoModTriggerType.KEYWORD_PRESET: self._deserialize_auto_mod_keyword_preset_trigger,
            auto_mod_models.AutoModTriggerType.MENTION_SPAM: self._deserialize_auto_mod_mention_spam_trigger,
            auto_mod_models.AutoModTriggerType.MEMBER_PROFILE: self._deserialize_auto_mod_member_profile_trigger,
        }
        self._command_mapping = {
            commands.CommandType.SLASH: self.deserialize_slash_command,
            commands.CommandType.USER: self.deserialize_context_menu_command,
            commands.CommandType.MESSAGE: self.deserialize_context_menu_command,
        }
        self._action_row_component_type_mapping: dict[
            int, typing.Callable[[data_binding.JSONObject], component_models.MessageComponentTypesT]
        ] = {
            component_models.ComponentType.BUTTON: self._deserialize_button,
            component_models.ComponentType.TEXT_SELECT_MENU: self._deserialize_text_select_menu,
            component_models.ComponentType.USER_SELECT_MENU: self._deserialize_select_menu,
            component_models.ComponentType.ROLE_SELECT_MENU: self._deserialize_select_menu,
            component_models.ComponentType.MENTIONABLE_SELECT_MENU: self._deserialize_select_menu,
            component_models.ComponentType.CHANNEL_SELECT_MENU: self._deserialize_channel_select_menu,
        }
        self._top_level_components_mapping: dict[
            component_models.ComponentType,
            typing.Callable[[data_binding.JSONObject], component_models.TopLevelComponentTypesT],
        ] = {
            component_models.ComponentType.ACTION_ROW: self._deserialize_action_row_component,
            component_models.ComponentType.SECTION: self._deserialize_section_component,
            component_models.ComponentType.TEXT_DISPLAY: self._deserialize_text_display_component,
            component_models.ComponentType.MEDIA_GALLERY: self._deserialize_media_gallery_component,
            component_models.ComponentType.SEPARATOR: self._deserialize_separator_component,
            component_models.ComponentType.FILE: self._deserialize_file_component,
            component_models.ComponentType.CONTAINER: self._deserialize_container_component,
        }
        self._container_component_mapping: dict[
            component_models.ComponentType, typing.Callable[[data_binding.JSONObject], component_models.ContainerTypesT]
        ] = {
            component_models.ComponentType.SECTION: self._deserialize_section_component,
            component_models.ComponentType.TEXT_DISPLAY: self._deserialize_text_display_component,
            component_models.ComponentType.MEDIA_GALLERY: self._deserialize_media_gallery_component,
            component_models.ComponentType.SEPARATOR: self._deserialize_separator_component,
            component_models.ComponentType.FILE: self._deserialize_file_component,
        }
        self._section_component_mapping: dict[
            component_models.ComponentType,
            typing.Callable[[data_binding.JSONObject], component_models.SectionComponentTypesT],
        ] = {component_models.ComponentType.TEXT_DISPLAY: self._deserialize_text_display_component}
        self._section_accessory_mapping: dict[
            component_models.ComponentType,
            typing.Callable[[data_binding.JSONObject], component_models.SectionAccessoryTypesT],
        ] = {
            component_models.ComponentType.THUMBNAIL: self._deserialize_thumbnail_component,
            component_models.ComponentType.BUTTON: self._deserialize_button,
        }
        self._modal_component_type_mapping: dict[
            int, typing.Callable[[data_binding.JSONObject], component_models.ModalComponentTypesT]
        ] = {component_models.ComponentType.TEXT_INPUT: self._deserialize_text_input}
        self._dm_channel_type_mapping = {
            channel_models.ChannelType.DM: self.deserialize_dm,
            channel_models.ChannelType.GROUP_DM: self.deserialize_group_dm,
        }
        self._guild_channel_type_mapping = {
            channel_models.ChannelType.GUILD_CATEGORY: self.deserialize_guild_category,
            channel_models.ChannelType.GUILD_TEXT: self.deserialize_guild_text_channel,
            channel_models.ChannelType.GUILD_NEWS: self.deserialize_guild_news_channel,
            channel_models.ChannelType.GUILD_VOICE: self.deserialize_guild_voice_channel,
            channel_models.ChannelType.GUILD_STAGE: self.deserialize_guild_stage_channel,
            channel_models.ChannelType.GUILD_FORUM: self.deserialize_guild_forum_channel,
            channel_models.ChannelType.GUILD_MEDIA: self.deserialize_guild_media_channel,
        }
        self._thread_channel_type_mapping = {
            channel_models.ChannelType.GUILD_NEWS_THREAD: self.deserialize_guild_news_thread,
            channel_models.ChannelType.GUILD_PUBLIC_THREAD: self.deserialize_guild_public_thread,
            channel_models.ChannelType.GUILD_PRIVATE_THREAD: self.deserialize_guild_private_thread,
        }
        self._interaction_type_mapping: dict[
            int, typing.Callable[[data_binding.JSONObject], base_interactions.PartialInteraction]
        ] = {
            base_interactions.InteractionType.APPLICATION_COMMAND: self.deserialize_command_interaction,
            base_interactions.InteractionType.MESSAGE_COMPONENT: self.deserialize_component_interaction,
            base_interactions.InteractionType.AUTOCOMPLETE: self.deserialize_autocomplete_interaction,
            base_interactions.InteractionType.MODAL_SUBMIT: self.deserialize_modal_interaction,
        }
        self._interaction_metadata_mapping: dict[int, type[base_interactions.PartialInteractionMetadata]] = {
            base_interactions.InteractionType.APPLICATION_COMMAND: command_interactions.CommandInteractionMetadata,
            base_interactions.InteractionType.MESSAGE_COMPONENT: component_interactions.ComponentInteractionMetadata,
            base_interactions.InteractionType.MODAL_SUBMIT: modal_interactions.ModalInteractionMetadata,
        }
        self._scheduled_event_type_mapping = {
            scheduled_events_models.ScheduledEventType.STAGE_INSTANCE: self.deserialize_scheduled_stage_event,
            scheduled_events_models.ScheduledEventType.VOICE: self.deserialize_scheduled_voice_event,
            scheduled_events_models.ScheduledEventType.EXTERNAL: self.deserialize_scheduled_external_event,
        }
        self._webhook_type_mapping = {
            webhook_models.WebhookType.INCOMING: self.deserialize_incoming_webhook,
            webhook_models.WebhookType.CHANNEL_FOLLOWER: self.deserialize_channel_follower_webhook,
            webhook_models.WebhookType.APPLICATION: self.deserialize_application_webhook,
        }
        self._wire_builders = _WireBuilders(
            components=self._deserialize_top_level_components,
            interaction_metadata=self._deserialize_interaction_metadata,
            poll=self.deserialize_poll,
            guild_thread=self.deserialize_guild_thread,
            modal_components=self._deserialize_modal_components,
            role=self.deserialize_role,
        )

    @property
    def app(self) -> traits.RESTAware:
        """Object of the application this entity factory is bound to."""
        return self._app

    ######################
    # APPLICATION MODELS #
    ######################

    @typing_extensions.override
    def deserialize_own_connection(self, payload: data_binding.JSONObject) -> application_models.OwnConnection:
        if (integration_payloads := payload.get("integrations")) is not None:
            integrations = [self.deserialize_partial_integration(integration) for integration in integration_payloads]
        else:
            integrations = []

        return application_models.OwnConnection(
            id=payload["id"],
            name=payload["name"],
            type=payload["type"],
            is_revoked=payload.get("revoked", False),
            integrations=integrations,
            is_verified=payload["verified"],
            is_friend_sync_enabled=payload["friend_sync"],
            is_activity_visible=payload["show_activity"],
            visibility=application_models.ConnectionVisibility(payload["visibility"]),
        )

    @typing_extensions.override
    def deserialize_own_guild(self, payload: data_binding.JSONObject) -> application_models.OwnGuild:
        return structs.convert(payload, application_models.OwnGuild)

    @typing_extensions.override
    def deserialize_own_application_role_connection(
        self, payload: data_binding.JSONObject
    ) -> application_models.OwnApplicationRoleConnection:
        payload = {**payload, "metadata": payload.get("metadata") or {}}
        return structs.convert(payload, application_models.OwnApplicationRoleConnection)

    @typing_extensions.override
    def deserialize_application(self, payload: data_binding.JSONObject) -> application_models.Application:
        payload = {
            **_application_payload(payload),
            "integration_types_config": {
                int(raw_type): config for raw_type, config in payload.get("integration_types_config", {}).items()
            },
            "tags": payload.get("tags") or [],
            "event_webhooks_types": payload.get("event_webhooks_types") or [],
        }
        if team_payload := payload.get("team"):
            payload["team"] = {**team_payload, "members": {m["user"]["id"]: m for m in team_payload["members"]}}

        return structs.convert(payload, application_models.Application)

    @typing_extensions.override
    def deserialize_activity_instance(self, payload: data_binding.JSONObject) -> application_models.ActivityInstance:
        return structs.convert(payload, application_models.ActivityInstance)

    @typing_extensions.override
    def deserialize_authorization_information(
        self, payload: data_binding.JSONObject
    ) -> application_models.AuthorizationInformation:
        payload = {**payload, "application": _application_payload(payload["application"])}
        return structs.convert(payload, application_models.AuthorizationInformation)

    @typing_extensions.override
    def deserialize_application_connection_metadata_record(
        self, payload: data_binding.JSONObject
    ) -> application_models.ApplicationRoleConnectionMetadataRecord:
        payload = {
            **payload,
            "name_localizations": payload.get("name_localizations") or {},
            "description_localizations": payload.get("description_localizations") or {},
        }
        return structs.convert(payload, application_models.ApplicationRoleConnectionMetadataRecord)

    @typing_extensions.override
    def serialize_application_connection_metadata_record(
        self, record: application_models.ApplicationRoleConnectionMetadataRecord
    ) -> data_binding.JSONObject:
        return {
            "type": int(record.type),
            "key": record.key,
            "name": record.name,
            "description": record.description,
            "name_localizations": record.name_localizations,
            "description_localizations": record.description_localizations,
        }

    @staticmethod
    def _reshape_token(payload: typing.Mapping[str, typing.Any]) -> data_binding.JSONObject:
        # Discord sends the scopes space separated; the implicit grant flow sends every value as a string.
        return {
            **payload,
            "expires_in": datetime.timedelta(seconds=int(payload["expires_in"])),
            "scopes": payload["scope"].split(" "),
        }

    @typing_extensions.override
    def deserialize_partial_token(self, payload: data_binding.JSONObject) -> application_models.PartialOAuth2Token:
        return structs.convert(self._reshape_token(payload), application_models.PartialOAuth2Token)

    @typing_extensions.override
    def deserialize_authorization_token(
        self, payload: data_binding.JSONObject
    ) -> application_models.OAuth2AuthorizationToken:
        return application_models.OAuth2AuthorizationToken(
            access_token=payload["access_token"],
            token_type=application_models.TokenType(payload["token_type"]),
            expires_in=datetime.timedelta(seconds=int(payload["expires_in"])),
            scopes=[application_models.OAuth2Scope(scope) for scope in payload["scope"].split(" ")],
            refresh_token=payload["refresh_token"],
            webhook=self.deserialize_incoming_webhook(payload["webhook"]) if "webhook" in payload else None,
            guild=self.deserialize_rest_guild(payload["guild"]) if "guild" in payload else None,
        )

    @typing_extensions.override
    def deserialize_implicit_token(self, query: data_binding.Query) -> application_models.OAuth2ImplicitToken:
        return structs.convert(self._reshape_token(query), application_models.OAuth2ImplicitToken)

    #####################
    # AUDIT LOGS MODELS #
    #####################

    def _deserialize_audit_log_change_roles(
        self, payload: data_binding.JSONArray
    ) -> typing.Mapping[snowflakes.Snowflake, guild_models.PartialRole]:
        roles: dict[snowflakes.Snowflake, guild_models.PartialRole] = {}
        for role_payload in payload:
            role = guild_models.PartialRole(id=snowflakes.Snowflake(role_payload["id"]), name=role_payload["name"])
            roles[role.id] = role

        return roles

    def _deserialize_audit_log_overwrites(
        self, payload: data_binding.JSONArray
    ) -> typing.Mapping[snowflakes.Snowflake, channel_models.PermissionOverwrite]:
        return {
            snowflakes.Snowflake(overwrite["id"]): self.deserialize_permission_overwrite(overwrite)
            for overwrite in payload
        }

    def _deserialize_channel_overwrite_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.ChannelOverwriteEntryInfo:
        # Discord sends the overwrite type as a string here.
        payload = {**payload, "type": int(payload["type"])}
        return structs.convert(payload, audit_log_models.ChannelOverwriteEntryInfo)

    def _deserialize_channel_position_update_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.ChannelPositionUpdateEntryInfo:
        return structs.convert(payload, audit_log_models.ChannelPositionUpdateEntryInfo)

    def _deserialize_message_pin_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MessagePinEntryInfo:
        return structs.convert(payload, audit_log_models.MessagePinEntryInfo)

    def _deserialize_member_prune_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MemberPruneEntryInfo:
        payload = {**payload, "delete_member_days": datetime.timedelta(days=int(payload["delete_member_days"]))}
        return structs.convert(payload, audit_log_models.MemberPruneEntryInfo)

    def _deserialize_message_bulk_delete_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MessageBulkDeleteEntryInfo:
        return structs.convert(payload, audit_log_models.MessageBulkDeleteEntryInfo)

    def _deserialize_message_delete_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MessageDeleteEntryInfo:
        return structs.convert(payload, audit_log_models.MessageDeleteEntryInfo)

    def _deserialize_member_disconnect_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MemberDisconnectEntryInfo:
        return structs.convert(payload, audit_log_models.MemberDisconnectEntryInfo)

    def _deserialize_member_move_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.MemberMoveEntryInfo:
        return structs.convert(payload, audit_log_models.MemberMoveEntryInfo)

    def _deserialize_role_position_update_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.RolePositionUpdateEntryInfo:
        return structs.convert(payload, audit_log_models.RolePositionUpdateEntryInfo)

    def _deserialize_voice_channel_status_create_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.VoiceChannelStatusCreateEntryInfo:
        return structs.convert(payload, audit_log_models.VoiceChannelStatusCreateEntryInfo)

    def _deserialize_voice_channel_status_delete_entry_info(
        self, payload: data_binding.JSONObject
    ) -> audit_log_models.VoiceChannelStatusDeleteEntryInfo:
        return structs.convert(payload, audit_log_models.VoiceChannelStatusDeleteEntryInfo)

    @typing_extensions.override
    def deserialize_audit_log_entry(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> audit_log_models.AuditLogEntry:
        if guild_id is undefined.UNDEFINED:
            guild_id = snowflakes.Snowflake(payload["guild_id"])

        entry_id = snowflakes.Snowflake(payload["id"])

        changes: list[audit_log_models.AuditLogChange] = []
        if (change_payloads := payload.get("changes")) is not None:
            for change_payload in change_payloads:
                key = audit_log_models.AuditLogChangeKey(change_payload["key"])

                new_value = change_payload.get("new_value")
                old_value = change_payload.get("old_value")
                if value_converter := self._audit_log_entry_converters.get(key):
                    new_value = value_converter(new_value) if new_value is not None else None
                    old_value = value_converter(old_value) if old_value is not None else None

                elif key not in audit_log_models.AuditLogChangeKey:
                    _LOGGER.debug("Unknown audit log change key found %r", key)

                changes.append(audit_log_models.AuditLogChange(key=key, new_value=new_value, old_value=old_value))

        target_id: snowflakes.Snowflake | None = None
        if (raw_target_id := payload["target_id"]) is not None:
            target_id = snowflakes.Snowflake(raw_target_id)

        user_id: snowflakes.Snowflake | None = None
        if (raw_user_id := payload["user_id"]) is not None:
            user_id = snowflakes.Snowflake(raw_user_id)

        action_type = audit_log_models.AuditLogEventType(payload["action_type"])

        options: audit_log_models.BaseAuditLogEntryInfo | None = None
        if (raw_option := payload.get("options")) is not None:
            if option_converter := self._audit_log_event_mapping.get(action_type):
                options = option_converter(raw_option)

            else:
                msg = f"Unknown audit log action type found {action_type!r}"
                raise errors.UnrecognisedEntityError(msg)

        return audit_log_models.AuditLogEntry(
            id=entry_id,
            target_id=target_id,
            changes=changes,
            user_id=user_id,
            action_type=action_type,
            options=options,
            reason=payload.get("reason"),
            guild_id=guild_id,
        )

    @typing_extensions.override
    def deserialize_audit_log(
        self, payload: data_binding.JSONObject, *, guild_id: snowflakes.Snowflake
    ) -> audit_log_models.AuditLog:
        entries = {}
        for entry_payload in payload["audit_log_entries"]:
            try:
                entry = self.deserialize_audit_log_entry(entry_payload, guild_id=guild_id)

            except errors.UnrecognisedEntityError as exc:
                _LOGGER.debug(exc.reason)

            else:
                entries[entry.id] = entry

        auto_mod_rules: dict[snowflakes.Snowflake, auto_mod_models.AutoModRule] = {}
        for rule_payload in payload["auto_moderation_rules"]:
            try:
                rule = self.deserialize_auto_mod_rule(rule_payload)

            except errors.UnrecognisedEntityError:
                continue

            auto_mod_rules[rule.id] = rule

        integrations = {
            snowflakes.Snowflake(integration["id"]): self.deserialize_partial_integration(integration)
            for integration in payload["integrations"]
        }
        users = {snowflakes.Snowflake(user["id"]): self.deserialize_user(user) for user in payload["users"]}

        threads: dict[snowflakes.Snowflake, channel_models.GuildThreadChannel] = {}
        for thread_payload in payload["threads"]:
            try:
                thread = self.deserialize_guild_thread(thread_payload)

            except errors.UnrecognisedEntityError:
                continue

            threads[thread.id] = thread

        webhooks: dict[snowflakes.Snowflake, webhook_models.PartialWebhook] = {}
        for webhook_payload in payload["webhooks"]:
            try:
                webhook = self.deserialize_webhook(webhook_payload)

            except errors.UnrecognisedEntityError:
                continue

            webhooks[webhook.id] = webhook

        return audit_log_models.AuditLog(
            auto_mod_rules=auto_mod_rules,
            entries=entries,
            integrations=integrations,
            threads=threads,
            users=users,
            webhooks=webhooks,
        )

    ##################
    # CHANNEL MODELS #
    ##################

    @typing_extensions.override
    def deserialize_channel_follow(self, payload: data_binding.JSONObject) -> channel_models.ChannelFollow:
        return structs.convert(payload, channel_models.ChannelFollow)

    @typing_extensions.override
    def deserialize_permission_overwrite(self, payload: data_binding.JSONObject) -> channel_models.PermissionOverwrite:
        return structs.convert(payload, channel_models.PermissionOverwrite)

    @typing_extensions.override
    def serialize_permission_overwrite(self, overwrite: channel_models.PermissionOverwrite) -> data_binding.JSONObject:
        # https://github.com/discord/discord-api-docs/pull/1843/commits/470677363ba88fbc1fe79228821146c6d6b488b9
        # allow and deny can be strings instead now.
        return {
            "id": str(overwrite.id),
            "type": overwrite.type,
            "allow": str(int(overwrite.allow)),
            "deny": str(int(overwrite.deny)),
        }

    @typing_extensions.override
    def deserialize_partial_channel(self, payload: data_binding.JSONObject) -> channel_models.PartialChannel:
        return structs.convert(payload, channel_models.PartialChannel)

    @typing_extensions.override
    def deserialize_dm(self, payload: data_binding.JSONObject) -> channel_models.DMChannel:
        return structs.convert({**payload, "recipient": payload["recipients"][0]}, channel_models.DMChannel)

    @typing_extensions.override
    def deserialize_group_dm(self, payload: data_binding.JSONObject) -> channel_models.GroupDMChannel:
        nicknames = {entry["id"]: entry["nick"] for entry in payload.get("nicks") or ()}
        recipients = {user["id"]: user for user in payload["recipients"]}
        return structs.convert({**payload, "nicks": nicknames, "recipients": recipients}, channel_models.GroupDMChannel)

    def _deserialize_guild_channel(
        self,
        payload: data_binding.JSONObject,
        wire: type[PermissibleGuildChannelT],
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake],
    ) -> PermissibleGuildChannelT:
        channel = structs.convert(payload, wire)
        # Discord leaves the guild ID out in GUILD_CREATE.
        if guild_id is not undefined.UNDEFINED and typing.cast("snowflakes.Snowflake | None", channel.guild_id) is None:
            msgspec.structs.force_setattr(channel, "guild_id", guild_id)
        return channel

    @typing_extensions.override
    def deserialize_guild_category(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildCategory:
        return self._deserialize_guild_channel(payload, _GuildCategoryWire, guild_id)

    @typing_extensions.override
    def deserialize_guild_text_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildTextChannel:
        return self._deserialize_guild_channel(payload, _GuildTextChannelWire, guild_id)

    @typing_extensions.override
    def deserialize_guild_news_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildNewsChannel:
        return self._deserialize_guild_channel(payload, _GuildNewsChannelWire, guild_id)

    @typing_extensions.override
    def deserialize_guild_voice_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildVoiceChannel:
        return self._deserialize_guild_channel(payload, _GuildVoiceChannelWire, guild_id)

    @typing_extensions.override
    def deserialize_guild_stage_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildStageChannel:
        return self._deserialize_guild_channel(payload, _GuildStageChannelWire, guild_id)

    @typing_extensions.override
    def deserialize_guild_forum_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildForumChannel:
        return self._deserialize_guild_channel(payload, _GuildForumChannelWire, guild_id)

    @typing_extensions.override
    def serialize_forum_tag(self, tag: channel_models.ForumTag) -> data_binding.JSONObject:
        return {
            "id": tag.id,
            "name": tag.name,
            "moderated": tag.moderated,
            "emoji_id": tag.emoji_id,
            "emoji_name": tag.unicode_emoji,
        }

    @typing_extensions.override
    def deserialize_thread_member(
        self,
        payload: data_binding.JSONObject,
        *,
        thread_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        user_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.ThreadMember:
        if thread_id:
            payload = {**payload, "id": thread_id}
        if user_id:
            payload = {**payload, "user_id": user_id}
        return structs.convert(payload, channel_models.ThreadMember)

    @typing_extensions.override
    def deserialize_guild_thread(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        member: undefined.UndefinedNoneOr[channel_models.ThreadMember] = undefined.UNDEFINED,
        user_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildThreadChannel:
        channel_type = channel_models.ChannelType(payload["type"])
        if deserialize := self._thread_channel_type_mapping.get(channel_type):
            return deserialize(payload, guild_id=guild_id, member=member, user_id=user_id)

        _LOGGER.debug("Unrecognised thread channel type %s", channel_type)
        msg = f"Unrecognised thread channel type {channel_type}"
        raise errors.UnrecognisedEntityError(msg)

    def _deserialize_thread(
        self,
        payload: data_binding.JSONObject,
        wire: type[ThreadChannelT],
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake],
        member: undefined.UndefinedNoneOr[channel_models.ThreadMember],
        user_id: undefined.UndefinedOr[snowflakes.Snowflake],
    ) -> ThreadChannelT:
        thread = structs.convert(payload, wire)
        if guild_id is not undefined.UNDEFINED and typing.cast("snowflakes.Snowflake | None", thread.guild_id) is None:
            msgspec.structs.force_setattr(thread, "guild_id", guild_id)
        if thread.member is not None:
            if user_id:
                msgspec.structs.force_setattr(thread.member, "user_id", user_id)
        elif member is not undefined.UNDEFINED:
            msgspec.structs.force_setattr(thread, "member", member)

        return thread

    @typing_extensions.override
    def deserialize_guild_news_thread(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        member: undefined.UndefinedNoneOr[channel_models.ThreadMember] = undefined.UNDEFINED,
        user_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildNewsThread:
        return self._deserialize_thread(payload, _GuildNewsThreadWire, guild_id, member, user_id)

    @typing_extensions.override
    def deserialize_guild_public_thread(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        member: undefined.UndefinedNoneOr[channel_models.ThreadMember] = undefined.UNDEFINED,
        user_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildPublicThread:
        return self._deserialize_thread(payload, _GuildPublicThreadWire, guild_id, member, user_id)

    @typing_extensions.override
    def deserialize_guild_private_thread(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        member: undefined.UndefinedNoneOr[channel_models.ThreadMember] = undefined.UNDEFINED,
        user_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildPrivateThread:
        return self._deserialize_thread(payload, _GuildPrivateThreadWire, guild_id, member, user_id)

    @typing_extensions.override
    def deserialize_guild_media_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.GuildMediaChannel:
        return self._deserialize_guild_channel(payload, _GuildMediaChannelWire, guild_id)

    @typing_extensions.override
    def deserialize_stage_instance(
        self, payload: data_binding.JSONObject | msgspec.Raw
    ) -> stage_instances.StageInstance:
        return structs.convert(payload, stage_instances.StageInstance)

    @typing_extensions.override
    def deserialize_channel(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> channel_models.PartialChannel:
        channel_type = channel_models.ChannelType(payload["type"])
        if guild_channel_model := self._guild_channel_type_mapping.get(channel_type):
            return guild_channel_model(payload, guild_id=guild_id)

        if thread_channel_deserialize := self._thread_channel_type_mapping.get(channel_type):
            return thread_channel_deserialize(payload, guild_id=guild_id)

        if dm_channel_model := self._dm_channel_type_mapping.get(channel_type):
            return dm_channel_model(payload)

        _LOGGER.debug("Unrecognised channel type %s", channel_type)
        msg = f"Unrecognised channel type {channel_type}"
        raise errors.UnrecognisedEntityError(msg)

    ################
    # EMBED MODELS #
    ################

    @typing_extensions.override
    def deserialize_embed(self, payload: data_binding.JSONObject) -> embed_models.Embed:
        return structs.convert(payload, _EmbedWire)

    # We rather keep everything we can here inline.
    @typing_extensions.override
    def serialize_embed(  # noqa: C901, PLR0912, PLR0915
        self, embed: embed_models.EmbedBuilder | embed_models.Embed
    ) -> tuple[data_binding.JSONObject, list[files.Resource[files.AsyncReader]]]:
        payload: dict[str, typing.Any] = {}
        uploads: list[files.Resource[files.AsyncReader]] = []

        if embed.title is not None:
            payload["title"] = embed.title

        if embed.description is not None:
            payload["description"] = embed.description

        if embed.url is not None:
            payload["url"] = embed.url

        if embed.timestamp is not None:
            payload["timestamp"] = embed.timestamp.isoformat()

        if embed.color is not None:
            payload["color"] = int(embed.color)

        if embed.footer is not None:
            footer_payload: typing.MutableMapping[str, typing.Any] = {}

            if embed.footer.text is not None:
                footer_payload["text"] = embed.footer.text

            if embed.footer.icon is not None:
                if not isinstance(embed.footer.icon.resource, files.WebResource):
                    uploads.append(embed.footer.icon.resource)

                footer_payload["icon_url"] = embed.footer.icon.url

            payload["footer"] = footer_payload

        if embed.image is not None:
            image_payload: typing.MutableMapping[str, typing.Any] = {}

            if not isinstance(embed.image.resource, files.WebResource):
                uploads.append(embed.image.resource)

            image_payload["url"] = embed.image.url
            payload["image"] = image_payload

        if embed.thumbnail is not None:
            thumbnail_payload: typing.MutableMapping[str, typing.Any] = {}

            if not isinstance(embed.thumbnail.resource, files.WebResource):
                uploads.append(embed.thumbnail.resource)

            thumbnail_payload["url"] = embed.thumbnail.url
            payload["thumbnail"] = thumbnail_payload

        if embed.author is not None:
            author_payload: typing.MutableMapping[str, typing.Any] = {}

            if embed.author.name is not None:
                author_payload["name"] = embed.author.name

            if embed.author.url is not None:
                author_payload["url"] = embed.author.url

            if embed.author.icon is not None:
                if not isinstance(embed.author.icon.resource, files.WebResource):
                    uploads.append(embed.author.icon.resource)
                author_payload["icon_url"] = embed.author.icon.url

            payload["author"] = author_payload

        if embed.fields:
            field_payloads: list[data_binding.JSONObject] = []
            for i, field in enumerate(embed.fields):
                # Yep, these are technically two unreachable branches. However, this is an incredibly
                # common mistake to make when working with embeds and not using a static type
                # checker, so I have added these as additional safeguards for UX and ease
                # of debugging. The case that there are `None` should be detected immediately by
                # static type checkers, regardless.
                name = str(field.name) if field.name is not None else None
                value = str(field.value) if field.value is not None else None

                if name is None:
                    msg = f"in embed.fields[{i}].name - cannot have `None`"  # type: ignore[unreachable]
                    raise TypeError(msg)

                if value is None:
                    msg = f"in embed.fields[{i}].value - cannot have `None`"  # type: ignore[unreachable]
                    raise TypeError(msg)

                # Name and value always have to be specified; we can always
                # send a default `inline` value also just to keep this simpler.
                field_payloads.append({"name": name, "value": value, "inline": field.is_inline})
            payload["fields"] = field_payloads

        return payload, uploads

    ################
    # EMOJI MODELS #
    ################

    @typing_extensions.override
    def deserialize_unicode_emoji(self, payload: data_binding.JSONObject) -> emoji_models.UnicodeEmoji:
        return emoji_models.UnicodeEmoji(payload["name"])

    @typing_extensions.override
    def deserialize_custom_emoji(self, payload: data_binding.JSONObject) -> emoji_models.CustomEmoji:
        return structs.convert(payload, emoji_models.CustomEmoji)

    @typing_extensions.override
    def deserialize_known_custom_emoji(
        self,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> emoji_models.KnownCustomEmoji:
        emoji = structs.convert(payload, emoji_models.KnownCustomEmoji)
        if guild_id and emoji.guild_id is None:
            msgspec.structs.force_setattr(emoji, "guild_id", guild_id)
        return emoji

    @typing_extensions.override
    def deserialize_known_custom_emojis(
        self, payload: data_binding.JSONArray | msgspec.Raw, *, guild_id: snowflakes.Snowflake
    ) -> typing.Sequence[emoji_models.KnownCustomEmoji]:
        emojis = structs.convert(payload, list[emoji_models.KnownCustomEmoji])
        structs.fill_guild_id(emojis, guild_id)
        return emojis

    @typing_extensions.override
    def deserialize_emoji(
        self, payload: data_binding.JSONObject
    ) -> emoji_models.UnicodeEmoji | emoji_models.CustomEmoji:
        if payload.get("id") is not None:
            return self.deserialize_custom_emoji(payload)

        return self.deserialize_unicode_emoji(payload)

    def _convert_with_emoji(self, payload: data_binding.JSONObject, tp: type[EmojiModelT]) -> EmojiModelT:
        # Emojis are untagged unicode/custom emojis, so they are set after decoding.
        model = structs.convert({**payload, "emoji": None}, tp)
        if raw_emoji := payload.get("emoji"):
            model = model.replace(emoji=self.deserialize_emoji(raw_emoji))

        return model

    ##################
    # GATEWAY MODELS #
    ##################

    @typing_extensions.override
    def deserialize_gateway_bot_info(self, payload: data_binding.JSONObject) -> gateway_models.GatewayBotInfo:
        limit = payload["session_start_limit"]
        reshaped_limit = {
            **limit,
            # Discord sends milliseconds, msgspec reads integers as seconds.
            "reset_after": limit["reset_after"] / 1000,
            # A concurrency of 0 would hang startup, so never trust Discord to send at least 1.
            "max_concurrency": max(limit["max_concurrency"], 1),
        }
        return structs.convert({**payload, "session_start_limit": reshaped_limit}, gateway_models.GatewayBotInfo)

    ################
    # GUILD MODELS #
    ################

    @typing_extensions.override
    def deserialize_guild_widget(self, payload: data_binding.JSONObject) -> guild_models.GuildWidget:
        return structs.convert(payload, guild_models.GuildWidget)

    @typing_extensions.override
    def deserialize_welcome_screen(self, payload: data_binding.JSONObject) -> guild_models.WelcomeScreen:
        return structs.convert(payload, guild_models.WelcomeScreen)

    @typing_extensions.override
    def serialize_welcome_channel(self, welcome_channel: guild_models.WelcomeChannel) -> data_binding.JSONObject:
        payload: dict[str, typing.Any] = {
            "channel_id": str(welcome_channel.channel_id),
            "description": welcome_channel.description,
        }

        if welcome_channel.emoji_id is not None:
            payload["emoji_id"] = str(welcome_channel.emoji_id)

        elif welcome_channel.emoji_name is not None:
            payload["emoji_name"] = str(welcome_channel.emoji_name)

        return payload

    def _deserialize_guild_onboarding_prompt(
        self, payload: data_binding.JSONObject
    ) -> guild_models.GuildOnboardingPrompt:
        # Option emojis are untagged unicode/custom emojis, which msgspec can't decode, so options are built here.
        options = [
            guild_models.GuildOnboardingPromptOption(
                id=snowflakes.Snowflake(option_payload["id"]),
                channel_ids=[snowflakes.Snowflake(channel_id) for channel_id in option_payload["channel_ids"]],
                role_ids=[snowflakes.Snowflake(role_id) for role_id in option_payload["role_ids"]],
                title=option_payload["title"],
                description=option_payload.get("description"),
                emoji=self.deserialize_emoji(option_payload["emoji"]),
            )
            for option_payload in payload["options"]
        ]
        return structs.convert({**payload, "options": options}, guild_models.GuildOnboardingPrompt)

    @typing_extensions.override
    def deserialize_guild_onboarding(self, payload: data_binding.JSONObject) -> guild_models.GuildOnboarding:
        prompts = [self._deserialize_guild_onboarding_prompt(prompt) for prompt in payload["prompts"]]
        return structs.convert({**payload, "prompts": prompts}, guild_models.GuildOnboarding)

    @typing_extensions.override
    def deserialize_member(
        self,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        user: undefined.UndefinedOr[user_models.User] = undefined.UNDEFINED,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> guild_models.Member:
        if user is not undefined.UNDEFINED:
            payload = {**data_binding.load_json_object(payload), "user": user}

        member = structs.convert(payload, guild_models.Member)
        structs.fix_member(member, None if guild_id is undefined.UNDEFINED else guild_id)
        return member

    @typing_extensions.override
    def deserialize_members(
        self, payload: data_binding.JSONArray | msgspec.Raw, *, guild_id: snowflakes.Snowflake
    ) -> typing.Sequence[guild_models.Member]:
        members = structs.convert(payload, list[guild_models.Member])
        for member in members:
            structs.fix_member(member, guild_id)
        return members

    @typing_extensions.override
    def deserialize_role(
        self, payload: data_binding.JSONObject | msgspec.Raw, *, guild_id: snowflakes.Snowflake
    ) -> guild_models.Role:
        role = structs.convert(payload, _RoleWire)
        msgspec.structs.force_setattr(role, "guild_id", guild_id)
        return role

    @typing_extensions.override
    def deserialize_roles(
        self, payload: data_binding.JSONArray | msgspec.Raw, *, guild_id: snowflakes.Snowflake
    ) -> typing.Sequence[guild_models.Role]:
        roles = structs.convert(payload, list[_RoleWire])
        structs.fill_guild_id(roles, guild_id)
        return roles

    @typing_extensions.override
    def deserialize_partial_integration(self, payload: data_binding.JSONObject) -> guild_models.PartialIntegration:
        return structs.convert(payload, guild_models.PartialIntegration)

    @typing_extensions.override
    def deserialize_integration(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> guild_models.Integration:
        payload = dict(payload)
        if guild_id is not undefined.UNDEFINED:
            payload["guild_id"] = guild_id

        if application := payload.get("application"):
            payload["application"] = _application_payload(application)

        # Discord sends days, msgspec reads integers as seconds.
        if (grace_period := payload.get("expire_grace_period")) is not None:
            payload["expire_grace_period"] = grace_period * 86400

        return structs.convert(payload, guild_models.Integration)

    @typing_extensions.override
    def deserialize_guild_member_ban(self, payload: data_binding.JSONObject) -> guild_models.GuildBan:
        return structs.convert(payload, guild_models.GuildBan)

    @typing_extensions.override
    def deserialize_bulk_ban_response(self, payload: data_binding.JSONObject) -> guild_models.BulkBanResponse:
        return structs.convert(payload, guild_models.BulkBanResponse)

    @typing_extensions.override
    def deserialize_guild_preview(self, payload: data_binding.JSONObject) -> guild_models.GuildPreview:
        preview = structs.convert({**payload, "emojis": _by_id(payload["emojis"])}, guild_models.GuildPreview)
        structs.fill_guild_id(preview.emojis.values(), preview.id)
        return preview

    @typing_extensions.override
    def deserialize_guild_incidents(self, payload: data_binding.JSONObject | None) -> guild_models.GuildIncidents:
        return structs.convert(payload or {}, guild_models.GuildIncidents)

    @typing_extensions.override
    def deserialize_rest_guild(self, payload: data_binding.JSONObject | msgspec.Raw) -> guild_models.RESTGuild:
        return structs.convert(payload, _RESTGuildWire)

    @typing_extensions.override
    def deserialize_gateway_guild(
        self, payload: data_binding.JSONObject, *, user_id: snowflakes.Snowflake
    ) -> entity_factory.GatewayGuildDefinition:
        return _GatewayGuildDefinition(snowflakes.Snowflake(payload["id"]), payload, self, user_id)

    #################
    # INVITE MODELS #
    #################

    @typing_extensions.override
    def deserialize_vanity_url(self, payload: data_binding.JSONObject) -> invite_models.VanityURL:
        # Built by hand to keep the null code of guilds without a vanity URL, which InviteCode types as str.
        return invite_models.VanityURL(code=payload["code"], uses=int(payload["uses"]))

    def _deserialize_invite(self, payload: data_binding.JSONObject, tp: type[InviteT]) -> InviteT:
        payload = {**payload, "roles": [_role_payload(role) for role in payload.get("roles") or ()]}
        if target_application := payload.get("target_application"):
            payload["target_application"] = _application_payload(target_application)

        # Scheduled events are dispatched on their type, so they are built separately.
        scheduled_event = payload.pop("guild_scheduled_event", None)
        invite = structs.convert(payload, tp)
        if scheduled_event is not None:
            invite = invite.replace(guild_scheduled_event=self.deserialize_scheduled_event(scheduled_event))

        return invite

    @typing_extensions.override
    def deserialize_invite(self, payload: data_binding.JSONObject) -> invite_models.Invite:
        return self._deserialize_invite(payload, invite_models.Invite)

    @typing_extensions.override
    def deserialize_invite_with_metadata(self, payload: data_binding.JSONObject) -> invite_models.InviteWithMetadata:
        return self._deserialize_invite(payload, invite_models.InviteWithMetadata)

    ######################
    # INTERACTION MODELS #
    ######################

    def _reshape_command_option(self, payload: data_binding.JSONObject) -> data_binding.JSONObject:
        # Discord sends null for unset localizations, and empty choices/options/channel types mean unset.
        return {
            **payload,
            "name_localizations": payload.get("name_localizations") or {},
            "description_localizations": payload.get("description_localizations") or {},
            "choices": [
                {**choice, "name_localizations": choice.get("name_localizations") or {}}
                for choice in payload.get("choices") or ()
            ]
            or None,
            "options": [self._reshape_command_option(option) for option in payload.get("options") or ()] or None,
            "channel_types": payload.get("channel_types") or None,
        }

    def _reshape_command(
        self, payload: data_binding.JSONObject, guild_id: undefined.UndefinedNoneOr[snowflakes.Snowflake]
    ) -> data_binding.JSONObject:
        # Discord considers 0 the same thing as ADMINISTRATORS, but we make it nicer to work with
        # by setting it correctly.
        default_member_permissions = payload["default_member_permissions"]
        if default_member_permissions == 0:
            default_member_permissions = permission_models.Permissions.ADMINISTRATOR

        payload = {
            **payload,
            "default_member_permissions": default_member_permissions or 0,
            "name_localizations": payload.get("name_localizations") or {},
            "description_localizations": payload.get("description_localizations") or {},
            "integration_types": [int(integration_type) for integration_type in payload.get("integration_types", ())],
            "contexts": [int(context) for context in payload.get("contexts") or ()],
            "options": [self._reshape_command_option(option) for option in payload.get("options") or ()] or None,
        }
        if guild_id is not undefined.UNDEFINED:
            payload["guild_id"] = guild_id

        return payload

    @typing_extensions.override
    def deserialize_slash_command(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> commands.SlashCommand:
        return structs.convert(self._reshape_command(payload, guild_id), commands.SlashCommand)

    @typing_extensions.override
    def deserialize_context_menu_command(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> commands.ContextMenuCommand:
        return structs.convert(self._reshape_command(payload, guild_id), commands.ContextMenuCommand)

    @typing_extensions.override
    def deserialize_command(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> commands.PartialCommand:
        command_type = commands.CommandType(payload["type"])

        if deserialize := self._command_mapping.get(command_type):
            return deserialize(payload, guild_id=guild_id)

        _LOGGER.debug("Unknown command type %s", command_type)
        msg = f"Unrecognised command type {command_type}"
        raise errors.UnrecognisedEntityError(msg)

    @typing_extensions.override
    def deserialize_guild_command_permissions(
        self, payload: data_binding.JSONObject
    ) -> commands.GuildCommandPermissions:
        payload = {**payload, "command_id": payload["id"]}
        return structs.convert(payload, commands.GuildCommandPermissions)

    @typing_extensions.override
    def serialize_command_permission(self, permission: commands.CommandPermission) -> data_binding.JSONObject:
        return {"id": str(permission.id), "type": permission.type, "permission": permission.has_access}

    def _deserialize_resolved_option_data(
        self, payload: data_binding.JSONObject, *, guild_id: snowflakes.Snowflake | None = None
    ) -> base_interactions.ResolvedOptionData:
        resolved = self._convert_wire(payload, _ResolvedWire)
        _fix_resolved(resolved, guild_id, self.deserialize_role)
        return resolved

    @typing_extensions.override
    def deserialize_command_interaction(
        self, payload: data_binding.JSONObject
    ) -> command_interactions.CommandInteraction:
        return self._convert_interaction(payload, _CommandInteractionWire)

    @typing_extensions.override
    def deserialize_autocomplete_interaction(
        self, payload: data_binding.JSONObject
    ) -> command_interactions.AutocompleteInteraction:
        return self._convert_interaction(payload, _AutocompleteInteractionWire)

    @typing_extensions.override
    def deserialize_modal_interaction(self, payload: data_binding.JSONObject) -> modal_interactions.ModalInteraction:
        return self._convert_interaction(payload, _ModalInteractionWire)

    @typing_extensions.override
    def deserialize_interaction(
        self, payload: data_binding.JSONObject | msgspec.Raw
    ) -> base_interactions.PartialInteraction:
        if isinstance(payload, msgspec.Raw):
            # The wire classes are a tagged union, so the type is dispatched while decoding.
            try:
                return self._convert_interaction(
                    payload, typing.cast("type[base_interactions.PartialInteraction]", _INTERACTION_WIRES)
                )
            except msgspec.ValidationError:
                interaction_type = base_interactions.InteractionType(_INTERACTION_TYPE_DECODER.decode(payload).type)
                if interaction_type in self._interaction_type_mapping:
                    raise
        else:
            interaction_type = base_interactions.InteractionType(payload["type"])
            if deserialize := self._interaction_type_mapping.get(interaction_type):
                return deserialize(payload)

        _LOGGER.debug("Unknown interaction type %s", interaction_type)
        msg = f"Unrecognised interaction type {interaction_type}"
        raise errors.UnrecognisedEntityError(msg)

    @typing_extensions.override
    def deserialize_interaction_callback_response(
        self, payload: data_binding.JSONObject
    ) -> base_interactions.InteractionCallbackResponse:
        if (resource := payload.get("resource")) and (message := resource.get("message")):
            payload = {**payload, "resource": {**resource, "message": self.deserialize_message(message)}}

        return structs.convert(payload, base_interactions.InteractionCallbackResponse)

    @typing_extensions.override
    def serialize_command_option(self, option: commands.CommandOption) -> data_binding.JSONObject:
        payload: typing.MutableMapping[str, typing.Any] = {
            "type": option.type,
            "name": option.name,
            "description": option.description,
            "required": option.is_required,
            "name_localizations": option.name_localizations,
            "description_localizations": option.description_localizations,
        }

        if option.channel_types is not None:
            payload["channel_types"] = option.channel_types

        if option.choices is not None:
            payload["choices"] = [
                {"name": choice.name, "name_localizations": choice.name_localizations, "value": choice.value}
                for choice in option.choices
            ]

        if option.options is not None:
            payload["options"] = [self.serialize_command_option(suboption) for suboption in option.options]

        if option.autocomplete:
            payload["autocomplete"] = True

        if option.min_value is not None:
            payload["min_value"] = option.min_value
        if option.max_value is not None:
            payload["max_value"] = option.max_value

        if option.min_length is not None:
            payload["min_length"] = option.min_length
        if option.max_length is not None:
            payload["max_length"] = option.max_length

        return payload

    @typing_extensions.override
    def deserialize_component_interaction(
        self, payload: data_binding.JSONObject
    ) -> component_interactions.ComponentInteraction:
        return self._convert_interaction(payload, _ComponentInteractionWire)

    @typing_extensions.override
    def deserialize_sticker_pack(self, payload: data_binding.JSONObject) -> sticker_models.StickerPack:
        payload = {**payload, "stickers": [_split_sticker_tags(sticker) for sticker in payload["stickers"]]}
        return structs.convert(payload, sticker_models.StickerPack)

    @typing_extensions.override
    def deserialize_partial_sticker(self, payload: data_binding.JSONObject) -> sticker_models.PartialSticker:
        return structs.convert(payload, sticker_models.PartialSticker)

    @typing_extensions.override
    def deserialize_standard_sticker(self, payload: data_binding.JSONObject) -> sticker_models.StandardSticker:
        return structs.convert(_split_sticker_tags(payload), sticker_models.StandardSticker)

    @typing_extensions.override
    def deserialize_guild_sticker(self, payload: data_binding.JSONObject) -> sticker_models.GuildSticker:
        return structs.convert(payload, sticker_models.GuildSticker)

    ####################
    # COMPONENT MODELS #
    ####################

    def _deserialize_modal_components(
        self, payloads: data_binding.JSONArray
    ) -> typing.Sequence[component_models.ModalActionRowComponent]:
        try:
            return msgspec.convert(
                {"components": payloads}, _ModalComponentsWire, dec_hook=structs.dec_hook, strict=False
            ).components
        except msgspec.ValidationError:
            pass

        top_level_components: list[component_models.ModalActionRowComponent] = []

        for payload in payloads:
            top_level_component_type = component_models.ComponentType(payload["type"])

            if top_level_component_type != component_models.ComponentType.ACTION_ROW:
                _LOGGER.debug("Unknown top-level message component type %s", top_level_component_type)
                continue

            components: list[component_models.ModalComponentTypesT] = []

            for component_payload in payload["components"]:
                component_type = component_models.ComponentType(component_payload["type"])

                if (deserializer := self._modal_component_type_mapping.get(component_type)) is None:
                    _LOGGER.debug("Unknown component type %s", component_type)
                    continue

                components.append(deserializer(component_payload))

            if components:
                # If we somehow get a top-level component full of unknown components, ignore the top-level
                # component all-together
                top_level_components.append(
                    component_models.ActionRowComponent(
                        type=top_level_component_type, id=payload["id"], components=components
                    )
                )

        return top_level_components

    def _deserialize_top_level_components(
        self, payloads: data_binding.JSONArray
    ) -> typing.Sequence[component_models.TopLevelComponentTypesT]:
        try:
            return msgspec.convert(
                {"components": payloads}, _TopLevelComponentsWire, dec_hook=structs.dec_hook, strict=False
            ).components
        except msgspec.ValidationError:
            pass

        top_level_components: list[component_models.TopLevelComponentTypesT] = []

        for payload in payloads:
            top_level_component_type = component_models.ComponentType(payload["type"])

            if deserializer := self._top_level_components_mapping.get(top_level_component_type):
                top_level_components.append(deserializer(payload))
            else:
                _LOGGER.debug("Unknown component type %s", top_level_component_type)
                continue

        return top_level_components

    def _deserialize_button(self, payload: data_binding.JSONObject) -> component_models.ButtonComponent:
        return structs.convert(payload, _ButtonWire)

    def _deserialize_select_menu(self, payload: data_binding.JSONObject) -> component_models.SelectMenuComponent:
        return structs.convert(payload, component_models.SelectMenuComponent)

    def _deserialize_text_select_menu(
        self, payload: data_binding.JSONObject
    ) -> component_models.TextSelectMenuComponent:
        return structs.convert(payload, _TextSelectMenuWire)

    def _deserialize_channel_select_menu(
        self, payload: data_binding.JSONObject
    ) -> component_models.ChannelSelectMenuComponent:
        return structs.convert(payload, component_models.ChannelSelectMenuComponent)

    def _deserialize_text_input(self, payload: data_binding.JSONObject) -> component_models.TextInputComponent:
        return structs.convert(payload, component_models.TextInputComponent)

    def _deserialize_media(self, payload: data_binding.JSONObject) -> component_models.MediaResource:
        return structs.convert(payload, _MediaWire)

    def _deserialize_action_row_component(
        self, payload: data_binding.JSONObject
    ) -> component_models.ActionRowComponent[component_models.PartialComponent]:
        components: list[component_models.PartialComponent] = []

        for component_payload in payload["components"]:
            component_type = component_models.ComponentType(component_payload["type"])

            if (deserializer := self._action_row_component_type_mapping.get(component_type)) is None:
                _LOGGER.debug("Unknown component type %s", component_type)
                continue

            components.append(deserializer(component_payload))

        return component_models.ActionRowComponent(
            type=component_models.ComponentType.ACTION_ROW, id=payload["id"], components=components
        )

    def _deserialize_section_component(self, payload: data_binding.JSONObject) -> component_models.SectionComponent:
        accessory_payload = payload["accessory"]
        accessory_type = component_models.ComponentType(accessory_payload["type"])
        if (accessory_deserializer := self._section_accessory_mapping.get(accessory_type)) is None:
            _LOGGER.debug("Unknown section accessory type %s", accessory_type)
            msg = f"Unknown section accessory type {accessory_type}"
            raise errors.UnrecognisedEntityError(msg)
        accessory = accessory_deserializer(accessory_payload)

        components: list[component_models.SectionComponentTypesT] = []
        for component_payload in payload["components"]:
            component_type = component_models.ComponentType(component_payload["type"])

            if (deserializer := self._section_component_mapping.get(component_type)) is None:
                _LOGGER.debug("Unknown section component with type %s", accessory_type)
                continue

            components.append(deserializer(component_payload))

        return component_models.SectionComponent(
            type=component_models.ComponentType.SECTION, id=payload["id"], components=components, accessory=accessory
        )

    def _deserialize_thumbnail_component(self, payload: data_binding.JSONObject) -> component_models.ThumbnailComponent:
        return structs.convert(payload, _ThumbnailWire)

    def _deserialize_text_display_component(
        self, payload: data_binding.JSONObject
    ) -> component_models.TextDisplayComponent:
        return structs.convert(payload, component_models.TextDisplayComponent)

    def _deserialize_media_gallery_component(
        self, payload: data_binding.JSONObject
    ) -> component_models.MediaGalleryComponent:
        return structs.convert(payload, _MediaGalleryWire)

    def _deserialize_media_gallery_item(self, payload: data_binding.JSONObject) -> component_models.MediaGalleryItem:
        return structs.convert(payload, _MediaGalleryItemWire)

    def _deserialize_separator_component(self, payload: data_binding.JSONObject) -> component_models.SeparatorComponent:
        return structs.convert(payload, component_models.SeparatorComponent)

    def _deserialize_file_component(self, payload: data_binding.JSONObject) -> component_models.FileComponent:
        return structs.convert(payload, _FileWire)

    def _deserialize_container_component(self, payload: data_binding.JSONObject) -> component_models.ContainerComponent:
        components: list[component_models.ContainerTypesT] = []

        for component_payload in payload["components"]:
            component_type = component_models.ComponentType(component_payload["type"])

            if component_type == component_models.ComponentType.ACTION_ROW:
                if action_row := self._deserialize_action_row_component(component_payload):
                    components.append(action_row)

                continue

            if (deserializer := self._container_component_mapping.get(component_type)) is None:
                _LOGGER.debug("Unknown component type %s", component_type)
                continue

            components.append(deserializer(component_payload))

        accent_color: color_models.Color | None = None
        if raw_accent_color := payload.get("accent_color"):
            accent_color = color_models.Color.from_int(raw_accent_color)

        return component_models.ContainerComponent(
            type=component_models.ComponentType.CONTAINER,
            id=payload.get("id", None),
            accent_color=accent_color,
            is_spoiler=payload.get("spoiler", False),
            components=components,
        )

    ##################
    # MESSAGE MODELS #
    ##################

    def _deserialize_message_attachment(self, payload: data_binding.JSONObject) -> message_models.Attachment:
        return structs.convert(payload, message_models.Attachment)

    def _convert_wire(
        self, payload: data_binding.JSONObject | data_binding.JSONArray | msgspec.Raw, tp: type[ValueT]
    ) -> ValueT:
        # For payloads holding messages, whose wire classes build some parts with the factory's builders.
        previous = _BUILDERS.builders
        _BUILDERS.builders = self._wire_builders
        try:
            return structs.convert(payload, tp)
        finally:
            # Don't keep the factory (and its app) alive after the decode.
            _BUILDERS.builders = previous

    def _convert_interaction(
        self, payload: data_binding.JSONObject | msgspec.Raw, tp: type[InteractionT]
    ) -> InteractionT:
        interaction = self._convert_wire(payload, tp)
        msgspec.structs.force_setattr(interaction, "app", self._app)
        return interaction

    def _deserialize_interaction_metadata(
        self, payload: data_binding.JSONObject
    ) -> base_interactions.PartialInteractionMetadata:
        interaction_metadata_type = base_interactions.InteractionType(payload["type"])
        if (metadata_type := self._interaction_metadata_mapping.get(interaction_metadata_type)) is None:
            _LOGGER.debug("Unrecognised interaction metadata type: %s", interaction_metadata_type)
            msg = f"Unrecognised interaction metadata type: {interaction_metadata_type}"
            raise errors.UnrecognisedEntityError(msg)

        # Keys integration owners by int, since msgspec only decodes enum keys from ints.
        owners = payload["authorizing_integration_owners"]
        reshaped = {**payload, "authorizing_integration_owners": {int(key): value for key, value in owners.items()}}
        if triggering_metadata := payload.get("triggering_interaction_metadata"):
            reshaped["triggering_interaction_metadata"] = self._deserialize_interaction_metadata(triggering_metadata)

        return structs.convert(reshaped, metadata_type)

    @typing_extensions.override
    def deserialize_message_snapshot(self, payload: data_binding.JSONObject) -> message_models.MessageSnapshot:
        return structs.convert(payload, _MessageSnapshotEnvelope).build(self._wire_builders)

    @typing_extensions.override
    def deserialize_pinned_message(self, payload: data_binding.JSONObject) -> message_models.PinnedMessage:
        return message_models.PinnedMessage(
            pinned_at=time.iso8601_datetime_string_to_datetime(payload["pinned_at"]),
            message=self.deserialize_message(payload["message"]),
        )

    @typing_extensions.override
    def deserialize_partial_message(
        self, payload: data_binding.JSONObject | msgspec.Raw
    ) -> message_models.PartialMessage:
        return self._convert_wire(payload, _PartialMessageWire)

    @typing_extensions.override
    def deserialize_message(self, payload: data_binding.JSONObject | msgspec.Raw) -> message_models.Message:
        return self._convert_wire(payload, _MessageWire)

    @typing_extensions.override
    def deserialize_messages(
        self, payload: data_binding.JSONArray | msgspec.Raw
    ) -> typing.Sequence[message_models.Message]:
        return self._convert_wire(payload, list[_MessageWire])

    @typing_extensions.override
    def deserialize_message_search_result(self, payload: data_binding.JSONObject) -> message_models.MessageSearchResult:
        messages = [self.deserialize_message(message) for group in payload["messages"] for message in group]

        threads: list[channel_models.GuildThreadChannel] = []
        for thread_payload in payload.get("threads", ()):
            try:
                threads.append(self.deserialize_guild_thread(thread_payload))
            except errors.UnrecognisedEntityError:
                # Ignore the thread, this has already been logged
                continue

        members = [self.deserialize_thread_member(member) for member in payload.get("members", ())]

        return message_models.MessageSearchResult(
            doing_deep_historical_index=payload["doing_deep_historical_index"],
            documents_indexed=payload.get("documents_indexed"),
            total_results=int(payload["total_results"]),
            messages=messages,
            threads=threads,
            members=members,
        )

    ###################
    # PRESENCE MODELS #
    ###################

    @typing_extensions.override
    def deserialize_member_presence(
        self,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> presence_models.MemberPresence:
        return structs.convert(payload, _MemberPresencePayload).build(self, guild_id)

    ##########################
    # SCHEDULED EVENT MODELS #
    ##########################

    @typing_extensions.override
    def deserialize_scheduled_external_event(
        self, payload: data_binding.JSONObject
    ) -> scheduled_events_models.ScheduledExternalEvent:
        payload = {**payload, "location": payload["entity_metadata"]["location"]}
        return structs.convert(payload, scheduled_events_models.ScheduledExternalEvent)

    @typing_extensions.override
    def deserialize_scheduled_stage_event(
        self, payload: data_binding.JSONObject
    ) -> scheduled_events_models.ScheduledStageEvent:
        return structs.convert(payload, scheduled_events_models.ScheduledStageEvent)

    @typing_extensions.override
    def deserialize_scheduled_voice_event(
        self, payload: data_binding.JSONObject
    ) -> scheduled_events_models.ScheduledVoiceEvent:
        return structs.convert(payload, scheduled_events_models.ScheduledVoiceEvent)

    @typing_extensions.override
    def deserialize_scheduled_event(self, payload: data_binding.JSONObject) -> scheduled_events_models.ScheduledEvent:
        event_type = scheduled_events_models.ScheduledEventType(payload["entity_type"])

        if converter := self._scheduled_event_type_mapping.get(event_type):
            return converter(payload)

        _LOGGER.debug("Unrecognised scheduled event type %s", event_type)
        msg = f"Unrecognised scheduled event type {event_type}"
        raise errors.UnrecognisedEntityError(msg)

    @typing_extensions.override
    def deserialize_scheduled_event_user(
        self,
        payload: data_binding.JSONObject,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
    ) -> scheduled_events_models.ScheduledEventUser:
        user = self.deserialize_user(payload["user"])

        member: guild_models.Member | None = None
        if raw_member := payload.get("member"):
            member = self.deserialize_member(raw_member, user=user, guild_id=guild_id)

        payload = {**payload, "user": user, "member": member}
        return structs.convert(payload, scheduled_events_models.ScheduledEventUser)

    ###################
    # TEMPLATE MODELS #
    ###################

    @typing_extensions.override
    def deserialize_template(self, payload: data_binding.JSONObject) -> template_models.Template:
        source_guild_payload = payload["serialized_source_guild"]
        # For some reason the guild ID isn't on the actual guild object in this special case.
        guild_id = snowflakes.Snowflake(payload["source_guild_id"])

        channels = {}
        for channel_payload in source_guild_payload["channels"]:
            channel = self.deserialize_channel(channel_payload, guild_id=guild_id)
            assert isinstance(channel, channel_models.GuildChannel)
            channels[channel.id] = channel

        source_guild_payload = {
            **source_guild_payload,
            "id": guild_id,
            "roles": _by_id(source_guild_payload["roles"]),
            # msgspec only passes through exact types, so the channels go in afterwards.
            "channels": {},
        }
        source_guild = structs.convert(source_guild_payload, template_models.TemplateGuild)
        payload = {
            **payload,
            "serialized_source_guild": source_guild.replace(channels=channels),
            "is_dirty": bool(payload["is_dirty"]),
        }
        return structs.convert(payload, template_models.Template)

    ###############
    # USER MODELS #
    ###############

    def _deserialize_avatar_decoration(
        self, payload: data_binding.JSONObject | None
    ) -> user_models.AvatarDecoration | None:
        if not payload:
            return None

        return structs.convert(payload, user_models.AvatarDecoration)

    @typing_extensions.override
    def deserialize_user(self, payload: data_binding.JSONObject) -> user_models.User:
        return structs.convert(payload, user_models.UserImpl)

    @typing_extensions.override
    def deserialize_my_user(self, payload: data_binding.JSONObject | msgspec.Raw) -> user_models.OwnUser:
        return structs.convert(payload, user_models.OwnUser)

    ################
    # VOICE MODELS #
    ################

    @typing_extensions.override
    def deserialize_voice_state(
        self,
        payload: data_binding.JSONObject | msgspec.Raw,
        *,
        guild_id: undefined.UndefinedOr[snowflakes.Snowflake] = undefined.UNDEFINED,
        member: undefined.UndefinedOr[guild_models.Member] = undefined.UNDEFINED,
    ) -> voice_models.VoiceState:
        # The guild ID and member passed in take precedence over the payload's. Freshly decoded, so nothing else
        # holds it yet.
        state = structs.convert(payload, _VoiceStateWire)
        if guild_id:
            msgspec.structs.force_setattr(state, "guild_id", guild_id)
        elif typing.cast("snowflakes.Snowflake | None", state.guild_id) is None:
            msg = "guild_id"
            raise KeyError(msg)

        if member is not undefined.UNDEFINED:
            msgspec.structs.force_setattr(state, "member", member)
        elif state.member is not None:
            typing.cast("_NestedMemberWire", state.member).finish(state.guild_id)

        return state

    @typing_extensions.override
    def deserialize_voice_region(self, payload: data_binding.JSONObject) -> voice_models.VoiceRegion:
        return structs.convert(payload, voice_models.VoiceRegion)

    ##################
    # WEBHOOK MODELS #
    ##################

    @typing_extensions.override
    def deserialize_incoming_webhook(self, payload: data_binding.JSONObject) -> webhook_models.IncomingWebhook:
        return structs.convert(payload, webhook_models.IncomingWebhook)

    @typing_extensions.override
    def deserialize_channel_follower_webhook(
        self, payload: data_binding.JSONObject
    ) -> webhook_models.ChannelFollowerWebhook:
        if raw_source_channel := payload.get("source_channel"):
            # The channel type isn't provided as we can safely assume it's a news channel.
            payload = {
                **payload,
                "source_channel": {"type": channel_models.ChannelType.GUILD_NEWS, **raw_source_channel},
            }

        return structs.convert(payload, webhook_models.ChannelFollowerWebhook)

    @typing_extensions.override
    def deserialize_application_webhook(self, payload: data_binding.JSONObject) -> webhook_models.ApplicationWebhook:
        return structs.convert(payload, webhook_models.ApplicationWebhook)

    @typing_extensions.override
    def deserialize_webhook(self, payload: data_binding.JSONObject) -> webhook_models.PartialWebhook:
        webhook_type = webhook_models.WebhookType(payload["type"])

        if converter := self._webhook_type_mapping.get(webhook_type):
            return converter(payload)

        _LOGGER.debug("Unrecognised webhook type %s", webhook_type)
        msg = f"Unrecognised webhook type {webhook_type}"
        raise errors.UnrecognisedEntityError(msg)

    ##################
    #  MONETIZATION  #
    ##################

    @typing_extensions.override
    def deserialize_entitlement(
        self, payload: data_binding.JSONObject | msgspec.Raw
    ) -> monetization_models.Entitlement:
        return structs.convert(payload, monetization_models.Entitlement)

    @typing_extensions.override
    def deserialize_sku(self, payload: data_binding.JSONObject) -> monetization_models.SKU:
        return structs.convert(payload, monetization_models.SKU)

    ###############
    # POLL MODELS #
    ###############

    def _deserialize_poll_media(self, payload: data_binding.JSONObject) -> poll_models.PollMedia:
        return poll_models.PollMedia(
            text=payload.get("text"), emoji=self.deserialize_emoji(payload["emoji"]) if "emoji" in payload else None
        )

    @typing_extensions.override
    def deserialize_poll(self, payload: data_binding.JSONObject) -> poll_models.Poll:
        # Poll media emojis are untagged unicode/custom emojis, so they are built here and passed in decoded.
        payload = {
            **payload,
            "question": self._deserialize_poll_media(payload["question"]),
            "answers": [
                {**answer, "poll_media": self._deserialize_poll_media(answer["poll_media"])}
                for answer in payload["answers"]
            ],
        }
        return structs.convert(payload, poll_models.Poll)

    ###################
    # AUTO-MOD MODELS #
    ###################

    def _deserialize_auto_mod_block_message(
        self, payload: data_binding.JSONObject
    ) -> auto_mod_models.AutoModBlockMessage:
        payload = {**(payload.get("metadata") or {}), "type": payload["type"]}
        return structs.convert(payload, auto_mod_models.AutoModBlockMessage)

    def _deserialize_auto_mod_block_send_alert_message(
        self, payload: data_binding.JSONObject
    ) -> auto_mod_models.AutoModSendAlertMessage:
        payload = {**payload["metadata"], "type": payload["type"]}
        return structs.convert(payload, auto_mod_models.AutoModSendAlertMessage)

    def _deserialize_auto_mod_timeout(self, payload: data_binding.JSONObject) -> auto_mod_models.AutoModTimeout:
        payload = {**payload["metadata"], "type": payload["type"]}
        return structs.convert(payload, auto_mod_models.AutoModTimeout)

    @typing_extensions.override
    def deserialize_auto_mod_action(self, payload: data_binding.JSONObject) -> auto_mod_models.PartialAutoModAction:
        action_type = auto_mod_models.AutoModActionType(payload["type"])

        if converter := self._auto_mod_action_mapping.get(action_type):
            return converter(payload)

        _LOGGER.debug("Unrecognised auto-moderation action type %s", action_type)
        unrecognized_entity_message = f"Unrecognised auto-moderation action type {action_type}"
        raise errors.UnrecognisedEntityError(unrecognized_entity_message)

    def _deserialize_auto_mod_keyword_trigger(
        self, payload: data_binding.JSONObject | None, /
    ) -> auto_mod_models.KeywordTrigger:
        assert payload is not None
        payload = {**payload, "type": auto_mod_models.AutoModTriggerType.KEYWORD}
        return structs.convert(payload, auto_mod_models.KeywordTrigger)

    def _deserialize_auto_mod_spam_trigger(self, _: data_binding.JSONObject | None, /) -> auto_mod_models.SpamTrigger:
        return auto_mod_models.SpamTrigger(type=auto_mod_models.AutoModTriggerType.SPAM)

    def _deserialize_auto_mod_keyword_preset_trigger(
        self, payload: data_binding.JSONObject | None, /
    ) -> auto_mod_models.KeywordPresetTrigger:
        assert payload is not None
        payload = {**payload, "type": auto_mod_models.AutoModTriggerType.KEYWORD_PRESET}
        return structs.convert(payload, auto_mod_models.KeywordPresetTrigger)

    def _deserialize_auto_mod_mention_spam_trigger(
        self, payload: data_binding.JSONObject | None, /
    ) -> auto_mod_models.MentionSpamTrigger:
        assert payload is not None
        payload = {**payload, "type": auto_mod_models.AutoModTriggerType.MENTION_SPAM}
        return structs.convert(payload, auto_mod_models.MentionSpamTrigger)

    def _deserialize_auto_mod_member_profile_trigger(
        self, payload: data_binding.JSONObject | None, /
    ) -> auto_mod_models.MemberProfileTrigger:
        assert payload is not None
        payload = {**payload, "type": auto_mod_models.AutoModTriggerType.MEMBER_PROFILE}
        return structs.convert(payload, auto_mod_models.MemberProfileTrigger)

    @typing_extensions.override
    def deserialize_auto_mod_rule(self, payload: data_binding.JSONObject) -> auto_mod_models.AutoModRule:
        trigger_type = auto_mod_models.AutoModTriggerType(payload["trigger_type"])
        trigger_converter = self._auto_mod_trigger_mapping.get(trigger_type)
        if not trigger_converter:
            _LOGGER.debug("Unrecognised auto-moderation trigger type %s", trigger_type)
            unrecognized_entity_message = f"Unrecognised auto-moderation trigger type {trigger_type}"
            raise errors.UnrecognisedEntityError(unrecognized_entity_message)

        return auto_mod_models.AutoModRule(
            id=snowflakes.Snowflake(payload["id"]),
            guild_id=snowflakes.Snowflake(payload["guild_id"]),
            name=payload["name"],
            creator_id=snowflakes.Snowflake(payload["creator_id"]),
            event_type=auto_mod_models.AutoModEventType(payload["event_type"]),
            trigger=trigger_converter(payload.get("trigger_metadata")),
            actions=[self.deserialize_auto_mod_action(action) for action in payload["actions"]],
            is_enabled=payload["enabled"],
            exempt_channel_ids=[snowflakes.Snowflake(id_) for id_ in payload["exempt_channels"]],
            exempt_role_ids=[snowflakes.Snowflake(id_) for id_ in payload["exempt_roles"]],
        )
