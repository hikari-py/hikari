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
"""Models and enums used for application commands on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "CommandChoice",
    "CommandOption",
    "CommandPermission",
    "CommandPermissionType",
    "CommandType",
    "ContextMenuCommand",
    "GuildCommandPermissions",
    "OptionType",
    "PartialCommand",
    "SlashCommand",
)

import typing

import msgspec

from hikari import applications
from hikari import channels
from hikari import locales
from hikari import permissions
from hikari import snowflakes
from hikari import traits
from hikari import undefined
from hikari.internal import enums
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    from hikari import guilds


class CommandType(int, enums.Enum):
    """The type of a command."""

    SLASH = 1
    """A text-based command."""

    USER = 2
    """A user-based command."""

    MESSAGE = 3
    """A message-based command."""


@typing.final
class OptionType(int, enums.Enum):
    """The type of a command option."""

    SUB_COMMAND = 1
    """Denotes a command option where the value will be a sub command."""

    SUB_COMMAND_GROUP = 2
    """Denotes a command option where the value will be a sub command group."""

    STRING = 3
    """Denotes a command option where the value will be a string."""

    INTEGER = 4
    """Denotes a command option where the value will be a int.

    This is range limited between -2^53 and 2^53.
    """

    BOOLEAN = 5
    """Denotes a command option where the value will be a bool."""

    USER = 6
    """Denotes a command option where the value will be resolved to a user."""

    CHANNEL = 7
    """Denotes a command option where the value will be resolved to a channel."""

    ROLE = 8
    """Denotes a command option where the value will be resolved to a role."""

    MENTIONABLE = 9
    """Denotes a command option where the value will be a snowflake ID."""

    FLOAT = 10
    """Denotes a command option where the value will be a float.

    This is range limited between -2^53 and 2^53.
    """

    ATTACHMENT = 11
    """Denotes a command option where the value will be an attachment."""


class CommandChoice(structs.Model, kw_only=True):
    """Represents the choices set for an application command's argument."""

    __repr_fields__ = ("name", "value")

    name: str
    """The choice's name (inclusively between 1-100 characters)."""

    name_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of name localizations for this command choice."""

    value: str | int | float
    """Value of the choice (up to 100 characters if a string)."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.name == other.name and self.value == other.value

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.name, self.value))


class CommandOption(structs.Model, kw_only=True):
    """Represents an application command's argument."""

    __repr_fields__ = ("type", "name")

    type: OptionType
    """The type of command option this is."""

    name: str
    r"""The command option's name.

    !!! note
        This will match the regex `^[-_\p{L}\p{N}\p{sc=Deva}\p{sc=Thai}]{1,32}$` in Unicode mode and will be
        lowercase.
    """

    description: str
    """The command option's description.

    !!! note
        This will be inclusively between 1-100 characters in length.
    """

    is_required: bool = msgspec.field(default=False, name="required")
    """Whether this command option is required."""

    choices: typing.Sequence[CommandChoice] | None = None
    """A sequence of up to (and including) 25 choices for this command.

    This will be [`None`][] if the input values for this option aren't
    limited to specific values or if it's a subcommand or subcommand-group type
    option.
    """

    options: typing.Sequence[CommandOption] | None = None
    """Sequence of up to (and including) 25 of the options for this command option."""

    channel_types: typing.Sequence[channels.ChannelType] | None = None
    """The channel types that this option will accept.

    If [`None`][], then all channel types will be accepted.
    """

    autocomplete: bool = False
    """Whether this option has autocomplete."""

    min_value: int | float | None = None
    """The minimum value permitted (inclusive).

    This will be [`int`][] if the type of the option is [`hikari.commands.OptionType.INTEGER`][]
    and [`float`][] if the type is [`hikari.commands.OptionType.FLOAT`][].
    """

    max_value: int | float | None = None
    """The maximum value permitted (inclusive).

    This will be [`int`][] if the type of the option is [`hikari.commands.OptionType.INTEGER`][]
    and [`float`][] if the type is [`hikari.commands.OptionType.FLOAT`][].
    """

    name_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of name localizations for this option."""

    description_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of description localizations for this option."""

    min_length: int | None = None
    """The minimum length permitted (inclusive).

    This is only valid for [`hikari.commands.OptionType.STRING`][],
    otherwise it will be [`None`][].
    """

    max_length: int | None = None
    """The maximum length permitted (inclusive).

    This is only valid for [`hikari.commands.OptionType.STRING`][],
    otherwise it will be [`None`][].
    """

    def _eq_key(self) -> tuple[object, ...]:
        # Localizations aren't compared.
        return (
            self.type,
            self.name,
            self.description,
            self.is_required,
            self.choices,
            self.options,
            self.channel_types,
            self.autocomplete,
            self.min_value,
            self.max_value,
            self.min_length,
            self.max_length,
        )

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self._eq_key() == other._eq_key()

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.type, self.name))


class PartialCommand(snowflakes.Unique, structs.AppAware, kw_only=True):
    """Represents any application command on Discord."""

    __repr_fields__ = ("id", "type", "application_id", "name", "default_member_permissions", "is_nsfw", "version")

    app: traits.RESTAware = structs.APP_FIELD
    """Client application that models may use for procedures."""

    id: snowflakes.Snowflake
    # <<inherited docstring from Unique>>.

    type: CommandType
    """The type of a command."""

    application_id: snowflakes.Snowflake
    """ID of the application this command belongs to."""

    name: str
    r"""The command's name.

    !!! note
        This will match the regex `^[-_\p{L}\p{N}\p{sc=Deva}\p{sc=Thai}]{1,32}$` in Unicode mode and will be
        lowercase.
    """

    default_member_permissions: permissions.Permissions
    """Member permissions necessary to utilize this command by default.

    This excludes administrators of the guild and overwrites.
    """

    is_nsfw: bool = msgspec.field(default=False, name="nsfw")
    """Whether this command is age-restricted."""

    guild_id: snowflakes.Snowflake | None
    """ID of the guild this command is in.

    This will be [`None`][] if this is a global command.
    """

    version: snowflakes.Snowflake
    """Auto-incrementing version identifier updated during substantial record changes."""

    name_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A mapping of name localizations for this command."""

    integration_types: typing.Sequence[applications.ApplicationIntegrationType] = msgspec.field(default=[])
    """The integration types allowed for this command."""

    context_types: typing.Sequence[applications.ApplicationContextType] = msgspec.field(default=[], name="contexts")
    """The context types allowed for this command."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.id == other.id and self.type == other.type

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.id, self.type))

    async def fetch_self(self) -> PartialCommand:
        """Fetch an up-to-date version of this command object.

        Returns
        -------
        PartialCommand
            Object of the fetched command.

        Raises
        ------
        hikari.errors.ForbiddenError
            If you cannot access the target command.
        hikari.errors.NotFoundError
            If the command isn't found.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.fetch_application_command(
            self.application_id, self.id, undefined.UNDEFINED if self.guild_id is None else self.guild_id
        )

    async def edit(
        self,
        *,
        name: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        description: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        options: undefined.UndefinedOr[typing.Sequence[CommandOption]] = undefined.UNDEFINED,
    ) -> PartialCommand:
        """Edit this command.

        Parameters
        ----------
        name
            The name to set for the command. Leave as [`hikari.undefined.UNDEFINED`][]
            to not change.
        description
            The description to set for the command. Leave as [`hikari.undefined.UNDEFINED`][]
            to not change.
        options
            A sequence of up to 10 options to set for this command. Leave this as
            [`hikari.undefined.UNDEFINED`][] to not change.

        Returns
        -------
        PartialCommand
            The edited command object.

        Raises
        ------
        hikari.errors.ForbiddenError
            If you cannot access the application's commands.
        hikari.errors.NotFoundError
            If the application or command isn't found.
        hikari.errors.BadRequestError
            If any of the fields that are passed have an invalid value.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.edit_application_command(
            self.application_id,
            self.id,
            undefined.UNDEFINED if self.guild_id is None else self.guild_id,
            name=name,
            description=description,
            options=options,
        )

    async def delete(self) -> None:
        """Delete this command.

        Raises
        ------
        hikari.errors.ForbiddenError
            If you cannot access the application's commands.
        hikari.errors.NotFoundError
            If the application or command isn't found.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        await self.app.rest.delete_application_command(
            self.application_id, self.id, undefined.UNDEFINED if self.guild_id is None else self.guild_id
        )

    async def fetch_guild_permissions(
        self, guild: snowflakes.SnowflakeishOr[guilds.PartialGuild], /
    ) -> GuildCommandPermissions:
        """Fetch the permissions registered for this command in a specific guild.

        Parameters
        ----------
        guild
            Object or ID of the guild to fetch the command permissions for.

        Returns
        -------
        GuildCommandPermissions
            Object of the command permissions set for the specified command.

        Raises
        ------
        hikari.errors.ForbiddenError
            If you cannot access the provided application's commands or guild.
        hikari.errors.NotFoundError
            If the provided application or command isn't found.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.fetch_application_command_permissions(
            application=self.application_id, command=self.id, guild=guild
        )

    async def set_guild_permissions(
        self, guild: snowflakes.SnowflakeishOr[guilds.PartialGuild], permissions: typing.Sequence[CommandPermission]
    ) -> GuildCommandPermissions:
        """Set permissions for this command in a specific guild.

        !!! note
            This overwrites any previously set permissions.

        Parameters
        ----------
        guild
            Object or ID of the guild to set the command permissions in.
        permissions
            Sequence of up to 10 of the permission objects to set.

        Returns
        -------
        GuildCommandPermissions
            Object of the set permissions.

        Raises
        ------
        hikari.errors.ForbiddenError
            If you cannot access the provided application's commands or guild.
        hikari.errors.NotFoundError
            If the provided application or command isn't found.
        hikari.errors.UnauthorizedError
            If you are unauthorized to make the request (invalid/missing token).
        hikari.errors.RateLimitTooLongError
            Raised in the event that a rate limit occurs that is
            longer than `max_rate_limit` when making a request.
        hikari.errors.InternalServerError
            If an internal error occurs on Discord while handling the request.
        """
        return await self.app.rest.set_application_command_permissions(
            application=self.application_id, command=self.id, guild=guild, permissions=permissions
        )


class SlashCommand(PartialCommand, kw_only=True):
    """Represents a slash command on Discord."""

    description: str
    """The command's description.

    None if this command is not a slash command.

    !!! note
        This will be inclusively between 1-100 characters in length.
    """

    description_localizations: typing.Mapping[locales.Locale, str] = msgspec.field(default={})
    """A set of description localizations for this command."""

    options: typing.Sequence[CommandOption] | None = None
    """Sequence of up to (and including) 25 of the options for this command."""


class ContextMenuCommand(PartialCommand, kw_only=True):
    """Represents a context menu command on Discord."""


class CommandPermissionType(int, enums.Enum):
    """The type of entity a command permission targets."""

    ROLE = 1
    """A command permission which toggles access for a specific role."""

    USER = 2
    """A command permission which toggles access for a specific user."""

    CHANNEL = 3
    """A command permission which toggles access in a specific channel."""


class CommandPermission(structs.Model, kw_only=True):
    """Representation of a permission which enables or disables a command for a user or role."""

    id: snowflakes.Snowflake
    """ID of the role or user this permission changes the permission's state for.

    There are some special constants for this field:

    * If equals to `guild_id`, then it applies to all members in a guild.
    * If equals to (`guild_id` - 1), then it applies to all channels in a guild.
    """

    type: CommandPermissionType
    """The entity this permission overrides the command's state for."""

    has_access: bool = msgspec.field(name="permission")
    """Whether this permission marks the target entity as having access to the command."""

    def __post_init__(self) -> None:
        # Coerce the raw values allowed when constructing this by hand.
        if structs.current_context() is None:
            msgspec.structs.force_setattr(self, "id", snowflakes.Snowflake(self.id))
            msgspec.structs.force_setattr(self, "type", CommandPermissionType(self.type))


class GuildCommandPermissions(structs.Model, kw_only=True):
    """Representation of the permissions set for a command within a guild."""

    id: snowflakes.Snowflake
    """ID of the entity these permissions apply to.

    This may be the ID of a specific command or the application ID. When this is equal
    to `application_id`, the permissions apply to all commands that do not contain
    explicit overwrites.
    """

    application_id: snowflakes.Snowflake
    """ID of the application the relevant command belongs to."""

    command_id: snowflakes.Snowflake
    """ID of the command these permissions are for."""

    guild_id: snowflakes.Snowflake
    """ID of the guild these permissions are in."""

    permissions: typing.Sequence[CommandPermission]
    """Sequence of up to (and including) 100 of the command permissions set in this guild."""
