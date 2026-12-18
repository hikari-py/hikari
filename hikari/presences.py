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
"""Application and entities that are used to describe guilds on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "Activity",
    "ActivityAssets",
    "ActivityFlag",
    "ActivityParty",
    "ActivitySecret",
    "ActivityTimestamps",
    "ActivityType",
    "ClientStatus",
    "MemberPresence",
    "RichActivity",
    "Status",
)

import datetime
import typing

import msgspec

from hikari import emojis as emojis_
from hikari import files
from hikari import snowflakes
from hikari import traits
from hikari import urls
from hikari.internal import enums
from hikari.internal import routes
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import guilds
    from hikari import users


@typing.final
class ActivityType(int, enums.Enum):
    """The activity type."""

    PLAYING = 0
    """Shows up as `Playing <name>`."""

    STREAMING = 1
    """Shows up as `Streaming` and links to a Twitch or YouTube stream/video.

    !!! warning
        You **MUST** provide a valid Twitch or YouTube stream URL to the
        activity you create in order for this to be valid. If you fail to
        do this, then the activity **WILL NOT** update.
    """

    LISTENING = 2
    """Shows up as `Listening to <name>`."""

    WATCHING = 3
    """Shows up as `Watching <name>`."""

    CUSTOM = 4
    """Shows up as `<emoji> <name>`.

    !!! warning
        As of the time of writing, emoji cannot be used by bot accounts.
    """

    COMPETING = 5
    """Shows up as `Competing in <name>`."""


class ActivityTimestamps(structs.Model, kw_only=True):
    """The datetimes for the start and/or end of an activity session."""

    start: datetime.datetime | None = None
    """When this activity's session was started, if applicable."""

    end: datetime.datetime | None = None
    """When this activity's session will end, if applicable."""


class ActivityParty(structs.Model, kw_only=True):
    """Used to represent activity groups of users."""

    __repr_fields__ = ("id",)

    id: str | None = None
    """The string id of this party instance, if set."""

    current_size: int | None = None
    """Current size of this party, if applicable."""

    max_size: int | None = None
    """Maximum size of this party, if applicable."""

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


_DYNAMIC_URLS = {"mp": urls.MEDIA_PROXY_URL + "/{}"}


class ActivityAssets(structs.Model, kw_only=True):
    """Used to represent possible assets for an activity."""

    __repr_fields__ = ("large_text", "small_text")

    # Discord sends this on the activity, so the entity factory copies it into the assets payload.
    application_id: snowflakes.Snowflake | None = None

    large_image: str | None = None
    """The ID of the asset's large image, if set."""

    large_text: str | None = None
    """The text that'll appear when hovering over the large image, if set."""

    small_image: str | None = None
    """The ID of the asset's small image, if set."""

    small_text: str | None = None
    """The text that'll appear when hovering over the small image, if set."""

    def _make_asset_url(
        self,
        *,
        asset: str | None,
        file_format: typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AVIF"] = "PNG",
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        if asset is None:
            return None

        try:
            resource, identifier = asset.split(":", 1)
            return files.URL(url=_DYNAMIC_URLS[resource].format(identifier))

        except KeyError:
            msg = "Unknown asset type"
            raise RuntimeError(msg) from None

        except ValueError:
            assert self.application_id is not None

            return routes.CDN_APPLICATION_ASSET.compile_to_file(
                urls.CDN_URL,
                application_id=self.application_id,
                hash=asset,
                size=size,
                file_format=file_format,
                lossless=lossless,
            )

    def make_large_image_url(
        self,
        *,
        file_format: typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AVIF"] = "PNG",
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        """Generate the large image asset URL for this application, if set.

        If no large image is set or if the asset's dynamic URL (indicated by a `{name}:` prefix)
        is not known, this returns [`None`][].

        !!! note
            `file_format`, `size`, and `lossless` are ignored for images
            hosted outside of Discord or Discord's media proxy.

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
            The URL, or [`None`][] if no large image exists.

        Raises
        ------
        TypeError
            If an invalid format is passed for `file_format`.
        ValueError
            If `size` is specified but is not a power of two or not between 16 and 4096.
        RuntimeError
            If [`hikari.presences.ActivityAssets.large_image`][] points towards an unknown asset type.
        """
        return self._make_asset_url(asset=self.large_image, file_format=file_format, size=size, lossless=lossless)

    def make_small_image_url(
        self,
        *,
        file_format: typing.Literal["PNG", "JPEG", "JPG", "WEBP", "AVIF"] = "PNG",
        size: int = 4096,
        lossless: bool = True,
    ) -> files.URL | None:
        """Generate the small image asset URL for this application, if set.

        If no small image is set or if the asset's dynamic URL (indicated by a `{name}:` prefix)
        is not known, this returns [`None`][].

        !!! note
            `file_format`, `size`, and `lossless` are ignored for images
            hosted outside of Discord or Discord's media proxy.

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
            The URL, or [`None`][] if no small image exists.

        Raises
        ------
        TypeError
            If an invalid format is passed for `file_format`.
        ValueError
            If `size` is specified but is not a power of two or not between 16 and 4096.
        RuntimeError
            If [`hikari.presences.ActivityAssets.small_image`][] points towards an unknown asset type.
        """
        return self._make_asset_url(asset=self.small_image, file_format=file_format, size=size, lossless=lossless)


class ActivitySecret(structs.Model, kw_only=True):
    """The secrets used for interacting with an activity party."""

    # Secrets stay out of reprs and logs.
    __repr_fields__ = ()

    join: str | None = None
    """The secret used for joining a party, if applicable."""

    spectate: str | None = None
    """The secret used for spectating a party, if applicable."""

    match: str | None = None
    """The secret used for matching a party, if applicable."""


@typing.final
class ActivityFlag(enums.Flag):
    """Flags that describe what an activity includes.

    This can be more than one using bitwise-combinations.
    """

    INSTANCE = 1 << 0
    """Instance."""

    JOIN = 1 << 1
    """Join."""

    SPECTATE = 1 << 2
    """Spectate."""

    JOIN_REQUEST = 1 << 3
    """Join Request."""

    SYNC = 1 << 4
    """Sync."""

    PLAY = 1 << 5
    """Play."""

    PARTY_PRIVACY_FRIENDS = 1 << 6
    """Party privacy: friends only."""

    PARTY_PRIVACY_VOICE_CHANNEL = 1 << 7
    """Party privacy: voice channel only."""

    EMBEDDED = 1 << 8
    """An activity that's embedded into a voice channel."""


# TODO: add strict type checking to gateway for this type in an invariant way.
class Activity(structs.Model, kw_only=True):
    """Represents a regular activity that can be associated with a presence."""

    __repr_fields__ = ("name", "state", "type")

    name: str
    """The activity name."""

    state: str | None = None
    """The activities state, if set.

    This field can be use to set a custom status or provide more information
    on the activity.
    """

    url: str | None = None
    """The activity URL, if set.

    Only valid for [`hikari.presences.ActivityType.STREAMING`][] activities.
    """

    type: ActivityType = ActivityType.PLAYING
    """The activity type."""

    def __post_init__(self) -> None:
        # Coerce a raw type passed when constructing this by hand.
        if structs.current_context() is None:
            msgspec.structs.force_setattr(self, "type", ActivityType(self.type))

    @typing_extensions.override
    def __str__(self) -> str:
        return self.name


class RichActivity(Activity, kw_only=True):
    """Represents a rich activity that can be associated with a presence."""

    created_at: datetime.datetime
    """When this activity was added to the user's session."""

    timestamps: ActivityTimestamps | None = None
    """The timestamps for when this activity's current state will start and end, if applicable."""

    application_id: snowflakes.Snowflake | None = None
    """The ID of the application this activity is for, if applicable."""

    details: str | None = None
    """The text that describes what the activity's target is doing, if set."""

    emoji: emojis_.Emoji | None = None
    """The emoji of this activity, if it is a custom status and set."""

    party: ActivityParty | None = None
    """Information about the party associated with this activity, if set."""

    assets: ActivityAssets | None = None
    """Images and their hover over text for the activity."""

    secrets: ActivitySecret | None = None
    """Secrets for Rich Presence joining and spectating."""

    is_instance: bool | None = msgspec.field(default=None, name="instance")
    """Whether this activity is an instanced game session."""

    flags: ActivityFlag | None = None
    """Flags that describe what the activity includes, if present."""

    buttons: typing.Sequence[str] = msgspec.field(default=[])
    """A sequence of up to 2 of the button labels shown in this rich presence."""


@typing.final
class Status(str, enums.Enum):
    """The status of a member."""

    ONLINE = "online"
    """Online/green."""

    IDLE = "idle"
    """Idle/yellow."""

    DO_NOT_DISTURB = "dnd"
    """Do not disturb/red."""

    OFFLINE = "offline"
    """Offline or invisible/grey."""


class ClientStatus(structs.Model, kw_only=True):
    """The client statuses for this member."""

    desktop: Status = Status.OFFLINE
    """The status of the target user's desktop session."""

    mobile: Status = Status.OFFLINE
    """The status of the target user's mobile session."""

    web: Status = Status.OFFLINE
    """The status of the target user's web session."""

    vr: Status = Status.OFFLINE
    """The status of the target user's virtual reality session."""


class MemberPresence(structs.AppAware, kw_only=True):
    """Used to represent a guild member's presence."""

    __repr_fields__ = ("user_id", "guild_id", "visible_status")

    app: traits.RESTAware = structs.APP_FIELD
    """Client application that models may use for procedures."""

    user_id: snowflakes.Snowflake
    """The ID of the user this presence belongs to."""

    guild_id: snowflakes.Snowflake
    """The ID of the guild this presence belongs to."""

    visible_status: Status = msgspec.field(name="status")
    """This user's current status being displayed by the client."""

    activities: typing.Sequence[RichActivity]
    """All active user activities.

    You can assume the first activity is the one that the GUI Discord client
    will show.
    """

    client_status: ClientStatus
    """Platform-specific user-statuses."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.user_id == other.user_id and self.guild_id == other.guild_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.user_id, self.guild_id))

    async def fetch_user(self) -> users.User:
        """Fetch the user this presence is for.

        Returns
        -------
        hikari.users.User
            The requested user.

        Raises
        ------
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.NotFoundError
            If the user is not found.
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.fetch_user(self.user_id)

    async def fetch_member(self) -> guilds.Member:
        """Fetch the member this presence is for.

        Returns
        -------
        hikari.guilds.Member
            The requested member.

        Raises
        ------
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.NotFoundError
            If the user is not found.
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.fetch_member(self.guild_id, self.user_id)
