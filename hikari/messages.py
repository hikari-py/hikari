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
    "BaseThemeType",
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
    "SharedClientTheme",
)

import typing

import attrs

from hikari import components as component_models
from hikari import files
from hikari import guilds
from hikari import snowflakes
from hikari import traits
from hikari import undefined
from hikari import urls
from hikari.internal import attrs_extensions
from hikari.internal import enums
from hikari.internal import routes
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    import datetime

    from hikari import channels as channels_
    from hikari import colors as colors_
    from hikari import colours
    from hikari import embeds as embeds_
    from hikari import emojis as emojis_
    from hikari import polls as polls_
    from hikari import stickers as stickers_
    from hikari import users as users_
    from hikari.api import special_endpoints
    from hikari.interactions import base_interactions

_T = typing.TypeVar("_T")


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


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class Attachment(snowflakes.Unique, files.WebResource):
    """Represents a file attached to a message.

    You can use this object in the same way as a [`hikari.files.WebResource`][],
    by passing it as an attached file when creating a message, etc.

    It can also be used when editing a message to keep a previous attachment.
    """

    id: snowflakes.Snowflake = attrs.field(hash=True, repr=True)
    """The ID of this entity."""

    url: str = attrs.field(hash=False, eq=False, repr=True)
    """The source URL of file."""

    filename: str = attrs.field(hash=False, eq=False, repr=True)
    """The filename of the file."""

    title: str | None = attrs.field(hash=False, eq=False, repr=True)
    """The title of the file.

    This will be the original filename of the attachment if it contained
    non-unicode characters.
    """

    description: str | None = attrs.field(hash=False, eq=False, repr=True)
    """The description of the file."""

    media_type: str | None = attrs.field(hash=False, eq=False, repr=True)
    """The media type of the file."""

    size: int = attrs.field(hash=False, eq=False, repr=True)
    """The size of the file in bytes."""

    proxy_url: str = attrs.field(hash=False, eq=False, repr=False)
    """The proxied URL of file."""

    height: int | None = attrs.field(hash=False, eq=False, repr=False)
    """The height of the image (if the file is an image)."""

    width: int | None = attrs.field(hash=False, eq=False, repr=False)
    """The width of the image (if the file is an image)."""

    is_ephemeral: bool = attrs.field(hash=False, eq=False, repr=True)
    """Whether this attachment is ephemeral.

    This is a part of the ephemeral message response interactions feature
    and indicates that the attachment will be removed after a set period of
    time (but will exist as long as their relevant message exists).
    """

    duration: float | None = attrs.field(hash=False, eq=False, repr=False)
    """The duration (in seconds) of the voice message."""

    waveform: str | None = attrs.field(hash=False, eq=False, repr=False)
    """A base64 encoded representation of the sampled waveform for the voice message."""

    placeholder: str | None = attrs.field(hash=False, eq=False, repr=False)
    """A thumbhash placeholder of the attachment, if it is an image or video."""

    placeholder_version: int | None = attrs.field(hash=False, eq=False, repr=False)
    """The version of the placeholder, if present."""

    flags: AttachmentFlag = attrs.field(hash=False, eq=False, repr=False)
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


@attrs_extensions.with_copy
@attrs.define(kw_only=True, weakref_slot=False)
class ReactionCountDetails:
    """A breakdown of a reaction's count per reaction type."""

    burst: int = attrs.field(repr=True)
    """The number of super reactions."""

    normal: int = attrs.field(repr=True)
    """The number of normal reactions."""


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class Reaction:
    """Represents a reaction in a message."""

    count: int = attrs.field(eq=False, hash=False, repr=True)
    """The total number of times the emoji has been used to react, including super reactions."""

    count_details: ReactionCountDetails = attrs.field(eq=False, hash=False, repr=False)
    """A breakdown of the reaction count per reaction type."""

    emoji: emojis_.UnicodeEmoji | emojis_.CustomEmoji = attrs.field(hash=True, repr=True)
    """The emoji used to react."""

    is_me: bool = attrs.field(eq=False, hash=False, repr=False)
    """Whether the current user reacted using this emoji."""

    is_me_burst: bool = attrs.field(eq=False, hash=False, repr=False)
    """Whether the current user super-reacted using this emoji."""

    burst_colors: typing.Sequence[colors_.Color] = attrs.field(eq=False, hash=False, repr=False)
    """The colours used for the super reaction animation, empty if this reaction has no super reactions."""

    @property
    def burst_colours(self) -> typing.Sequence[colours.Colour]:
        """Alias for the `burst_colors` field."""
        return self.burst_colors

    @typing_extensions.override
    def __str__(self) -> str:
        return str(self.emoji)


@attrs_extensions.with_copy
@attrs.define(kw_only=True, weakref_slot=False)
class MessageActivity:
    """Represents the activity of a rich presence-enabled message."""

    type: MessageActivityType | int = attrs.field(repr=True)
    """The type of message activity."""

    party_id: str | None = attrs.field(repr=True)
    """The party ID of the message activity."""


@typing.final
class BaseThemeType(int, enums.Enum):
    """The mode of a shared client theme."""

    UNSET = 0
    """No mode set, which is equivalent to [`hikari.messages.BaseThemeType.DARK`][]."""

    DARK = 1
    """The dark mode."""

    LIGHT = 2
    """The light mode."""

    DARKER = 3
    """The darker mode."""

    MIDNIGHT = 4
    """The midnight mode."""


@attrs_extensions.with_copy
@attrs.define(kw_only=True, weakref_slot=False)
class SharedClientTheme:
    """Represents a custom client theme shared through a message."""

    colors: typing.Sequence[colors_.Color] = attrs.field(repr=True)
    """The colors of the theme, up to 5."""

    gradient_angle: int = attrs.field(repr=True)
    """The direction of the theme's colors in degrees, up to 360."""

    base_mix: int = attrs.field(repr=True)
    """The intensity of the theme's colors, up to 100."""

    base_theme: BaseThemeType | int | None = attrs.field(default=None, repr=True)
    """The mode of the theme, if set."""


@attrs_extensions.with_copy
@attrs.define(kw_only=True, weakref_slot=False)
class MessageReference:
    """Represents information about a referenced message.

    This will be included in crossposted messages, channel follow add
    message, pin add messages and replies.
    """

    app: traits.RESTAware = attrs.field(
        repr=False, eq=False, hash=False, metadata={attrs_extensions.SKIP_DEEP_COPY: True}
    )
    """Client application that models may use for procedures."""

    type: MessageReferenceType | int = attrs.field(
        hash=False, eq=False, repr=False, default=MessageReferenceType.DEFAULT
    )
    """The type of the reference."""

    id: snowflakes.Snowflake | None = attrs.field(repr=True)
    """The ID of the original message.

    This will be [`None`][] for channel follow add messages. This may
    point to a deleted message.
    """

    channel_id: snowflakes.Snowflake = attrs.field(repr=True)
    """The ID of the channel that the original message originated from."""

    guild_id: snowflakes.Snowflake | None = attrs.field(repr=True)
    """The ID of the guild that the message originated from.

    This will be [`None`][] when the original message is not from
    a guild.
    """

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


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class MessageApplication(guilds.PartialApplication):
    """The representation of an application used in messages."""

    cover_image_hash: str | None = attrs.field(eq=False, hash=False, repr=False)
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


def _map_cache_maybe_discover(
    ids: typing.Iterable[snowflakes.Snowflake], cache_call: typing.Callable[[snowflakes.Snowflake], _T | None]
) -> dict[snowflakes.Snowflake, _T]:
    results: dict[snowflakes.Snowflake, _T] = {}
    for id_ in ids:
        obj = cache_call(id_)
        if obj is not None:
            results[id_] = obj
    return results


@attrs_extensions.with_copy
@attrs.define(kw_only=True, repr=True, eq=False, weakref_slot=False)
class MessageSnapshot:
    type: MessageType | int = attrs.field(hash=False, eq=False, repr=False)
    """The message type."""

    content: str | None = attrs.field(hash=False, eq=False, repr=False)
    """The content of the message."""

    embeds: typing.Sequence[embeds_.Embed] = attrs.field(hash=False, eq=False, repr=False)
    """The message embeds."""

    attachments: typing.Sequence[Attachment] = attrs.field(hash=False, eq=False, repr=False)
    """The message attachments."""

    timestamp: undefined.UndefinedOr[datetime.datetime] = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was sent at."""

    edited_timestamp: datetime.datetime | None = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was last edited at."""

    flags: undefined.UndefinedOr[MessageFlag] = attrs.field(hash=False, eq=False, repr=False)
    """The message flags."""

    stickers: typing.Sequence[stickers_.PartialSticker] = attrs.field(hash=False, eq=False, repr=False)
    """The stickers sent with this message."""

    user_mentions: typing.Mapping[snowflakes.Snowflake, users_.User] = attrs.field(hash=False, eq=False, repr=False)
    """Users who were notified by their mention in the message."""

    role_mention_ids: typing.Sequence[snowflakes.Snowflake] = attrs.field(hash=False, eq=False, repr=False)
    """IDs of roles that were notified by their mention in the message."""

    components: typing.Sequence[component_models.TopLevelComponentTypesT] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """Sequence of the components attached to this message."""

    @property
    def user_mentions_ids(self) -> typing.Sequence[snowflakes.Snowflake] | None:
        """Ids of the users who were notified by their mention in the message."""
        return list(self.user_mentions.keys())


@attrs_extensions.with_copy
@attrs.define(kw_only=True, repr=True, eq=False, weakref_slot=False)
class PinnedMessage:
    """The representation of a pinned message object."""

    pinned_at: datetime.datetime = attrs.field(hash=False, eq=False, repr=False)
    """The time at which the message was pinned at."""

    message: Message = attrs.field(hash=False, eq=False, repr=False)
    """The pinned message."""


@attrs_extensions.with_copy
@attrs.define(kw_only=True, repr=True, eq=False, weakref_slot=False)
class PartialMessage(snowflakes.Unique):
    """A message representation containing partially populated information.

    This contains arbitrary fields that may be updated in a
    [`hikari.events.message_events.MessageUpdateEvent`][], but for all other purposes should be treated as
    being optionally specified.

    !!! warning
        All fields on this model except `id` and `channel_id` may be set to
        [`hikari.undefined.UNDEFINED`][] if we have not received information
        about their state from Discord alongside field nullability.
    """

    app: traits.RESTAware = attrs.field(
        repr=False, eq=False, hash=False, metadata={attrs_extensions.SKIP_DEEP_COPY: True}
    )
    """Client application that models may use for procedures."""

    id: snowflakes.Snowflake = attrs.field(hash=True, repr=True)
    """The ID of this entity."""

    channel_id: snowflakes.Snowflake = attrs.field(hash=False, eq=False, repr=True)
    """The ID of the channel that the message was sent in."""

    guild_id: snowflakes.Snowflake | None = attrs.field(hash=False, eq=False, repr=True)
    """The ID of the guild that the message was sent in or [`None`][] for messages out of guilds.

    !!! warning
        This will also be [`None`][] for messages received from the REST API.
        This is a Discord limitation as stated here <https://github.com/discord/discord-api-docs/issues/912>
    """

    author: undefined.UndefinedOr[users_.User] = attrs.field(hash=False, eq=False, repr=True)
    """The author of this message.

    This will also be [`hikari.undefined.UNDEFINED`][] in some cases such as when Discord
    updates a message with an embed URL preview or in messages fetched from the REST API.
    """

    actor: undefined.UndefinedNoneOr[users_.User] = attrs.field(hash=False, eq=False, repr=False)
    """The user who triggered this message if not the author, if applicable.

    For example, this will be the user who added the bot for a bot join message.
    """

    member: undefined.UndefinedNoneOr[guilds.Member] = attrs.field(hash=False, eq=False, repr=False)
    """The member for the author who created the message.

    If the message is not in a guild, this will be [`None`][].

    This will also be [`hikari.undefined.UNDEFINED`][] in some cases such as when Discord
    updates a message with an embed URL preview.

    !!! warning
        This will also be [`None`][] for messages received from the REST API.
        This is a Discord limitation as stated here <https://github.com/discord/discord-api-docs/issues/912>
    """

    content: undefined.UndefinedNoneOr[str] = attrs.field(hash=False, eq=False, repr=False)
    """The content of the message."""

    timestamp: undefined.UndefinedOr[datetime.datetime] = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was sent at."""

    edited_timestamp: undefined.UndefinedNoneOr[datetime.datetime] = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was last edited at.

    Will be [None] if the message wasn't ever edited, or [`hikari.undefined.UNDEFINED`][]
    if the info is not available.
    """

    is_tts: undefined.UndefinedOr[bool] = attrs.field(hash=False, eq=False, repr=False)
    """Whether the message is a TTS message."""

    user_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, users_.User]] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """Users who were notified by their mention in the message.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    role_mention_ids: undefined.UndefinedOr[typing.Sequence[snowflakes.Snowflake]] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """IDs of roles that were notified by their mention in the message.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    channel_mentions: undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, channels_.PartialChannel]] = (
        attrs.field(hash=False, eq=False, repr=False)
    )
    """Channel mentions that reference channels in the target crosspost's guild.

    If the message is not crossposted, this will always be empty.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    mentions_everyone: undefined.UndefinedOr[bool] = attrs.field(hash=False, eq=False, repr=False)
    """Whether the message notifies using `@everyone` or `@here`.

    !!! warning
        If the contents have not mutated and this is a message update event,
        some fields that are not affected may be empty instead.

        This is a Discord limitation.
    """

    attachments: undefined.UndefinedOr[typing.Sequence[Attachment]] = attrs.field(hash=False, eq=False, repr=False)
    """The message attachments."""

    embeds: undefined.UndefinedOr[typing.Sequence[embeds_.Embed]] = attrs.field(hash=False, eq=False, repr=False)
    """The message embeds."""

    poll: undefined.UndefinedNoneOr[polls_.Poll] = attrs.field(hash=False, eq=False, repr=False)
    """The message poll."""

    shared_client_theme: undefined.UndefinedNoneOr[SharedClientTheme] = attrs.field(hash=False, eq=False, repr=False)
    """The custom client theme shared through the message."""

    reactions: undefined.UndefinedOr[typing.Sequence[Reaction]] = attrs.field(hash=False, eq=False, repr=False)
    """The message reactions."""

    is_pinned: undefined.UndefinedOr[bool] = attrs.field(hash=False, eq=False, repr=False)
    """Whether the message is pinned."""

    webhook_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = attrs.field(hash=False, eq=False, repr=False)
    """If the message was generated by a webhook, the webhook's ID."""

    type: undefined.UndefinedOr[MessageType | int] = attrs.field(hash=False, eq=False, repr=False)
    """The message type."""

    activity: undefined.UndefinedNoneOr[MessageActivity] = attrs.field(hash=False, eq=False, repr=False)
    """The message activity.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    application: undefined.UndefinedNoneOr[MessageApplication] = attrs.field(hash=False, eq=False, repr=False)
    """The message application.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    message_reference: undefined.UndefinedNoneOr[MessageReference] = attrs.field(hash=False, eq=False, repr=False)
    """The message reference data."""

    flags: undefined.UndefinedOr[MessageFlag] = attrs.field(hash=False, eq=False, repr=False)
    """The message flags."""

    stickers: undefined.UndefinedOr[typing.Sequence[stickers_.PartialSticker]] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """The stickers sent with this message."""

    nonce: undefined.UndefinedNoneOr[str] = attrs.field(hash=False, eq=False, repr=False)
    """The message nonce.

    This is a string used for validating a message was sent.
    """

    referenced_message: undefined.UndefinedNoneOr[PartialMessage] = attrs.field(hash=False, eq=False, repr=False)
    """The message that was replied to.

    If `type` is [`hikari.messages.MessageType.REPLY`][] and [`hikari.undefined.UNDEFINED`][], Discord's
    backend didn't attempt to fetch the message, so the status is unknown. If
    `type` is [`hikari.messages.MessageType.REPLY`][] and [`None`][], the message was deleted.
    """

    message_snapshots: typing.Sequence[MessageSnapshot] = attrs.field(hash=False, eq=False, repr=False)
    """The partial message snapshot associated with the message_reference"""

    application_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = attrs.field(hash=False, eq=False, repr=False)
    """ID of the application this message was sent by.

    !!! note
        This will only be provided for interaction messages.
    """

    components: undefined.UndefinedOr[typing.Sequence[component_models.TopLevelComponentTypesT]] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """Sequence of the components attached to this message."""

    interaction_metadata: base_interactions.PartialInteractionMetadata | None = attrs.field(
        hash=False, eq=False, repr=False
    )
    """Sent if the message is sent as a result of an interaction."""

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

    def get_member_mentions(self) -> undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, guilds.Member]]:
        """Discover any cached members notified by this message.

        If this message was sent in a DM, this will always be empty.

        !!! warning
            This will only return valid results on gateway events. For REST
            endpoints, this will potentially be empty. This is a limitation of
            Discord's API, as they do not consistently notify of the ID of the
            guild a message was sent in.

        !!! note
            If you are using a stateless application such as a stateless bot
            or a REST-only client, this will always be empty. Furthermore,
            if you are running a stateful bot and have the GUILD_MEMBERS
            intent disabled, this will also be empty.

            Members that are not cached will not appear in this mapping. This
            means that there is a very small chance that some users provided
            in [`hikari.messages.PartialMessage.user_mentions`][] may not be
            present here.
        """
        if self.user_mentions is undefined.UNDEFINED:
            return undefined.UNDEFINED

        if isinstance(self.app, traits.CacheAware) and self.guild_id is not None:
            app = self.app
            guild_id = self.guild_id
            return _map_cache_maybe_discover(
                self.user_mentions, lambda user_id: app.cache.get_member(guild_id, user_id)
            )

        return {}

    def get_role_mentions(self) -> undefined.UndefinedOr[typing.Mapping[snowflakes.Snowflake, guilds.Role]]:
        """Attempt to look up the roles that are notified by this message.

        If this message was sent in a DM, this will always be empty.

        !!! warning
            This will only return valid results on gateway events. For REST
            endpoints, this will potentially be empty. This is a limitation of
            Discord's API, as they do not consistently notify of the ID of the
            guild a message was sent in.

        !!! note
            If you are using a stateless application such as a stateless bot
            or a REST-only client, this will always be empty. Furthermore,
            if you are running a stateful bot and have the GUILD intent
            disabled, this will also be empty.

            Roles that are not cached will not appear in this mapping. This
            means that there is a very small chance that some role IDs provided
            in [`hikari.messages.PartialMessage.role_mention_ids`][] may not be
            present here. This is a limitation of Discord, again.
        """
        if self.role_mention_ids is undefined.UNDEFINED:
            return undefined.UNDEFINED

        if isinstance(self.app, traits.CacheAware) and self.guild_id is not None:
            return _map_cache_maybe_discover(self.role_mention_ids, self.app.cache.get_role)

        return {}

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

    async def fetch_channel(self) -> channels_.PartialChannel:
        """Fetch the channel this message was created in.

        Returns
        -------
        hikari.channels.PartialChannel
            The object of the channel this message belongs to.

        Raises
        ------
        hikari.errors.BadRequestError
            If any invalid snowflake IDs are passed; a snowflake may be invalid
            due to it being outside of the range of a 64 bit integer.
        hikari.errors.ForbiddenError
            If you don't have access to the channel this message belongs to.
        hikari.errors.NotFoundError
            If the channel this message was created in does not exist.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.fetch_channel(self.channel_id)

    async def edit(
        self,
        content: undefined.UndefinedOr[typing.Any] = undefined.UNDEFINED,
        *,
        attachment: undefined.UndefinedNoneOr[files.Resourceish | Attachment] = undefined.UNDEFINED,
        attachments: undefined.UndefinedNoneOr[typing.Sequence[files.Resourceish | Attachment]] = undefined.UNDEFINED,
        component: undefined.UndefinedNoneOr[special_endpoints.ComponentBuilder] = undefined.UNDEFINED,
        components: undefined.UndefinedNoneOr[
            typing.Sequence[special_endpoints.ComponentBuilder]
        ] = undefined.UNDEFINED,
        embed: undefined.UndefinedNoneOr[embeds_.Embed] = undefined.UNDEFINED,
        embeds: undefined.UndefinedNoneOr[typing.Sequence[embeds_.Embed]] = undefined.UNDEFINED,
        mentions_everyone: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        mentions_reply: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        user_mentions: undefined.UndefinedOr[
            snowflakes.SnowflakeishSequence[users_.PartialUser] | bool
        ] = undefined.UNDEFINED,
        role_mentions: undefined.UndefinedOr[
            snowflakes.SnowflakeishSequence[guilds.PartialRole] | bool
        ] = undefined.UNDEFINED,
        flags: undefined.UndefinedOr[MessageFlag] = undefined.UNDEFINED,
    ) -> Message:
        """Edit an existing message in a given channel.

        !!! note
            Mentioning everyone, roles, or users in message edits currently
            will not send a push notification showing a new mention to people
            on Discord. It will still highlight in their chat as if they
            were mentioned, however.

        !!! warning
            If you specify a text `content`, `mentions_everyone`,
            `mentions_reply`, `user_mentions`, and `role_mentions` will default
            to [`False`][] as the message will be re-parsed for mentions. This will
            also occur if only one of the four are specified

            This is a limitation of Discord's design. If in doubt, specify all
            four of them each time.

        !!! warning
            If the message was not sent by your user, the only parameter
            you may provide to this call is the `flags` parameter. Anything
            else will result in a [`hikari.errors.ForbiddenError`][] being raised.

        Parameters
        ----------
        content
            If provided, the message content to update with. If
            [`hikari.undefined.UNDEFINED`][], then the content will not
            be changed. If [`None`][], then the content will be removed.

            Any other value will be cast to a [`str`][] before sending.

            If this is a [`hikari.embeds.Embed`][] and neither the `embed` or
            `embeds` kwargs are provided or if this is a
            [`hikari.files.Resourceish`][] and neither the
            `attachment` or `attachments` kwargs are provided, the values will
            be overwritten. This allows for simpler syntax when sending an
            embed or an attachment alone.
        attachment
            If provided, the attachment to set on the message. If
            [`hikari.undefined.UNDEFINED`][], the previous attachment, if
            present, is not changed. If this is [`None`][], then the
            attachment is removed, if present. Otherwise, the new attachment
            that was provided will be attached.
        attachments
            If provided, the attachments to set on the message. If
            [`hikari.undefined.UNDEFINED`][], the previous attachments, if
            present, are not changed. If this is [`None`][], then the
            attachments is removed, if present. Otherwise, the new attachments
            that were provided will be attached.
        component
            If provided, builder object of the component to set for this message.
            This component will replace any previously set components and passing
            [`None`][] will remove all components.
        components
            If provided, a sequence of the component builder objects set for
            this message. These components will replace any previously set
            components and passing [`None`][] or an empty sequence will
            remove all components.
        embed
            If provided, the embed to set on the message. If
            [`hikari.undefined.UNDEFINED`][], the previous embed(s) are not changed.
            If this is [`None`][] then any present embeds are removed.
            Otherwise, the new embed that was provided will be used as the
            replacement.
        embeds
            If provided, the embeds to set on the message. If
            [`hikari.undefined.UNDEFINED`][], the previous embed(s) are not changed.
            If this is [`None`][] then any present embeds are removed.
            Otherwise, the new embeds that were provided will be used as the
            replacement.
        mentions_everyone
            Sanitation for `@everyone` mentions. If
            [`hikari.undefined.UNDEFINED`][], then the previous setting is
            not changed. If [`True`][], then `@everyone`/`@here` mentions
            in the message content will show up as mentioning everyone that can
            view the chat.
        mentions_reply
            If provided, whether to mention the author of the message
            that is being replied to.

            This will not do anything if this is not a reply message.
        user_mentions
            Sanitation for user mentions. If
            [`hikari.undefined.UNDEFINED`][], then the previous setting is
            not changed. If [`True`][], all valid user mentions will behave
            as mentions. If [`False`][], all valid user mentions will not
            behave as mentions.

            You may alternatively pass a collection of
            [`hikari.snowflakes.Snowflake`][] user IDs, or
            [`hikari.users.PartialUser`][]-derived objects.
        role_mentions
            Sanitation for role mentions. If
            [`hikari.undefined.UNDEFINED`][], then the previous setting is
            not changed. If [`True`][], all valid role mentions will behave
            as mentions. If [`False`][], all valid role mentions will not
            behave as mentions.

            You may alternatively pass a collection of
            [`hikari.snowflakes.Snowflake`][] role IDs, or
            [`hikari.guilds.PartialRole`][]-derived objects.
        flags
            Optional flags to set on the message. If
            [`hikari.undefined.UNDEFINED`][], then nothing is changed.

            Note that some flags may not be able to be set. Currently the only
            flags that can be set are [`hikari.messages.MessageFlag.NONE`][] and
            [`hikari.messages.MessageFlag.SUPPRESS_EMBEDS`][]. If you have
            [`hikari.permissions.Permissions.MANAGE_MESSAGES`][] permissions,
            you can use this call to suppress embeds on another user's message.

        Returns
        -------
        hikari.messages.Message
            The edited message.

        Raises
        ------
        hikari.errors.BadRequestError
            This may be raised in several discrete situations, such as messages
            being empty with no embeds; messages with more than 2000 characters
            in them, embeds that exceed one of the many embed
            limits; invalid image URLs in embeds.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.ForbiddenError
            If you lack permissions to send messages in the given channel; if
            you try to change the contents of another user's message; or if you
            try to edit the flags on another user's message without the
            permissions to manage messages.
        hikari.errors.NotFoundError
            If the channel or message is not found.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.edit_message(
            message=self.id,
            channel=self.channel_id,
            content=content,
            attachment=attachment,
            attachments=attachments,
            component=component,
            components=components,
            embed=embed,
            embeds=embeds,
            mentions_everyone=mentions_everyone,
            mentions_reply=mentions_reply,
            user_mentions=user_mentions,
            role_mentions=role_mentions,
            flags=flags,
        )

    async def respond(
        self,
        content: undefined.UndefinedOr[typing.Any] = undefined.UNDEFINED,
        *,
        attachment: undefined.UndefinedOr[files.Resourceish] = undefined.UNDEFINED,
        attachments: undefined.UndefinedOr[typing.Sequence[files.Resourceish]] = undefined.UNDEFINED,
        component: undefined.UndefinedOr[special_endpoints.ComponentBuilder] = undefined.UNDEFINED,
        components: undefined.UndefinedOr[typing.Sequence[special_endpoints.ComponentBuilder]] = undefined.UNDEFINED,
        embed: undefined.UndefinedOr[embeds_.Embed] = undefined.UNDEFINED,
        embeds: undefined.UndefinedOr[typing.Sequence[embeds_.Embed]] = undefined.UNDEFINED,
        poll: undefined.UndefinedOr[special_endpoints.PollBuilder] = undefined.UNDEFINED,
        shared_client_theme: undefined.UndefinedOr[SharedClientTheme] = undefined.UNDEFINED,
        sticker: undefined.UndefinedOr[snowflakes.SnowflakeishOr[stickers_.PartialSticker]] = undefined.UNDEFINED,
        stickers: undefined.UndefinedOr[
            snowflakes.SnowflakeishSequence[stickers_.PartialSticker]
        ] = undefined.UNDEFINED,
        nonce: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        tts: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        reply: undefined.UndefinedType | snowflakes.SnowflakeishOr[PartialMessage] | bool = undefined.UNDEFINED,
        reply_must_exist: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        mentions_everyone: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        mentions_reply: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
        user_mentions: undefined.UndefinedOr[
            snowflakes.SnowflakeishSequence[users_.PartialUser] | bool
        ] = undefined.UNDEFINED,
        role_mentions: undefined.UndefinedOr[
            snowflakes.SnowflakeishSequence[guilds.PartialRole] | bool
        ] = undefined.UNDEFINED,
        flags: undefined.UndefinedType | int | MessageFlag = undefined.UNDEFINED,
    ) -> Message:
        """Create a message in the channel this message belongs to.

        Parameters
        ----------
        content
            If provided, the message contents. If
            [`hikari.undefined.UNDEFINED`][], then nothing will be sent
            in the content. Any other value here will be cast to a
            [`str`][].

            If this is a [`hikari.embeds.Embed`][] and no `embed` nor `embeds` kwarg
            is provided, then this will instead update the embed. This allows
            for simpler syntax when sending an embed alone.

            Likewise, if this is a [`hikari.files.Resource`][], then the
            content is instead treated as an attachment if no `attachment` and
            no `attachments` kwargs are provided.
        attachment
            If provided, the message attachment. This can be a resource,
            or string of a path on your computer or a URL.

            Attachments can be passed as many different things, to aid in
            convenience.

            - If a [`pathlib.PurePath`][] or [`str`][] to a valid URL, the
                resource at the given URL will be streamed to Discord when
                sending the message. Subclasses of
                [`hikari.files.WebResource`][] such as
                [`hikari.files.URL`][],
                [`hikari.messages.Attachment`][],
                [`hikari.emojis.Emoji`][],
                [`hikari.embeds.EmbedResource`][], etc will also be uploaded this way.
                This will use bit-inception, so only a small percentage of the
                resource will remain in memory at any one time, thus aiding in
                scalability.
            - If a [`hikari.files.Bytes`][] is passed, or a [`str`][]
                that contains a valid data URI is passed, then this is uploaded
                with a randomized file name if not provided.
            - If a [`hikari.files.File`][], [`pathlib.PurePath`][] or
                [`str`][] that is an absolute or relative path to a file
                on your file system is passed, then this resource is uploaded
                as an attachment using non-blocking code internally and streamed
                using bit-inception where possible. This depends on the
                type of [`concurrent.futures.Executor`][] that is being used for
                the application (default is a thread pool which supports this
                behaviour).
        attachments
            If provided, the message attachments. These can be resources, or
            strings consisting of paths on your computer or URLs.
        component
            If provided, builder object of the component to include in this message.
        components
            If provided, a sequence of the component builder objects to include
            in this message.
        embed
            If provided, the message embed.
        embeds
            If provided, the message embeds.
        poll
            If provided, the poll to set on the message.
        shared_client_theme
            If provided, the custom client theme to share through the message.
        sticker
            If provided, object or ID of a sticker to send on the message.

            As of writing, bots can only send custom stickers from the current guild.
        stickers
            If provided, object or ID of up to 3 stickers to send on the message.

            As of writing, bots can only send custom stickers from the current guild.
        tts
            If provided, whether the message will be TTS (Text To Speech).
        nonce
            If provided, a nonce that can be used for optimistic message
            sending.
        reply
            If provided and [`True`][], reply to this message.
            If provided and not [`bool`][], the message to reply to.
        reply_must_exist
            If provided, whether to error if the message being replied to does
            not exist instead of sending as a normal (non-reply) message.

            This will not do anything if not being used with `reply`.
        mentions_everyone
            If provided, whether the message should parse @everyone/@here
            mentions.
        mentions_reply
            If provided, whether to mention the author of the message
            that is being replied to.

            This will not do anything if not being used with `reply`.
        user_mentions
            If provided, and [`True`][], all mentions will be parsed.
            If provided, and [`False`][], no mentions will be parsed.
            Alternatively this may be a collection of
            [`hikari.snowflakes.Snowflake`][], or [`hikari.users.PartialUser`][]
            derivatives to enforce mentioning specific users.
        role_mentions
            If provided, and [`True`][], all mentions will be parsed.
            If provided, and [`False`][], no mentions will be parsed.
            Alternatively this may be a collection of
            [`hikari.snowflakes.Snowflake`][], or
            [`hikari.guilds.PartialRole`][] derivatives to enforce mentioning
            specific roles.
        flags
            If provided, optional flags to set on the message. If
            [`hikari.undefined.UNDEFINED`][], then nothing is changed.

            Note that some flags may not be able to be set. Currently the only
            flags that can be set are [`hikari.messages.MessageFlag.NONE`][] and
            [`hikari.messages.MessageFlag.SUPPRESS_EMBEDS`][].

        Returns
        -------
        hikari.messages.Message
            The created message.

        Raises
        ------
        hikari.errors.BadRequestError
            This may be raised in several discrete situations, such as messages
            being empty with no attachments or embeds; messages with more than
            2000 characters in them, embeds that exceed one of the many embed
            limits; too many attachments; attachments that are too large;
            invalid image URLs in embeds; `reply` not found or not in the same
            channel; too many components.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.ForbiddenError
            If you lack permissions to send messages in the given channel.
        hikari.errors.NotFoundError
            If the channel is not found.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        ValueError
            If more than 100 unique objects/entities are passed for
            `role_mentions` or `user_mentions`.
        TypeError
            If both `attachment` and `attachments` are specified.
        """
        if reply is True:
            reply = self

        elif reply is False:
            reply = undefined.UNDEFINED

        return await self.app.rest.create_message(
            channel=self.channel_id,
            content=content,
            attachment=attachment,
            attachments=attachments,
            component=component,
            components=components,
            embed=embed,
            embeds=embeds,
            poll=poll,
            shared_client_theme=shared_client_theme,
            sticker=sticker,
            stickers=stickers,
            nonce=nonce,
            tts=tts,
            reply=reply,
            reply_must_exist=reply_must_exist,
            mentions_everyone=mentions_everyone,
            user_mentions=user_mentions,
            role_mentions=role_mentions,
            mentions_reply=mentions_reply,
            flags=flags,
        )

    async def delete(self) -> None:
        """Delete this message.

        Raises
        ------
        hikari.errors.NotFoundError
            If the channel this message was created in is not found, or if the
            message has already been deleted.
        hikari.errors.ForbiddenError
            If you lack the permissions to delete the message.
        """
        await self.app.rest.delete_message(self.channel_id, self.id)

    @typing.overload
    async def add_reaction(self, emoji: str | emojis_.Emoji) -> None: ...

    @typing.overload
    async def add_reaction(self, emoji: str, emoji_id: snowflakes.SnowflakeishOr[emojis_.CustomEmoji]) -> None: ...

    async def add_reaction(
        self,
        emoji: str | emojis_.Emoji,
        emoji_id: undefined.UndefinedOr[snowflakes.SnowflakeishOr[emojis_.CustomEmoji]] = undefined.UNDEFINED,
    ) -> None:
        r"""Add a reaction to this message.

        Parameters
        ----------
        emoji
            Object or name of the emoji to react with.

            Note that if the emoji is an [`hikari.emojis.CustomEmoji`][]
            and is not from a guild the bot user is in, then this will fail.
        emoji_id
            ID of the custom emoji to react with.
            This should only be provided when a custom emoji's name is passed
            for `emoji`.

            Note that this will fail if the emoji is from a guild the bot isn't
            in.

        Examples
        --------
        ```py
        # Using a unicode emoji.
        await message.add_reaction("👌")

        # Using a unicode emoji name.
        await message.add_reaction("\N{OK HAND SIGN}")

        # Using the name and id.
        await message.add_reaction("rooAYAYA", 705837374319493284)

        # Using an Emoji-derived object.
        await message.add_reaction(some_emoji_object)
        ```

        Raises
        ------
        hikari.errors.BadRequestError
            If the emoji is invalid, unknown, or formatted incorrectly.
        hikari.errors.ForbiddenError
            If this is the first reaction using this specific emoji on this
            message and you lack the [`hikari.permissions.Permissions.ADD_REACTIONS`][] permission. If you lack
            [`hikari.permissions.Permissions.READ_MESSAGE_HISTORY`][], this may also raise this error.
        hikari.errors.NotFoundError
            If the channel or message is not found, or if the emoji is not
            found.

            This will also occur if you try to add an emoji from a
            guild you are not part of if no one else has previously
            reacted with the same emoji.
        """
        await self.app.rest.add_reaction(channel=self.channel_id, message=self.id, emoji=emoji, emoji_id=emoji_id)

    @typing.overload
    async def remove_reaction(
        self,
        emoji: str | emojis_.Emoji,
        *,
        user: undefined.UndefinedOr[snowflakes.SnowflakeishOr[users_.PartialUser]] = undefined.UNDEFINED,
    ) -> None: ...

    @typing.overload
    async def remove_reaction(
        self,
        emoji: str,
        emoji_id: snowflakes.SnowflakeishOr[emojis_.CustomEmoji],
        *,
        user: undefined.UndefinedOr[snowflakes.SnowflakeishOr[users_.PartialUser]] = undefined.UNDEFINED,
    ) -> None: ...

    async def remove_reaction(
        self,
        emoji: str | emojis_.Emoji,
        emoji_id: undefined.UndefinedOr[snowflakes.SnowflakeishOr[emojis_.CustomEmoji]] = undefined.UNDEFINED,
        *,
        user: undefined.UndefinedOr[snowflakes.SnowflakeishOr[users_.PartialUser]] = undefined.UNDEFINED,
    ) -> None:
        r"""Remove a reaction from this message.

        Parameters
        ----------
        emoji
            Object or name of the emoji to remove the reaction for.
        emoji_id
            ID of the custom emoji to remove the reaction for.
            This should only be provided when a custom emoji's name is passed
            for `emoji`.
        user
            The user of the reaction to remove. If unspecified, then the bot's
            reaction is removed instead.

        Examples
        --------
        ```py
        # Using a unicode emoji and removing the bot's reaction from this
        # reaction.
        await message.remove_reaction("\N{OK HAND SIGN}")

        # Using a custom emoji's name and ID to remove a specific user's
        # reaction from this reaction.
        await message.remove_reaction(
            "a:Distraction", 745991233939439616, user=some_user
        )

        # Using a unicode emoji and removing a specific user from this
        # reaction.
        await message.remove_reaction("\N{OK HAND SIGN}", user=some_user)

        # Using the name and id.
        await message.add_reaction("rooAYAYA", 705837374319493284)

        # Using an Emoji object and removing a specific user from this
        # reaction.
        await message.remove_reaction(some_emoji_object, user=some_user)
        ```

        Raises
        ------
        hikari.errors.BadRequestError
            If the emoji is invalid, unknown, or formatted incorrectly.
            If any invalid snowflake IDs are passed; a snowflake may be invalid
            due to it being outside of the range of a 64 bit integer.
        hikari.errors.ForbiddenError
            If this is the first reaction using this specific emoji on this
            message and you lack the [`hikari.permissions.Permissions.ADD_REACTIONS`][] permission. If you lack
            [`hikari.permissions.Permissions.READ_MESSAGE_HISTORY`][], this may also raise this error. If you
            remove the reaction of another user without [`hikari.permissions.Permissions.MANAGE_MESSAGES`][], this
            will be raised.
        hikari.errors.NotFoundError
            If the channel or message is not found, or if the emoji is not
            found.
        """
        if user is undefined.UNDEFINED:
            await self.app.rest.delete_my_reaction(
                channel=self.channel_id, message=self.id, emoji=emoji, emoji_id=emoji_id
            )
        else:
            await self.app.rest.delete_reaction(
                channel=self.channel_id, message=self.id, emoji=emoji, emoji_id=emoji_id, user=user
            )

    @typing.overload
    async def remove_all_reactions(self) -> None: ...

    @typing.overload
    async def remove_all_reactions(self, emoji: str | emojis_.Emoji) -> None: ...

    @typing.overload
    async def remove_all_reactions(
        self, emoji: str, emoji_id: snowflakes.SnowflakeishOr[emojis_.CustomEmoji]
    ) -> None: ...

    async def remove_all_reactions(
        self,
        emoji: undefined.UndefinedOr[str | emojis_.Emoji] = undefined.UNDEFINED,
        emoji_id: undefined.UndefinedOr[snowflakes.SnowflakeishOr[emojis_.CustomEmoji]] = undefined.UNDEFINED,
    ) -> None:
        r"""Remove all users' reactions for a specific emoji from the message.

        Parameters
        ----------
        emoji
            Object or name of the emoji to get the reactions for. If not specified
            then all reactions are removed.
        emoji_id
            ID of the custom emoji to react with.
            This should only be provided when a custom emoji's name is passed
            for `emoji`.

        Examples
        --------
        ```py
        # Using a unicode emoji and removing all 👌 reacts from the message.
        # reaction.
        await message.remove_all_reactions("\N{OK HAND SIGN}")

        # Using the name and id.
        await message.add_reaction("rooAYAYA", 705837374319493284)

        # Removing all reactions entirely.
        await message.remove_all_reactions()
        ```

        Raises
        ------
        hikari.errors.ForbiddenError
            If you are missing the [`hikari.permissions.Permissions.MANAGE_MESSAGES`][] permission, or the
            permission to view the channel
        hikari.errors.NotFoundError
            If the channel or message is not found, or if the emoji is not
            found.
        hikari.errors.BadRequestError
            If the emoji is invalid, unknown, or formatted incorrectly.
            If any invalid snowflake IDs are passed; a snowflake may be invalid
            due to it being outside of the range of a 64 bit integer.
        """
        if emoji is undefined.UNDEFINED:
            await self.app.rest.delete_all_reactions(channel=self.channel_id, message=self.id)
        else:
            await self.app.rest.delete_all_reactions_for_emoji(
                channel=self.channel_id, message=self.id, emoji=emoji, emoji_id=emoji_id
            )


@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class Message(PartialMessage):
    """Represents a message with all known details."""

    author: users_.User = attrs.field(hash=False, eq=False, repr=True)
    """The author of this message."""

    actor: users_.User | None = attrs.field(hash=False, eq=False, repr=False)
    """The user who triggered this message if not the author, if applicable.

    For example, this will be the user who added the bot for a bot join message.
    """

    member: guilds.Member | None = attrs.field(hash=False, eq=False, repr=False)
    """The member properties for the message's author."""

    channel_type: channels_.ChannelType | int | None = attrs.field(hash=False, eq=False, repr=False)
    """The type of the channel the message was sent in.

    This is only provided for messages received over the gateway's message
    create event and will be [`None`][] otherwise.
    """

    content: str | None = attrs.field(hash=False, eq=False, repr=False)
    """The content of the message."""

    timestamp: datetime.datetime = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was sent at."""

    edited_timestamp: datetime.datetime | None = attrs.field(hash=False, eq=False, repr=False)
    """The timestamp that the message was last edited at.

    Will be [`None`][] if it wasn't ever edited.
    """

    is_tts: bool = attrs.field(hash=False, eq=False, repr=False)
    """Whether the message is a TTS message."""

    attachments: typing.Sequence[Attachment] = attrs.field(hash=False, eq=False, repr=False)
    """The message attachments."""

    embeds: typing.Sequence[embeds_.Embed] = attrs.field(hash=False, eq=False, repr=False)
    """The message embeds."""

    poll: polls_.Poll | None = attrs.field(hash=False, eq=False, repr=False)
    """The message poll."""

    shared_client_theme: SharedClientTheme | None = attrs.field(hash=False, eq=False, repr=False)
    """The custom client theme shared through the message."""

    reactions: typing.Sequence[Reaction] = attrs.field(hash=False, eq=False, repr=False)
    """The message reactions."""

    is_pinned: bool = attrs.field(hash=False, eq=False, repr=False)
    """Whether the message is pinned."""

    webhook_id: snowflakes.Snowflake | None = attrs.field(hash=False, eq=False, repr=False)
    """If the message was generated by a webhook, the webhook's id."""

    type: MessageType | int = attrs.field(hash=False, eq=False, repr=False)
    """The message type."""

    activity: MessageActivity | None = attrs.field(hash=False, eq=False, repr=False)
    """The message activity.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    application: MessageApplication | None = attrs.field(hash=False, eq=False, repr=False)
    """The message application.

    !!! note
        This will only be provided for messages with rich-presence related chat
        embeds.
    """

    message_reference: MessageReference | None = attrs.field(hash=False, eq=False, repr=False)
    """The message reference data."""

    flags: MessageFlag = attrs.field(hash=False, eq=False, repr=True)
    """The message flags."""

    stickers: typing.Sequence[stickers_.PartialSticker] = attrs.field(hash=False, eq=False, repr=False)
    """The stickers sent with this message."""

    nonce: str | None = attrs.field(hash=False, eq=False, repr=False)
    """The message nonce. This is a string used for validating a message was sent."""

    referenced_message: PartialMessage | None = attrs.field(hash=False, eq=False, repr=False)
    """The message that was replied to.

    If `type` is [`hikari.messages.MessageType.REPLY`][] and [`None`][], the message was deleted.
    """

    message_snapshots: typing.Sequence[MessageSnapshot] = attrs.field(hash=False, eq=False, repr=False)
    """The partial message snapshot associated with the message_reference."""

    application_id: snowflakes.Snowflake | None = attrs.field(hash=False, eq=False, repr=False)
    """ID of the application this message was sent by.

    !!! note
        This will only be provided for interaction messages.
    """

    components: typing.Sequence[component_models.TopLevelComponentTypesT] = attrs.field(
        hash=False, eq=False, repr=False
    )
    """Sequence of the components attached to this message."""

    thread: channels_.GuildThreadChannel | None = attrs.field(hash=False, eq=False, repr=False)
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


@attrs_extensions.with_copy
@attrs.define(kw_only=True, weakref_slot=False)
class MessageSearchResult:
    """The result of a guild message search."""

    doing_deep_historical_index: bool = attrs.field(repr=True)
    """Whether the guild is undergoing a deep historical indexing operation."""

    documents_indexed: int | None = attrs.field(repr=False)
    """The number of documents indexed during the current index operation.

    This will be [`None`][] if no index operation is ongoing.
    """

    total_results: int = attrs.field(repr=True)
    """The total number of results that match the query.

    !!! note
        When messages are actively being created or deleted, this may
        not be accurate.
    """

    messages: typing.Sequence[Message] = attrs.field(repr=False)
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

    threads: typing.Sequence[channels_.GuildThreadChannel] = attrs.field(repr=False)
    """The threads that contain the returned messages."""

    members: typing.Sequence[channels_.ThreadMember] = attrs.field(repr=False)
    """A thread member object for each returned thread the current user has joined."""
