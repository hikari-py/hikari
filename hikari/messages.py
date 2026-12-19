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
"""Application and entities that are used to describe messages on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "Attachment",
    "AttachmentFlag",
    "Message",
    "MessageActivity",
    "MessageActivityType",
    "MessageFlag",
    "MessageReference",
    "MessageSearchAuthorType",
    "MessageSearchEmbedType",
    "MessageSearchHasType",
    "MessageSearchResult",
    "MessageSearchSortMode",
    "MessageSearchSortOrder",
    "MessageType",
    "PartialMessage",
    "PinnedMessage",
    "Reaction",
    "ReactionCountDetails",
    "ReactionType",
)

import datetime
import typing

import msgspec

from hikari import channels as channels_
from hikari import colors as colors_
from hikari import components as component_models
from hikari import embeds as embeds_
from hikari import emojis as emojis_
from hikari import files
from hikari import guilds
from hikari import polls as polls_
from hikari import snowflakes
from hikari import stickers as stickers_
from hikari import undefined
from hikari import urls
from hikari import users as users_
from hikari.internal import enums
from hikari.internal import routes
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import colours
    from hikari.interactions import base_interactions

    _Component: typing.TypeAlias = component_models.TopLevelComponentTypesT
    _InteractionMetadata: typing.TypeAlias = base_interactions.PartialInteractionMetadata
    _ReactionEmoji: typing.TypeAlias = emojis_.UnicodeEmoji | emojis_.CustomEmoji
else:
    # msgspec can't decode untagged or type-dispatched unions, so the entity factory builds these and passes them in.
    _Component = _InteractionMetadata = typing.Any
    _ReactionEmoji = emojis_.Emoji


@typing.final
class MessageType(int, enums.Enum):
    """The type of a message."""

    DEFAULT = 0
    """A normal message."""

    RECIPIENT_ADD = 1
    """A message to denote a new recipient in a group."""

    RECIPIENT_REMOVE = 2
    """A message to denote that a recipient left the group."""

    CALL = 3
    """A message to denote a VoIP call."""

    CHANNEL_NAME_CHANGE = 4
    """A message to denote that the name of a channel changed."""

    CHANNEL_ICON_CHANGE = 5
    """A message to denote that the icon of a channel changed."""

    CHANNEL_PINNED_MESSAGE = 6
    """A message to denote that a message was pinned."""

    GUILD_MEMBER_JOIN = 7
    """A message to denote that a member joined the guild."""

    USER_PREMIUM_GUILD_SUBSCRIPTION = 8
    """A message to denote a Nitro subscription."""

    USER_PREMIUM_GUILD_SUBSCRIPTION_TIER_1 = 9
    """A message to denote a tier 1 Nitro subscription."""

    USER_PREMIUM_GUILD_SUBSCRIPTION_TIER_2 = 10
    """A message to denote a tier 2 Nitro subscription."""

    USER_PREMIUM_GUILD_SUBSCRIPTION_TIER_3 = 11
    """A message to denote a tier 3 Nitro subscription."""

    CHANNEL_FOLLOW_ADD = 12
    """Channel follow add."""

    GUILD_DISCOVERY_DISQUALIFIED = 14
    """A message to indicate that a guild has been disqualified from discovery."""

    GUILD_DISCOVERY_REQUALIFIED = 15
    """A message to indicate that a guild has re-qualified for discovery."""

    GUILD_DISCOVERY_GRACE_PERIOD_INITIAL_WARNING = 16
    """A message to indicate that the grace period before removal from discovery has started."""

    GUILD_DISCOVERY_GRACE_PERIOD_FINAL_WARNING = 17
    """A message to indicate the final warning before removal from discovery."""

    THREAD_CREATED = 18
    """A message to denote that a thread was created."""

    REPLY = 19
    """A message that replies to another message."""

    CHAT_INPUT = 20
    """A message sent to indicate a chat input application command has been executed."""

    THREAD_STARTER_MESSAGE = 21
    """A message send when a thread starter message is added to a thread."""

    GUILD_INVITE_REMINDER = 22
    """A message sent to remind to invite people to the guild."""

    CONTEXT_MENU_COMMAND = 23
    """A message sent to indicate a context menu has been executed."""

    AUTO_MODERATION_ACTION = 24
    """A message sent to indicate an auto-moderation action has been triggered."""

    ROLE_SUBSCRIPTION_PURCHASE = 25
    """A message sent to indicate a role subscription has been purchased."""

    INTERACTION_PREMIUM_UPSELL = 26
    """A message sent when a user is upsold to a premium interaction."""

    STAGE_START = 27
    """A message to denote that a stage channel started."""

    STAGE_END = 28
    """A message to denote that a stage channel ended."""

    STAGE_SPEAKER = 29
    """"A message sent when a user starts speaking in a stage channel."""

    STAGE_TOPIC = 31
    """A message to denote that a stage channel's topic has changed."""

    GUILD_APPLICATION_PREMIUM_SUBSCRIPTION = 32
    """A message to denote a user has purchased an application premium subscription."""

    GUILD_INCIDENT_ALERT_MODE_ENABLED = 36
    """A message sent to indicate that a guild incident action has been enabled."""

    GUILD_INCIDENT_ALERT_MODE_DISABLED = 37
    """A message sent to indicate that a guild incident action has been disabled."""

    GUILD_INCIDENT_REPORT_RAID = 38
    """A message sent to indicate that a raid has been reported."""

    GUILD_INCIDENT_REPORT_FALSE_ALARM = 39
    """A message sent to indicate that the raid has been reported as a false alarm."""

    PURCHASE_NOTIFICATION = 44
    """A message to denote a user purchased a guild product."""

    POLL_RESULT = 46
    """A message sent to indicate a poll has finished."""


@typing.final
class MessageReferenceType(int, enums.Enum):
    """The type of a [`hikari.messages.MessageReference`][]."""

    DEFAULT = 0
    """Indicates a replied to message."""

    FORWARD = 1
    """Indicates a forwarded message."""


@typing.final
class MessageFlag(enums.Flag):
    """Additional flags for message options."""

    NONE = 0
    """None."""

    CROSSPOSTED = 1 << 0
    """This message has been published to subscribed channels via channel following."""

    IS_CROSSPOST = 1 << 1
    """This message originated from a message in another channel via channel following."""

    SUPPRESS_EMBEDS = 1 << 2
    """Any embeds on this message should be omitted when serializing the message."""

    SOURCE_MESSAGE_DELETED = 1 << 3
    """The message this crosspost originated from was deleted via channel following."""

    URGENT = 1 << 4
    """This message came from the urgent message system."""

    HAS_THREAD = 1 << 5
    """This message has an associated thread with the same ID."""

    EPHEMERAL = 1 << 6
    """This message is only visible to the user that invoked the interaction."""

    LOADING = 1 << 7
    """This message symbolizes that the interaction is 'thinking'."""

    FAILED_TO_MENTION_SOME_ROLES_IN_THREAD = 1 << 8
    """This message failed to mention some roles and add their mentions to the thread."""

    SUPPRESS_NOTIFICATIONS = 1 << 12
    """This message will not trigger push and desktop notifications."""

    IS_VOICE_MESSAGE = 1 << 13
    """This message is a voice message."""

    HAS_SNAPSHOT = 1 << 14
    """This message has a snapshot (via Message Forwarding)."""

    IS_COMPONENTS_V2 = 1 << 15
    """This message uses the new components system."""


@typing.final
class MessageActivityType(int, enums.Enum):
    """The type of a rich presence message activity."""

    NONE = 0
    """No activity."""

    JOIN = 1
    """Join an activity."""

    SPECTATE = 2
    """Spectating something."""

    LISTEN = 3
    """Listening to something."""

    JOIN_REQUEST = 5
    """Request to join an activity."""

    STREAM_REQUEST = 6
    """Request to stream an activity."""


@typing.final
class AttachmentFlag(enums.Flag):
    """Additional flags for attachments."""

    NONE = 0
    """None."""

    IS_CLIP = 1 << 0
    """This attachment is a clip from a stream."""

    IS_THUMBNAIL = 1 << 1
    """This attachment is the thumbnail of a thread in a media channel."""

    IS_REMIX = 1 << 2
    """This attachment has been edited using the remix feature on mobile."""

    IS_SPOILER = 1 << 3
    """This attachment was marked as a spoiler and is blurred until clicked."""

    CONTAINS_EXPLICIT_CONTENT = 1 << 4
    """This attachment was flagged as explicit by Discord's content scanning."""

    IS_ANIMATED = 1 << 5
    """This attachment is an animated image."""

    CONTAINS_GORE_CONTENT = 1 << 6
    """This attachment was flagged as gore by Discord's content scanning."""

    CONTAINS_SELF_HARM_CONTENT = 1 << 7
    """This attachment was flagged as self-harm by Discord's content scanning."""


class Attachment(snowflakes.Unique, structs.Model, files.WebResource, kw_only=True):
    """Represents a file attached to a message.

    You can use this object in the same way as a [`hikari.files.WebResource`][],
    by passing it as an attached file when creating a message, etc.

    It can also be used when editing a message to keep a previous attachment.
    """

    __repr_fields__ = ("id", "url", "filename", "title", "description", "media_type", "size", "is_ephemeral")

    id: snowflakes.Snowflake
    """The ID of this entity."""

    url: str
    """The source URL of file."""

    filename: str
    """The filename of the file."""

    title: str | None = None
    """The title of the file.

    This will be the original filename of the attachment if it contained
    non-unicode characters.
    """

    description: str | None = None
    """The description of the file."""

    media_type: str | None = msgspec.field(default=None, name="content_type")
    """The media type of the file."""

    size: int
    """The size of the file in bytes."""

    proxy_url: str
    """The proxied URL of file."""

    height: int | None = None
    """The height of the image (if the file is an image)."""

    width: int | None = None
    """The width of the image (if the file is an image)."""

    is_ephemeral: bool = msgspec.field(default=False, name="ephemeral")
    """Whether this attachment is ephemeral.

    This is a part of the ephemeral message response interactions feature
    and indicates that the attachment will be removed after a set period of
    time (but will exist as long as their relevant message exists).
    """

    duration: float | None = msgspec.field(default=None, name="duration_secs")
    """The duration (in seconds) of the voice message."""

    waveform: str | None = None
    """A base64 encoded representation of the sampled waveform for the voice message."""

    placeholder: str | None = None
    """A thumbhash placeholder of the attachment, if it is an image or video."""

    placeholder_version: int | None = None
    """The version of the placeholder, if present."""

    flags: AttachmentFlag = AttachmentFlag.NONE
    """The flags of this attachment.

    Content scanning can finish after the message was sent, so the
    `CONTAINS_*` flags may only show up in a later message update.
    """

    @typing_extensions.override
    def __str__(self) -> str:
        return self.filename


@typing.final
class ReactionType(int, enums.Enum):
    """The type of a reaction."""

    NORMAL = 0
    """A normal reaction."""

    BURST = 1
    """A super (burst) reaction."""


class ReactionCountDetails(structs.Model, kw_only=True):
    """A breakdown of a reaction's count per reaction type."""

    burst: int
    """The number of super reactions."""

    normal: int
    """The number of normal reactions."""


class Reaction(structs.Model, kw_only=True):
    """Represents a reaction in a message."""

    __repr_fields__ = ("count", "emoji")

    count: int
    """The total number of times the emoji has been used to react, including super reactions."""

    count_details: ReactionCountDetails
    """A breakdown of the reaction count per reaction type."""

    emoji: _ReactionEmoji
    """The emoji used to react."""

    is_me: bool
    """Whether the current user reacted using this emoji."""

    is_me_burst: bool = False
    """Whether the current user super-reacted using this emoji."""

    burst_colors: typing.Sequence[colors_.Color] = msgspec.field(default=[])
    """The colours used for the super reaction animation, empty if this reaction has no super reactions."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.emoji == other.emoji

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.emoji)

    @property
    def burst_colours(self) -> typing.Sequence[colours.Colour]:
        """Alias for the `burst_colors` field."""
        return self.burst_colors

    @typing_extensions.override
    def __str__(self) -> str:
        return str(self.emoji)


class MessageActivity(structs.Model, kw_only=True):
    """Represents the activity of a rich presence-enabled message."""

    type: MessageActivityType
    """The type of message activity."""

    party_id: str | None = None
    """The party ID of the message activity."""


class MessageReference(structs.Model, kw_only=True):
    """Represents information about a referenced message.

    This will be included in crossposted messages, channel follow add
    message, pin add messages and replies.
    """

    __repr_fields__ = ("id", "channel_id", "guild_id")

    type: MessageReferenceType = MessageReferenceType.DEFAULT
    """The type of the reference."""

    id: snowflakes.Snowflake | None = msgspec.field(default=None, name="message_id")
    """The ID of the original message.

    This will be [`None`][] for channel follow add messages. This may
    point to a deleted message.
    """

    channel_id: snowflakes.Snowflake
    """The ID of the channel that the original message originated from."""

    guild_id: snowflakes.Snowflake | None = None
    """The ID of the guild that the message originated from.

    This will be [`None`][] when the original message is not from
    a guild.
    """

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id and self.channel_id == other.channel_id and self.guild_id == other.guild_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.id, self.channel_id, self.guild_id))

    @property
    def message_link(self) -> str | None:
        """Generate a jump link to the referenced message.

        This will be [`None`][] for channel follow add messages. This may
        point to a deleted message.
        """
        if self.id is None:
            return None

        guild_id_str = "@me" if self.guild_id is None else self.guild_id
        return f"{urls.BASE_URL}/channels/{guild_id_str}/{self.channel_id}/{self.id}"

    @property
    def channel_link(self) -> str:
        """Generate a jump link to the channel the referenced message was sent in.

        This will always be a valid link.
        """
        guild_id_str = "@me" if self.guild_id is None else self.guild_id
        return f"{urls.BASE_URL}/channels/{guild_id_str}/{self.channel_id}"


class MessageApplication(guilds.PartialApplication, kw_only=True):
    """The representation of an application used in messages."""

    cover_image_hash: str | None = msgspec.field(default=None, name="cover_image")
    """The CDN's hash of this application's default rich presence invite cover image."""

    def make_cover_image_url(
        self,
        *,
        file_format: typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AVIF"] = "PNG",
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        """Generate the rich presence cover image URL for this application, if set.

        If no cover image is set, this returns [`None`][].

        Parameters
        ----------
        file_format
            The format to use for this URL.

            Supports `PNG`, `JPEG`, `JPG`, `WEBP`, and `AVIF`.

            If not specified, the format will be `PNG`.
        size
            The size to set for the URL;
            Can be any power of two between `16` and `4096`;
        lossless
            Whether to return a lossless or compressed WEBP image;
            This is ignored if `file_format` is not `WEBP`.

        Returns
        -------
        typing.Optional[hikari.files.URL]
            The URL, or [`None`][] if no cover image exists.

        Raises
        ------
        TypeError
            If an invalid format is passed for `file_format`.
        ValueError
            If `size` is specified but is not a power of two or not between 16 and 4096.
        """
        if self.cover_image_hash is None:
            return None

        return routes.CDN_APPLICATION_COVER.compile_to_file(
            urls.CDN_URL,
            application_id=self.id,
            hash=self.cover_image_hash,
            size=size,
            file_format=file_format,
            lossless=lossless,
        )


class MessageSnapshot(structs.Model, kw_only=True, eq=False):
    """A snapshot of a forwarded message."""

    __repr_fields__ = ()

    type: MessageType
    """The message type."""

    content: str | None = None
    """The content of the message."""

    embeds: typing.Sequence[embeds_.Embed] = msgspec.field(default=[])
    """The message embeds."""

    attachments: typing.Sequence[Attachment] = msgspec.field(default=[])
    """The message attachments."""

    timestamp: undefined.UndefinedOr[datetime.datetime] = undefined.UNDEFINED
    """The timestamp that the message was sent at."""

    edited_timestamp: datetime.datetime | None = None
    """The timestamp that the message was last edited at."""

    flags: undefined.UndefinedOr[MessageFlag] = undefined.UNDEFINED
    """The message flags."""

    stickers: typing.Sequence[stickers_.PartialSticker] = msgspec.field(default=[], name="sticker_items")
    """The stickers sent with this message."""

    user_mentions: typing.Mapping[snowflakes.Snowflake, users_.UserImpl] = msgspec.field(default={}, name="mentions")
    """Users who were notified by their mention in the message."""

    role_mention_ids: typing.Sequence[snowflakes.Snowflake] = msgspec.field(default=[], name="mention_roles")
    """IDs of roles that were notified by their mention in the message."""

    components: typing.Sequence[_Component] = msgspec.field(default=[])
    """Sequence of the components attached to this message."""

    @property
    def user_mentions_ids(self) -> typing.Sequence[snowflakes.Snowflake] | None:
        """Ids of the users who were notified by their mention in the message."""
        return list(self.user_mentions.keys())


class PinnedMessage(structs.Model, kw_only=True, eq=False):
    """The representation of a pinned message object."""

    __repr_fields__ = ()

    pinned_at: datetime.datetime
    """The time at which the message was pinned at."""

    message: Message
    """The pinned message."""


class PartialMessage(snowflakes.Unique, structs.Model, kw_only=True):
    """A message representation containing partially populated information.

    This contains arbitrary fields that may be updated in a
    [`hikari.events.message_events.MessageUpdateEvent`][], but for all other purposes should be treated as
    being optionally specified.

    !!! warning
        All fields on this model except `id` and `channel_id` may be set to
        [`hikari.undefined.UNDEFINED`][] if we have not received information
        about their state from Discord alongside field nullability.
    """

    __repr_fields__: typing.ClassVar[tuple[str, ...]] = ("id", "channel_id", "guild_id", "author")

    id: snowflakes.Snowflake
    """The ID of this entity."""

    channel_id: snowflakes.Snowflake
    """The ID of the channel that the message was sent in."""

    guild_id: snowflakes.Snowflake | None = None
    """The ID of the guild that the message was sent in or [`None`][] for messages out of guilds.

    !!! warning
        This will also be [`None`][] for messages received from the REST API.
        This is a Discord limitation as stated here <https://github.com/discord/discord-api-docs/issues/912>
    """

    author: undefined.UndefinedOr[users_.UserImpl] = undefined.UNDEFINED
    """The author of this message.

    This will also be [`hikari.undefined.UNDEFINED`][] in some cases such as when Discord
    updates a message with an embed URL preview or in messages fetched from the REST API.
    """

    actor: undefined.UndefinedNoneOr[users_.UserImpl] = undefined.UNDEFINED
    """The user who triggered this message if not the author, if applicable.

    For example, this will be the user who added the bot for a bot join message.
    """

    member: undefined.UndefinedNoneOr[guilds.Member] = undefined.UNDEFINED
    """The member for the author who created the message.

    If the message is not in a guild, this will be [`None`][].

    This will also be [`hikari.undefined.UNDEFINED`][] in some cases such as when Discord
    updates a message with an embed URL preview.

    !!! warning
        This will also be [`None`][] for messages received from the REST API.
        This is a Discord limitation as stated here <https://github.com/discord/discord-api-docs/issues/912>
    """

    content: undefined.UndefinedNoneOr[str] = undefined.UNDEFINED
    """The content of the message."""

    timestamp: undefined.UndefinedOr[datetime.datetime] = undefined.UNDEFINED
    """The timestamp that the message was sent at."""

    edited_timestamp: undefined.UndefinedNoneOr[datetime.datetime] = undefined.UNDEFINED
    """The timestamp that the message was last edited at.

    Will be [None] if the message wasn't ever edited, or [`hikari.undefined.UNDEFINED`][]
    if the info is not available.
    """

    is_tts: undefined.UndefinedOr[bool] = msgspec.field(default=undefined.UNDEFINED, name="tts")
    """Whether the message is a TTS message."""

    user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, users_.UserImpl]] = msgspec.field(
        default=undefined.UNDEFINED, name="mentions"
    )
    """Users who were notified by their mention in the message.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    role_mention_ids: undefined.UndefinedOr[typing.Sequence[snowflakes.Snowflake]] = msgspec.field(
        default=undefined.UNDEFINED, name="mention_roles"
    )
    """IDs of roles that were notified by their mention in the message.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]] = (
        msgspec.field(default=undefined.UNDEFINED, name="mention_channels")
    )
    """Channel mentions that reference channels in the target crosspost's guild.

    If the message is not crossposted, this will always be empty.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    mentions_everyone: undefined.UndefinedOr[bool] = msgspec.field(default=undefined.UNDEFINED, name="mention_everyone")
    """Whether the message notifies using `@everyone` or `@here`.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    attachments: undefined.UndefinedOr[typing.Sequence[Attachment]] = undefined.UNDEFINED
    """The message attachments."""

    embeds: undefined.UndefinedOr[typing.Sequence[embeds_.Embed]] = undefined.UNDEFINED
    """The message embeds."""

    poll: undefined.UndefinedNoneOr[polls_.Poll] = undefined.UNDEFINED
    """The message poll."""

    reactions: undefined.UndefinedOr[typing.Sequence[Reaction]] = undefined.UNDEFINED
    """The message reactions."""

    is_pinned: undefined.UndefinedOr[bool] = msgspec.field(default=undefined.UNDEFINED, name="pinned")
    """Whether the message is pinned."""

    webhook_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED
    """If the message was generated by a webhook, the webhook's ID."""

    type: undefined.UndefinedOr[MessageType] = undefined.UNDEFINED
    """The message type."""

    activity: undefined.UndefinedNoneOr[MessageActivity] = undefined.UNDEFINED
    """The message activity.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    application: undefined.UndefinedNoneOr[MessageApplication] = undefined.UNDEFINED
    """The message application.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    message_reference: undefined.UndefinedNoneOr[MessageReference] = undefined.UNDEFINED
    """The message reference data."""

    flags: undefined.UndefinedOr[MessageFlag] = undefined.UNDEFINED
    """The message flags."""

    stickers: undefined.UndefinedOr[typing.Sequence[stickers_.PartialSticker]] = msgspec.field(
        default=undefined.UNDEFINED, name="sticker_items"
    )
    """The stickers sent with this message."""

    nonce: undefined.UndefinedNoneOr[str | int] = undefined.UNDEFINED
    """The message nonce.

    This is a string used for validating a message was sent.
    """

    referenced_message: undefined.UndefinedNoneOr[PartialMessage] = undefined.UNDEFINED
    """The message that was replied to.

    If `type` is [`hikari.messages.MessageType.REPLY`][] and [`hikari.undefined.UNDEFINED`][], Discord's
    backend didn't attempt to fetch the message, so the status is unknown. If
    `type` is [`hikari.messages.MessageType.REPLY`][] and [`None`][], the message was deleted.
    """

    message_snapshots: typing.Sequence[MessageSnapshot] = msgspec.field(default=[])
    """The partial message snapshot associated with the message_reference"""

    application_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED
    """ID of the application this message was sent by.

    !!! note
        This will only be provided for interaction messages.
    """

    components: undefined.UndefinedOr[typing.Sequence[_Component]] = undefined.UNDEFINED
    """Sequence of the components attached to this message."""

    interaction_metadata: _InteractionMetadata | None = None
    """Sent if the message is sent as a result of an interaction."""

    # Decoding slot for the legacy `stickers` key, always None afterwards. Discord never sends this key.
    _legacy_stickers: None = msgspec.field(default=None, name="__hikari_legacy_stickers__")

    @property
    def channel_mention_ids(self) -> undefined.UndefinedOr[typing.Sequence[snowflakes.Snowflake]]:
        """Ids of channels that reference channels in the target crosspost's guild.

        If the message is not crossposted, this will always be empty.

        !!! warning
            If the contents have not mutated and this is a message update event,
            some fields that are not affected may be empty instead.

            This is a Discord limitation.
        """
        if self.channel_mentions is undefined.UNDEFINED:
            return undefined.UNDEFINED

        return list(self.channel_mentions.keys())

    @property
    def user_mentions_ids(self) -> undefined.UndefinedOr[typing.Sequence[snowflakes.Snowflake]]:
        """Ids of the users who were notified by their mention in the message.

        !!! warning
            If the contents have not mutated and this is a message update event,
            some fields that are not affected may be empty instead.

            This is a Discord limitation.
        """
        if self.user_mentions is undefined.UNDEFINED:
            return undefined.UNDEFINED

        return list(self.user_mentions.keys())

    def make_link(self, guild: snowflakes.SnowflakeishOr[guilds.PartialGuild] | None) -> str:
        """Generate a jump link to this message.

        Parameters
        ----------
        guild
            Object or ID of the guild this message is in or [`None`][]
            to generate a DM message link.

            This parameter is necessary since [`hikari.messages.PartialMessage.guild_id`][]
            isn't returned by the REST API regardless of whether the message
            is in a DM or not.

        Returns
        -------
        str
            The jump link to the message.
        """
        guild_id_str = "@me" if guild is None else str(int(guild))
        return f"{urls.BASE_URL}/channels/{guild_id_str}/{self.channel_id}/{self.id}"


class Message(PartialMessage, kw_only=True):
    """Represents a message with all known details."""

    __repr_fields__ = ("id", "channel_id", "guild_id", "author", "flags")

    author: users_.UserImpl  # pyright: ignore[reportGeneralTypeIssues]
    """The author of this message."""

    actor: users_.UserImpl | None = None
    """The user who triggered this message if not the author, if applicable.

    For example, this will be the user who added the bot for a bot join message.
    """

    member: guilds.Member | None = None
    """The member properties for the message's author."""

    channel_type: channels_.ChannelType | None = None
    """The type of the channel the message was sent in.

    This is only provided for messages received over the gateway's message
    create event and will be [`None`][] otherwise.
    """

    content: str | None  # pyright: ignore[reportGeneralTypeIssues]
    """The content of the message."""

    timestamp: datetime.datetime  # pyright: ignore[reportGeneralTypeIssues]
    """The timestamp that the message was sent at."""

    edited_timestamp: datetime.datetime | None  # pyright: ignore[reportGeneralTypeIssues]
    """The timestamp that the message was last edited at.

    Will be [`None`][] if it wasn't ever edited.
    """

    is_tts: bool = msgspec.field(name="tts")
    """Whether the message is a TTS message."""

    user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, users_.UserImpl]] = msgspec.field(
        default={}, name="mentions"
    )
    """Users who were notified by their mention in the message."""

    role_mention_ids: undefined.UndefinedOr[typing.Sequence[snowflakes.Snowflake]] = msgspec.field(
        default=[], name="mention_roles"
    )
    """IDs of roles that were notified by their mention in the message."""

    channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]] = (
        msgspec.field(default={}, name="mention_channels")
    )
    """Channel mentions that reference channels in the target crosspost's guild.

    If the message is not crossposted, this will always be empty.
    """

    mentions_everyone: undefined.UndefinedOr[bool] = msgspec.field(default=False, name="mention_everyone")
    """Whether the message notifies using `@everyone` or `@here`."""

    attachments: typing.Sequence[Attachment]  # pyright: ignore[reportGeneralTypeIssues]
    """The message attachments."""

    embeds: typing.Sequence[embeds_.Embed]  # pyright: ignore[reportGeneralTypeIssues]
    """The message embeds."""

    poll: polls_.Poll | None = None
    """The message poll."""

    reactions: typing.Sequence[Reaction] = msgspec.field(default=[])
    """The message reactions."""

    is_pinned: bool = msgspec.field(name="pinned")
    """Whether the message is pinned."""

    webhook_id: snowflakes.Snowflake | None = None
    """If the message was generated by a webhook, the webhook's id."""

    type: MessageType  # pyright: ignore[reportGeneralTypeIssues]
    """The message type."""

    activity: MessageActivity | None = None
    """The message activity.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    application: MessageApplication | None = None
    """The message application.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    message_reference: MessageReference | None = None
    """The message reference data."""

    flags: MessageFlag  # pyright: ignore[reportGeneralTypeIssues]
    """The message flags."""

    stickers: typing.Sequence[stickers_.PartialSticker] = msgspec.field(default=[], name="sticker_items")
    """The stickers sent with this message."""

    nonce: str | int | None = None
    """The message nonce. This is a string used for validating a message was sent."""

    referenced_message: PartialMessage | None = None
    """The message that was replied to.

    If `type` is [`hikari.messages.MessageType.REPLY`][] and [`None`][], the message was deleted.
    """

    message_snapshots: typing.Sequence[MessageSnapshot] = msgspec.field(default=[])
    """The partial message snapshot associated with the message_reference."""

    application_id: snowflakes.Snowflake | None = None
    """ID of the application this message was sent by.

    !!! note
        This will only be provided for interaction messages.
    """

    components: typing.Sequence[_Component] = msgspec.field(default=[])
    """Sequence of the components attached to this message."""

    thread: channels_.GuildThreadChannel | None = None
    """The thread that was started from this message.

    Will be [`None`][] if the message was not used to start a thread.
    """


@typing.final
class MessageSearchAuthorType(str, enums.Enum):
    """The type of message author to filter a message search by.

    The negated variants exclude messages matching the author type instead.
    """

    USER = "user"
    """Match messages sent by user accounts."""

    BOT = "bot"
    """Match messages sent by bot accounts."""

    WEBHOOK = "webhook"
    """Match messages sent by webhooks."""

    NOT_USER = "-user"
    """Exclude messages sent by user accounts."""

    NOT_BOT = "-bot"
    """Exclude messages sent by bot accounts."""

    NOT_WEBHOOK = "-webhook"
    """Exclude messages sent by webhooks."""


@typing.final
class MessageSearchHasType(str, enums.Enum):
    """The type of content to filter a message search by.

    The negated variants exclude messages matching the content type instead.
    """

    IMAGE = "image"
    """Match messages that have an image."""

    SOUND = "sound"
    """Match messages that have a sound attachment."""

    VIDEO = "video"
    """Match messages that have a video."""

    FILE = "file"
    """Match messages that have an attachment."""

    STICKER = "sticker"
    """Match messages that have a sent sticker."""

    EMBED = "embed"
    """Match messages that have an embed."""

    LINK = "link"
    """Match messages that have a link."""

    POLL = "poll"
    """Match messages that have a poll."""

    SNAPSHOT = "snapshot"
    """Match messages that have a forwarded message."""

    NOT_IMAGE = "-image"
    """Exclude messages that have an image."""

    NOT_SOUND = "-sound"
    """Exclude messages that have a sound attachment."""

    NOT_VIDEO = "-video"
    """Exclude messages that have a video."""

    NOT_FILE = "-file"
    """Exclude messages that have an attachment."""

    NOT_STICKER = "-sticker"
    """Exclude messages that have a sent sticker."""

    NOT_EMBED = "-embed"
    """Exclude messages that have an embed."""

    NOT_LINK = "-link"
    """Exclude messages that have a link."""

    NOT_POLL = "-poll"
    """Exclude messages that have a poll."""

    NOT_SNAPSHOT = "-snapshot"
    """Exclude messages that have a forwarded message."""


@typing.final
class MessageSearchEmbedType(str, enums.Enum):
    """The type of embed to filter a message search by.

    These do not correspond 1:1 to actual embed types and encompass a wider
    range of actual types.
    """

    IMAGE = "image"
    """Match messages that have an image embed."""

    VIDEO = "video"
    """Match messages that have a video embed."""

    GIF = "gif"
    """Match messages that have a gifv embed.

    !!! note
        Messages sent before February 24, 2026 may not be properly indexed
        under this embed type.
    """

    SOUND = "sound"
    """Match messages that have a sound embed."""

    ARTICLE = "article"
    """Match messages that have an article embed."""


@typing.final
class MessageSearchSortMode(str, enums.Enum):
    """The sorting algorithm to use for a message search."""

    TIMESTAMP = "timestamp"
    """Sort by the message creation time. This is the default."""

    RELEVANCE = "relevance"
    """Sort by the relevance of the message to the search query."""


@typing.final
class MessageSearchSortOrder(str, enums.Enum):
    """The direction to sort the messages of a message search in.

    The sort order is not respected when sorting by
    [`hikari.messages.MessageSearchSortMode.RELEVANCE`][].
    """

    ASCENDING = "asc"
    """Sort the messages in ascending order."""

    DESCENDING = "desc"
    """Sort the messages in descending order. This is the default."""


class MessageSearchResult(structs.Model, kw_only=True):
    """The result of a guild message search."""

    __repr_fields__ = ("doing_deep_historical_index", "total_results")

    doing_deep_historical_index: bool
    """Whether the guild is undergoing a deep historical indexing operation."""

    documents_indexed: int | None = None
    """The number of documents indexed during the current index operation.

    This will be [`None`][] if no index operation is ongoing.
    """

    total_results: int
    """The total number of results that match the query.

    !!! note
        When messages are actively being created or deleted, this may
        not be accurate.
    """

    messages: typing.Sequence[Message]
    """The messages that match the query.

    !!! note
        Due to speed optimizations, this may contain slightly fewer messages
        than requested. Do not rely on its length to paginate the results;
        use the requested offset and
        [`hikari.messages.MessageSearchResult.total_results`][] instead.

    !!! note
        Discord omits the reaction data from search results, so
        [`hikari.messages.Message.reactions`][] will always be empty for
        these messages. Fetch the message individually if the reactions
        are needed.
    """

    threads: typing.Sequence[channels_.GuildThreadChannel] = msgspec.field(default=[])
    """The threads that contain the returned messages."""

    members: typing.Sequence[channels_.ThreadMember] = msgspec.field(default=[])
    """A thread member object for each returned thread the current user has joined."""
