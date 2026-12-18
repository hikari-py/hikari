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
"""Application and entities related to discord's OAuth2 flow."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "ActivityInstance",
    "ActivityLocation",
    "ActivityLocationKind",
    "Application",
    "ApplicationContextType",
    "ApplicationEventWebhookStatus",
    "ApplicationEventWebhookType",
    "ApplicationFlags",
    "ApplicationIntegrationConfiguration",
    "ApplicationIntegrationType",
    "ApplicationRoleConnectionMetadataRecord",
    "ApplicationRoleConnectionMetadataRecordType",
    "AuthorizationApplication",
    "AuthorizationInformation",
    "ConnectionVisibility",
    "InviteApplication",
    "OAuth2AuthorizationToken",
    "OAuth2ImplicitToken",
    "OAuth2InstallParameters",
    "OAuth2Scope",
    "OwnApplicationRoleConnection",
    "OwnConnection",
    "OwnGuild",
    "PartialOAuth2Token",
    "Team",
    "TeamMember",
    "TeamMembershipState",
    "TokenType",
    "get_token_id",
)

import base64
import datetime
import typing

import attrs
import msgspec

from hikari import guilds
from hikari import locales
from hikari import permissions as permissions_
from hikari import snowflakes
from hikari import traits
from hikari import undefined
from hikari import urls
from hikari import users
from hikari import webhooks
from hikari.internal import attrs_extensions
from hikari.internal import enums
from hikari.internal import routes
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import colors
    from hikari import files


@typing.final
class ApplicationFlags(enums.Flag):
    """The known application flag bits."""

    VERIFIED_FOR_GUILD_PRESENCES = 1 << 12
    """Denotes that a verified application can use the GUILD_PRESENCES intent."""

    GUILD_PRESENCES_INTENT = 1 << 13
    """Denotes that the application has the GUILD_PRESENCES intent enabled in it's dashboard."""

    VERIFIED_FOR_GUILD_MEMBERS_INTENT = 1 << 14
    """Denotes that a verified application can use the GUILD_MEMBERS intent."""

    GUILD_MEMBERS_INTENT = 1 << 15
    """Denotes that the application has the GUILD_MEMBERS intent enabled in it's dashboard."""

    VERIFICATION_PENDING_GUILD_LIMIT = 1 << 16
    """Denotes that the application's verification is pending."""

    EMBEDDED = 1 << 17
    """Denotes that the application has functionality that's specially embedded in Discord's client."""

    MESSAGE_CONTENT_INTENT = 1 << 18
    """Denotes that the application has message content intent enabled in it's dashboard."""

    MESSAGE_CONTENT_INTENT_LIMITED = 1 << 19
    """Denotes that the application has message content access while pending verification."""

    APPLICATION_COMMAND_BADGE = 1 << 23
    """Denotes that the application has at least one global application command."""


@typing.final
class ApplicationEventWebhookStatus(int, enums.Enum):
    """The status of an application's event webhooks."""

    DISABLED = 1
    """Webhook events are disabled by the developer."""

    ENABLED = 2
    """Webhook events are enabled by the developer."""

    DISABLED_BY_DISCORD = 3
    """Webhook events are disabled by Discord, usually due to inactivity."""


@typing.final
class ApplicationEventWebhookType(str, enums.Enum):
    """The type of an application event webhook."""

    APPLICATION_AUTHORIZED = "APPLICATION_AUTHORIZED"
    """Sent when an app was authorized by a user to a server or their account."""

    APPLICATION_DEAUTHORIZED = "APPLICATION_DEAUTHORIZED"
    """Sent when an app was deauthorized by a user."""

    ENTITLEMENT_CREATE = "ENTITLEMENT_CREATE"
    """Sent when an entitlement was created."""

    ENTITLEMENT_UPDATE = "ENTITLEMENT_UPDATE"
    """Sent when an entitlement was updated."""

    ENTITLEMENT_DELETE = "ENTITLEMENT_DELETE"
    """Sent when an entitlement was deleted."""

    QUEST_USER_ENROLLMENT = "QUEST_USER_ENROLLMENT"
    """Sent when a user was added to a Quest."""

    LOBBY_MESSAGE_CREATE = "LOBBY_MESSAGE_CREATE"
    """Sent when a message is created in a lobby."""

    LOBBY_MESSAGE_UPDATE = "LOBBY_MESSAGE_UPDATE"
    """Sent when a message is updated in a lobby."""

    LOBBY_MESSAGE_DELETE = "LOBBY_MESSAGE_DELETE"
    """Sent when a message is deleted from a lobby."""

    GAME_DIRECT_MESSAGE_CREATE = "GAME_DIRECT_MESSAGE_CREATE"
    """Sent when a direct message is created during an active Social SDK session."""

    GAME_DIRECT_MESSAGE_UPDATE = "GAME_DIRECT_MESSAGE_UPDATE"
    """Sent when a direct message is updated during an active Social SDK session."""

    GAME_DIRECT_MESSAGE_DELETE = "GAME_DIRECT_MESSAGE_DELETE"
    """Sent when a direct message is deleted during an active Social SDK session."""


@typing.final
class OAuth2Scope(str, enums.Enum):
    """OAuth2 Scopes that Discord allows.

    These are categories of permissions for applications using the OAuth2 API
    directly. Most users will only ever need the [`hikari.applications.OAuth2Scope.BOT`][] scope when developing
    bots.
    """

    ACTIVITIES_READ = "activities.read"
    """Enables fetching the "Now Playing/Recently Played" list.

    !!! note
        You must be whitelisted to use this scope.
    """

    ACTIVITIES_WRITE = "activities.write"
    """Enables updating a user's activity.

    !!! note
        You must be whitelisted to use this scope.

    !!! note
        This is not required to use the GameSDK activity manager.
    """

    APPLICATIONS_BUILDS_READ = "applications.builds.read"
    """Enables reading build data for a user's applications.

    !!! note
        You must be whitelisted to use this scope.
    """

    APPLICATIONS_BUILDS_UPLOAD = "applications.builds.upload"
    """Enables uploading/updating builds for a user's applications.

    !!! note
        You must be whitelisted to use this scope.
    """

    APPLICATIONS_COMMANDS = "applications.commands"
    """Allows your application's commands to be used in a guild.

    This is used in Discord's special Bot Authorization Flow like
    [`hikari.applications.OAuth2Scope.BOT`][] in-order to join an application into a guild as an
    application command providing integration.
    """

    APPLICATIONS_COMMANDS_UPDATE = "applications.commands.update"
    """Allows your application to update its commands via a bearer token."""

    APPLICATIONS_COMMANDS_PERMISSION_UPDATE = "applications.commands.permissions.update"
    """Allows your application to update its commands permissions via a bearer token."""

    APPLICATIONS_ENTITLEMENTS = "applications.entitlements"
    """Enables reading entitlements for a user's applications."""

    APPLICATIONS_STORE_UPDATE = "applications.store.update"
    """Enables reading/updating store data for the user's applications.

    This includes store listings, achievements, SKU's, etc.

    !!! note
        The store API is deprecated and may be removed in the future.
    """

    BOT = "bot"
    """Enables adding a bot application to a guild.

    !!! note
        This requires you to have set up a bot account for your application.
    """

    CONNECTIONS = "connections"
    """Enables viewing third-party linked accounts such as Twitch."""

    DM_CHANNELS_READ = "dm_channels.read"
    """Enables viewing information about the user's DMs and group DMs.

    !!! note
        You must be whitelisted to use this scope.
    """

    EMAIL = "email"
    """Enable the application to view the user's email and application info."""

    GROUP_DM_JOIN = "gdm.join"
    """Enables joining users into a group DM.

    !!! warning
        This cannot add the bot to a group DM.
    """

    GUILDS = "guilds"
    """Enables viewing the guilds the user is in."""

    GUILDS_JOIN = "guilds.join"
    """Enables adding the user to a specific guild.

    !!! note
        This requires you to have set up a bot account for your application.
    """

    IDENTIFY = "identify"
    """Enables viewing info about itself.

    !!! note
        This does not include email address info. Use the [`hikari.applications.OAuth2Scope.EMAIL`][] scope instead
        to retrieve this information.
    """

    IDENTIFY_PREMIUM = "identify.premium"
    """Enables viewing the user's Nitro subscription type through [`hikari.users.OwnUser.premium_type`][].

    !!! note
        You must be whitelisted to use this scope.
    """

    RELATIONSHIPS_READ = "relationships.read"
    """Enables viewing a user's friend list.

    !!! note
        You must be whitelisted to use this scope.
    """

    RPC = "rpc"
    """Enables the RPC application to control the local user's Discord client.

    !!! note
        You must be whitelisted to use this scope.
    """

    RPC_ACTIVITIES_WRITE = "rpc.activities.write"
    """Enables the RPC application to update the user's activity.

    !!! note
        You must be whitelisted to use this scope.
    """

    RPC_MESSAGES_READ = "messages.read"
    """Enables the RPC application to read messages from all channels the user is in."""

    RPC_NOTIFICATIONS_READ = "rpc.notifications.read"
    """Enables the RPC application to receive notifications pushed out to the user.

    !!! note
        You must be whitelisted to use this scope.
    """

    RPC_VOICE_READ = "rpc.voice.read"
    """Enables the RPC application to read the user's voice settings and listen for voice events.

    !!! note
        You must be whitelisted to use this scope.
    """

    RPC_VOICE_WRITE = "rpc.voice.write"
    """Enables the RPC application to update the user's voice settings.

    !!! note
        You must be whitelisted to use this scope.
    """

    VOICE = "voice"
    """Enables connecting to voice on the user's behalf and seeing all the voice members.

    !!! note
        You must be whitelisted to use this scope.
    """

    WEBHOOK_INCOMING = "webhook.incoming"
    """Used to generate a webhook that is returned in the OAuth2 token response.

    This is used during authorization code grants.
    """

    GUILDS_MEMBERS_READ = "guilds.members.read"
    """Used to read the current user's guild members."""

    ROLE_CONNECTIONS_WRITE = "role_connections.write"
    """Used to write to the current user's connection and metadata for the app."""


@typing.final
class ConnectionVisibility(int, enums.Enum):
    """Describes who can see a connection with a third party account."""

    NONE = 0
    """Implies that only you can see the corresponding connection."""

    EVERYONE = 1
    """Everyone can see the connection."""


class OwnConnection(structs.Model, kw_only=True):
    """Represents a user's connection with a third party account.

    Returned by the `GET Current User Connections` endpoint.
    """

    __repr_fields__ = ("id", "name", "type", "visibility")

    id: str
    """The string ID of the third party connected account.

    !!! warning
        Seeing as this is a third party ID, it will not be a snowflakes.
    """

    name: str
    """The username of the connected account."""

    type: str
    """The type of service this connection is for."""

    is_revoked: bool = msgspec.field(default=False, name="revoked")
    """[`True`][] if the connection has been revoked."""

    integrations: typing.Sequence[guilds.PartialIntegration] = msgspec.field(default=[])
    """A sequence of the partial guild integration objects this connection has."""

    is_verified: bool = msgspec.field(name="verified")
    """[`True`][] if the connection has been verified."""

    is_friend_sync_enabled: bool = msgspec.field(name="friend_sync")
    """[`True`][] if friends should be added based on this connection."""

    is_activity_visible: bool = msgspec.field(name="show_activity")
    """[`True`][] if this connection's activities are shown in the user's presence."""

    visibility: ConnectionVisibility
    """The visibility of the connection."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.id)


class OwnGuild(guilds.PartialGuild, kw_only=True):
    """Represents a user bound partial guild object."""

    __repr_fields__ = ("id", "name", "is_owner", "approximate_member_count", "approximate_active_member_count")

    features: typing.Sequence[guilds.GuildFeature]
    """A list of the features in this guild."""

    is_owner: bool = msgspec.field(name="owner")
    """[`True`][] when the current user owns this guild."""

    my_permissions: permissions_.Permissions = msgspec.field(name="permissions")
    """The guild-level permissions that apply to the current user or bot."""

    approximate_member_count: int
    """The approximate amount of members in this guild."""

    approximate_active_member_count: int = msgspec.field(name="approximate_presence_count")
    """The approximate amount of presences in this guild."""


class OwnApplicationRoleConnection(structs.Model, kw_only=True):
    """Represents an own application role connection."""

    __repr_fields__ = ("platform_name", "platform_username")

    platform_name: str | None = None
    """The name of the platform."""

    platform_username: str | None = None
    """The users name in the platform."""

    metadata: typing.Mapping[str, str] = msgspec.field(default={})
    """Mapping application role connection metadata keys to their value.

    !!! note
        Unfortunately, these can't be deserialized to their proper types as Discord don't
        provide a way to difference between them.

        You can deserialize them yourself based on what value you expect from the key:
            - `INTEGER_X`: Cast to an [`int`][].
            - `DATETIME_X`: Cast to [`datetime.datetime.fromisoformat`][] or `ciso8601.parse_rfc3339` (for speed).
            - `BOOLEAN_X`: Cast to a [`bool`][].
    """

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.platform_name == other.platform_name and self.platform_username == other.platform_username

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.platform_name, self.platform_username))


@typing.final
class TeamMembershipState(int, enums.Enum):
    """Represents the state of a user's team membership."""

    INVITED = 1
    """Denotes the user has been invited to the team but has yet to accept."""

    ACCEPTED = 2
    """Denotes the user has accepted the invite and is now a member."""


class TeamMember(users.User, structs.Model, kw_only=True):
    """Represents a member of a Team."""

    __repr_fields__ = ("team_id", "user")

    membership_state: TeamMembershipState
    """The state of this user's membership."""

    permissions: typing.Sequence[str]
    """This member's permissions within a team.

    At the time of writing, this will always be a sequence of one [`str`][],
    which will always be `"*"`. This may change in the future, however.
    """

    team_id: snowflakes.Snowflake
    """The ID of the team this member belongs to."""

    user: users.UserImpl
    """The user representation of this team member."""

    @property
    @typing_extensions.override
    def app(self) -> traits.RESTAware:
        """Return the app that is bound to the user object."""
        return self.user.app

    @property
    @typing_extensions.override
    def avatar_decoration(self) -> users.AvatarDecoration | None:
        return self.user.avatar_decoration

    @property
    @typing_extensions.override
    def avatar_hash(self) -> str | None:
        return self.user.avatar_hash

    @property
    @typing_extensions.override
    def default_avatar_url(self) -> files.URL:
        return self.user.default_avatar_url

    @property
    @typing_extensions.override
    def banner_hash(self) -> str | None:
        return self.user.banner_hash

    @property
    @typing_extensions.override
    def accent_color(self) -> colors.Color | None:
        return self.user.accent_color

    @property
    @typing_extensions.override
    def discriminator(self) -> str:
        return self.user.discriminator

    @property
    @typing_extensions.override
    def flags(self) -> users.UserFlag:
        return self.user.flags

    @property
    @typing_extensions.override
    def id(self) -> snowflakes.Snowflake:
        return self.user.id

    @property
    @typing_extensions.override
    def is_bot(self) -> bool:
        return self.user.is_bot

    @property
    @typing_extensions.override
    def is_system(self) -> bool:
        return self.user.is_system

    @property
    @typing_extensions.override
    def mention(self) -> str:
        return self.user.mention

    @property
    @typing_extensions.override
    def username(self) -> str:
        return self.user.username

    @property
    @typing_extensions.override
    def global_name(self) -> str | None:
        return self.user.global_name

    @property
    @typing_extensions.override
    def primary_guild(self) -> users.PrimaryGuild | None:
        return self.user.primary_guild

    @typing_extensions.override
    def __str__(self) -> str:
        return str(self.user)

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.user)

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        return self.user == other

    @typing_extensions.override
    def make_avatar_url(
        self,
        *,
        file_format: undefined.UndefinedOr[
            typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AWEBP", "AVIF", "AAVIF", "GIF"]
        ] = undefined.UNDEFINED,
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        return self.user.make_avatar_url(file_format=file_format, size=size, lossless=lossless)

    @typing_extensions.override
    def make_banner_url(
        self,
        *,
        file_format: undefined.UndefinedOr[
            typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AWEBP", "AVIF", "AAVIF", "GIF"]
        ] = undefined.UNDEFINED,
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        return self.user.make_banner_url(file_format=file_format, size=size, lossless=lossless)


class Team(snowflakes.Unique, structs.AppAware, kw_only=True):
    """Represents a development team, along with all its members."""

    __repr_fields__ = ("id", "name", "owner_id")

    app: traits.RESTAware = structs.APP_FIELD
    """Client application that models may use for procedures."""

    id: snowflakes.Snowflake
    """The ID of this entity."""

    name: str
    """The name of this team."""

    icon_hash: str | None = msgspec.field(name="icon")
    """The CDN hash of this team's icon.

    If no icon is provided, this will be [`None`][].
    """

    members: typing.Mapping[snowflakes.Snowflake, TeamMember]
    """A mapping containing each member in this team.

    The mapping maps keys containing the member's ID to values containing the
    member object.
    """

    owner_id: snowflakes.Snowflake = msgspec.field(name="owner_user_id")
    """The ID of this team's owner."""

    @typing_extensions.override
    def __str__(self) -> str:
        return f"Team {self.name} ({self.id})"

    def make_icon_url(
        self,
        *,
        file_format: typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AVIF"] = "PNG",
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        """Generate the icon URL for this team, if set.

        If no icon is set, this returns [`None`][].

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
            The URL, or [`None`][] if no icon is set.

        Raises
        ------
        TypeError
            If an invalid format is passed for `file_format`.
        ValueError
            If `size` is specified but is not a power of two or not between 16 and 4096.
        """
        if self.icon_hash is None:
            return None

        return routes.CDN_TEAM_ICON.compile_to_file(
            urls.CDN_URL, team_id=self.id, hash=self.icon_hash, size=size, file_format=file_format, lossless=lossless
        )


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class InviteApplication(guilds.PartialApplication):
    """Represents the information of an Invite Application."""

    app: traits.RESTAware = attrs.field(
        repr=False, eq=False, hash=False, metadata={attrs_extensions.SKIP_DEEP_COPY: True}
    )
    """Client application that models may use for procedures."""

    cover_image_hash: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The CDN's hash of this application's default rich presence invite cover image."""

    public_key: bytes = attrs.field(eq=False, hash=False, repr=False)
    """The key used for verifying interaction and GameSDK payload signatures."""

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
            The URL, or [`None`][] if no cover image is set.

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


@typing.final
class ActivityLocationKind(str, enums.Enum):
    """The kind of location an activity instance is running in."""

    GUILD_CHANNEL = "gc"
    """The activity is running in a guild channel."""

    PRIVATE_CHANNEL = "pc"
    """The activity is running in a private channel, such as a DM or group DM."""


class ActivityLocation(structs.Model, kw_only=True):
    """The location an activity instance is running in."""

    id: str
    """The unique identifier for the location."""

    kind: ActivityLocationKind
    """The kind of location the activity instance is running in."""

    channel_id: snowflakes.Snowflake
    """The ID of the channel the activity instance is running in."""

    guild_id: snowflakes.Snowflake | None = None
    """The ID of the guild the activity instance is running in, if any."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.id)


class ActivityInstance(structs.Model, kw_only=True):
    """Represents a live application activity instance."""

    __repr_fields__ = ("application_id", "instance_id", "launch_id", "location")

    application_id: snowflakes.Snowflake
    """The ID of the application this activity instance belongs to."""

    instance_id: str
    """The unique identifier for the activity instance."""

    launch_id: snowflakes.Snowflake
    """The unique identifier for the launch."""

    location: ActivityLocation
    """The location this activity instance is running in."""

    users: typing.Sequence[snowflakes.Snowflake]
    """The IDs of the users currently connected to this activity instance."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.instance_id == other.instance_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.instance_id)


class ApplicationInstallParameters(structs.Model, kw_only=True):
    """Represents the application install parameters."""

    scopes: typing.Sequence[OAuth2Scope]
    """The scopes to authorize the bot for."""

    permissions: permissions_.Permissions
    """The permissions to add the bot to guild with."""


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class Application(guilds.PartialApplication):
    """Represents the information of an Oauth2 Application."""

    app: traits.RESTAware = attrs.field(
        repr=False, eq=False, hash=False, metadata={attrs_extensions.SKIP_DEEP_COPY: True}
    )
    """Client application that models may use for procedures."""

    is_bot_public: bool = attrs.field(eq=False, hash=False, repr=True)
    """[`True`][] if the bot associated with this application is public."""

    is_bot_code_grant_required: bool = attrs.field(eq=False, hash=False, repr=False)
    """[`True`][] if this application's bot is requiring code grant for invites."""

    owner: users.User = attrs.field(eq=False, hash=False, repr=True)
    """The application's owner."""

    rpc_origins: typing.Sequence[str] | None = attrs.field(eq=False, hash=False, repr=False)
    """A collection of this application's RPC origin URLs, if RPC is enabled."""

    flags: ApplicationFlags = attrs.field(eq=False, hash=False, repr=False)
    """The flags for this application."""

    public_key: bytes = attrs.field(eq=False, hash=False, repr=False)
    """The key used for verifying interaction and GameSDK payload signatures."""

    team: Team | None = attrs.field(eq=False, hash=False, repr=False)
    """The team this application belongs to.

    If the application is not part of a team, this will be [`None`][].
    """

    guild_id: snowflakes.Snowflake | None = attrs.field(eq=False, hash=False, repr=False)
    """The ID of the guild associated with this application, such as its developer support server."""

    guild: guilds.PartialGuild | None = attrs.field(eq=False, hash=False, repr=False)
    """The guild associated with this application, such as its developer support server."""

    cover_image_hash: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The CDN's hash of this application's default rich presence invite cover image."""

    terms_of_service_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's terms of service."""

    privacy_policy_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's privacy policy."""

    role_connections_verification_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's role connection verification entry point."""

    custom_install_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's custom authorization link."""

    tags: typing.Sequence[str] = attrs.field(eq=False, hash=False, repr=False)
    """A sequence of tags describing the content and functionality of the application."""

    install_parameters: ApplicationInstallParameters | None = attrs.field(eq=False, hash=False, repr=False)
    """Settings for the application's default in-app authorization link, if enabled."""

    approximate_guild_count: int = attrs.field(eq=False, hash=False, repr=False)
    """The approximate number of guilds this application is part of."""

    approximate_user_install_count: int = attrs.field(eq=False, hash=False, repr=False)
    """The approximate number of users that have installed this application."""

    integration_types_config: typing.Mapping[ApplicationIntegrationType, ApplicationIntegrationConfiguration] = (
        attrs.field(eq=False, hash=False, repr=False)
    )
    """The default scopes and permissions for each integration type."""

    event_webhooks_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL this application receives webhook events on, if set."""

    event_webhooks_status: ApplicationEventWebhookStatus | int = attrs.field(eq=False, hash=False, repr=False)
    """The status of this application's event webhooks."""

    event_webhooks_types: typing.Sequence[ApplicationEventWebhookType | str] = attrs.field(
        eq=False, hash=False, repr=False
    )
    """The webhook event types this application subscribes to."""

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


@attrs_extensions.with_copy
@attrs.define(unsafe_hash=True, kw_only=True, weakref_slot=False)
class AuthorizationApplication(guilds.PartialApplication):
    """The application model found attached to [`hikari.applications.AuthorizationInformation`][]."""

    public_key: bytes = attrs.field(eq=False, hash=False, repr=False)
    """The key used for verifying interaction and GameSDK payload signatures."""

    is_bot_public: bool | None = attrs.field(eq=False, hash=False, repr=True)
    """[`True`][] if the bot associated with this application is public.

    Will be [`None`][] if this application doesn't have an associated bot.
    """

    is_bot_code_grant_required: bool | None = attrs.field(eq=False, hash=False, repr=False)
    """[`True`][] if this application's bot is requiring code grant for invites.

    Will be [`None`][] if this application doesn't have a bot.
    """

    terms_of_service_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's terms of service."""

    privacy_policy_url: str | None = attrs.field(eq=False, hash=False, repr=False)
    """The URL of this application's privacy policy."""


class AuthorizationInformation(structs.Model, kw_only=True):
    """Model for the data returned by Get Current Authorization Information."""

    application: AuthorizationApplication
    """The current application."""

    expires_at: datetime.datetime = msgspec.field(name="expires")
    """When the access token this data was retrieved with expires."""

    scopes: typing.Sequence[OAuth2Scope]
    """A sequence of the scopes the current user has authorized the application for."""

    user: users.UserImpl | None = None
    """The user who has authorized this token.

    This will only be included if the token is authorized for the
    [`hikari.applications.OAuth2Scope.IDENTIFY`][] scope.
    """


class PartialOAuth2Token(structs.Model, kw_only=True):
    """Model for partial OAuth2 token data returned by the API.

    This will generally only be returned when by the client credentials OAuth2
    flow.
    """

    __repr_fields__: typing.ClassVar[tuple[str, ...]] = ("token_type", "expires_in", "scopes")

    access_token: str
    """Access token issued by the authorization server."""

    token_type: TokenType
    """Type of token issued by the authorization server."""

    expires_in: datetime.timedelta
    """Lifetime of this access token."""

    scopes: typing.Sequence[OAuth2Scope]
    """Scopes the access token has access to."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.access_token == other.access_token

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.access_token)

    @typing_extensions.override
    def __str__(self) -> str:
        return self.access_token


class OAuth2AuthorizationToken(PartialOAuth2Token, kw_only=True):
    """Model for the OAuth2 token data returned by the authorization grant flow."""

    __repr_fields__ = ("token_type", "expires_in", "scopes", "webhook", "guild")

    refresh_token: str
    """Refresh token used to obtain new access tokens with the same grant."""

    webhook: webhooks.IncomingWebhook | None = None
    """Object of the webhook that was created.

    This will only be present if this token was authorized with the
    [`hikari.applications.OAuth2Scope.WEBHOOK_INCOMING`][] scope, otherwise this will be [`None`][].
    """

    guild: guilds.RESTGuild | None = None
    """Object of the guild the user was added to.

    This will only be present if this token was authorized with the
    [`hikari.applications.OAuth2Scope.BOT`][] scope, otherwise this will be [`None`][].
    """


class OAuth2ImplicitToken(PartialOAuth2Token, kw_only=True):
    """Model for the OAuth2 token data returned by the implicit grant flow."""

    state: str | None = None
    """State parameter that was present in the authorization request if provided."""


@typing.final
class TokenType(str, enums.Enum):
    """Token types used within Hikari clients."""

    BOT = "Bot"
    """Bot token type."""

    BASIC = "Basic"
    """OAuth2 basic token type."""

    BEARER = "Bearer"
    """OAuth2 bearer token type."""


@typing.final
class ApplicationRoleConnectionMetadataRecordType(int, enums.Enum):
    """Represents possible application role connection metadata record types."""

    INTEGER_LESS_THAN_OR_EQUAL = 1
    """Integer Less Than Or Equal."""

    INTEGER_GREATER_THAN_OR_EQUAL = 2
    """Integer Greater Than Or Equal."""

    INTEGER_EQUAL = 3
    """Integer Equal."""

    INTEGER_NOT_EQUAL = 4
    """Integer Not Equal."""

    DATETIME_LESS_THAN_OR_EQUAL = 5
    """Datetime Less Than Or Equal."""

    DATETIME_GREATER_THAN_OR_EQUAL = 6
    """Datetime Greater Than Or Equal."""

    BOOLEAN_EQUAL = 7
    """Boolean Equal."""

    BOOLEAN_NOT_EQUAL = 8
    """Boolean Not Equal."""


class ApplicationRoleConnectionMetadataRecord(structs.Model, kw_only=True):
    """Represents a role connection metadata record."""

    __repr_fields__ = ("name", "description")

    type: ApplicationRoleConnectionMetadataRecordType
    """The type of metadata value record."""

    key: str
    """Dictionary key for the metadata field."""

    name: str
    """The metadata's field name."""

    description: str
    """The metadata's field description."""

    name_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of name localizations for this metadata field."""

    description_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of description localizations for this metadata field."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.key == other.key

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash(self.key)


class ApplicationIntegrationConfiguration(structs.Model, kw_only=True):
    """The Application Integration Configuration for the related [ApplicationIntegrationType][]."""

    oauth2_install_parameters: OAuth2InstallParameters | None = msgspec.field(
        default=None, name="oauth2_install_params"
    )
    """The OAuth2 Install parameters for the Application Integration."""


class OAuth2InstallParameters(structs.Model, kw_only=True):
    """OAuth2 Install Parameters."""

    scopes: typing.Sequence[OAuth2Scope]
    """The scopes the application will be added to the server with."""

    permissions: permissions_.Permissions
    """The permissions that will be requested for the bot role."""


@typing.final
class ApplicationIntegrationType(int, enums.Enum):
    """Where an application can be installed."""

    GUILD_INSTALL = 0
    """Application is installable to all guilds."""

    USER_INSTALL = 1
    """Application is installable to all users."""


@typing.final
class ApplicationContextType(int, enums.Enum):
    """The context in which to install the application."""

    GUILD = 0
    """Command can be ran inside servers."""

    BOT_DM = 1
    """Command can be ran inside the bot's DM."""

    PRIVATE_CHANNEL = 2
    """Command can be ran inside any of the user's DM or Group DM's, other than the bot's DM."""


def get_token_id(token: str) -> snowflakes.Snowflake:
    """Try to get the bot ID stored in a token.

    Returns
    -------
    hikari.snowflakes.Snowflake
        The ID that was extracted from the token.

    Raises
    ------
    ValueError
        If the passed token has an unexpected format.
    """
    try:
        segment = token.split(".", 1)[0]
        # I don't trust Discord to always provide the right amount of padding here as they don't
        # with the middle field so just to be safe we will add padding here if necessary to avoid
        # base64.b64decode raising a length or padding error.
        segment += "=" * (len(segment) % 4)
        return snowflakes.Snowflake(base64.b64decode(segment))

    except (TypeError, ValueError, IndexError) as exc:
        msg = "Unexpected token format"
        raise ValueError(msg) from exc
