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
"""Application and entities that are used to describe message embeds on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "Embed",
    "EmbedAuthor",
    "EmbedBuilder",
    "EmbedField",
    "EmbedFlag",
    "EmbedFooter",
    "EmbedImage",
    "EmbedMediaFlag",
    "EmbedProvider",
    "EmbedResource",
    "EmbedResourceWithProxy",
    "EmbedVideo",
)

import datetime
import textwrap
import typing
import warnings

import msgspec

from hikari import colors
from hikari import errors
from hikari import files
from hikari import undefined
from hikari.internal import deprecation
from hikari.internal import enums
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    import concurrent.futures
    from typing import Self


@typing.final
class EmbedFlag(enums.Flag):
    """Additional flags for embeds."""

    NONE = 0
    """None."""

    CONTAINS_EXPLICIT_CONTENT = 1 << 4
    """This embed's media was flagged as explicit by Discord's content scanning."""

    IS_CONTENT_INVENTORY_ENTRY = 1 << 5
    """This embed is a fallback for a reply to an activity card."""

    CONTAINS_GORE_CONTENT = 1 << 6
    """This embed's media was flagged as gore by Discord's content scanning."""

    CONTAINS_SELF_HARM_CONTENT = 1 << 7
    """This embed's media was flagged as self-harm by Discord's content scanning."""


@typing.final
class EmbedMediaFlag(enums.Flag):
    """Additional flags for embed images and videos."""

    NONE = 0
    """None."""

    IS_ANIMATED = 1 << 5
    """This image is animated."""


if typing.TYPE_CHECKING:
    _Resource: typing.TypeAlias = files.Resource[files.AsyncReader]
else:
    # `structs.dec_hook` builds a field's type from the raw value, which the abstract `files.Resource` can't do.
    # Received embeds only carry URLs, so they decode to `files.URL`; hand-built ones can hold any resource.
    _Resource = files.URL

_DEPRECATION_REMOVAL_VERSION: typing.Final[str] = "2.9.0"


class EmbedResource(structs.Model, files.Resource[files.AsyncReader], kw_only=True):
    """A base type for any resource provided in an embed.

    Resources can be downloaded and uploaded.
    """

    __repr_fields__ = ("resource",)

    resource: _Resource = msgspec.field(name="url")
    """The resource this object wraps around."""

    @property
    @typing.final
    @typing_extensions.override
    def url(self) -> str:
        """URL of this embed resource."""
        return self.resource.url

    @property
    @typing_extensions.override
    def filename(self) -> str:
        """File name of this embed resource."""
        return self.resource.filename

    @typing_extensions.override
    def stream(
        self, *, executor: concurrent.futures.Executor | None = None, head_only: bool = False
    ) -> files.AsyncReaderContextManager[files.AsyncReader]:
        """Produce a stream of data for the resource.

        Parameters
        ----------
        executor
            The executor to run in for blocking operations.
            If [`None`][], then the default executor is used for the
            current event loop.
        head_only
            If [`True`][], then the implementation may only retrieve
            HEAD information if supported. This currently only has
            any effect for web requests.
        """
        return self.resource.stream(executor=executor, head_only=head_only)


class EmbedResourceWithProxy(EmbedResource, kw_only=True):
    """Resource with a corresponding proxied element."""

    proxy_resource: _Resource | None = msgspec.field(default=None, name="proxy_url")
    """The proxied version of the resource, or [`None`][] if not present.

    !!! note
        This field cannot be set by bots or webhooks while sending an embed
        and will be ignored during serialization. Expect this to be
        populated on any received embed attached to a message event.
    """

    @property
    @typing.final
    def proxy_url(self) -> str | None:
        """Proxied URL of this embed resource if applicable, else [`None`][]."""
        return self.proxy_resource.url if self.proxy_resource else None

    @property
    @typing.final
    def proxy_filename(self) -> str | None:
        """File name of the proxied version of this embed resource if applicable, else [`None`][]."""
        return self.proxy_resource.filename if self.proxy_resource else None


class EmbedFooter(structs.Model, kw_only=True):
    """Represents an embed footer."""

    # Discord says this is never None. We know that is invalid because Discord.py
    # sets it to None. Seems like undocumented behaviour again.
    text: str | None = None
    """The footer text, or [`None`][] if not present."""

    icon: EmbedResourceWithProxy | None = None
    """The URL of the footer icon, or [`None`][] if not present."""


class EmbedImage(EmbedResourceWithProxy, kw_only=True):
    """Represents an embed image."""

    height: int | None = None
    """The height of the image, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization. Expect this to be populated on
        any received embed attached to a message event.
    """

    width: int | None = None
    """The width of the image, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization. Expect this to be populated on
        any received embed attached to a message event.
    """

    placeholder: str | None = None
    """A thumbhash placeholder of the media, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """

    placeholder_version: int | None = None
    """The version of the placeholder, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """

    flags: EmbedMediaFlag = EmbedMediaFlag.NONE
    """The flags of the media.

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """


class EmbedVideo(EmbedResourceWithProxy, kw_only=True):
    """Represents an embed video.

    !!! note
        This object cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization. Expect this to be populated on
        any received embed attached to a message event with a video attached.

        **Therefore, you should never need to initialize an instance of this
        class yourself.**
    """

    height: int | None = None
    """The height of the video."""

    width: int | None = None
    """The width of the video."""

    placeholder: str | None = None
    """A thumbhash placeholder of the media, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """

    placeholder_version: int | None = None
    """The version of the placeholder, if present and known, otherwise [`None`][].

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """

    flags: EmbedMediaFlag = EmbedMediaFlag.NONE
    """The flags of the media.

    !!! note
        This field cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization.
    """


class EmbedProvider(structs.Model, kw_only=True):
    """Represents an embed provider.

    !!! note
        This object cannot be set by bots or webhooks while sending an embed and
        will be ignored during serialization. Expect this to be populated on
        any received embed attached to a message event provided by an external
        source.

        **Therefore, you should never need to initialize an instance of this
        class yourself.**
    """

    name: str | None = None
    """The name of the provider."""

    url: str | None = None
    """The URL of the provider."""


class EmbedAuthor(structs.Model, kw_only=True):
    """Represents an author of an embed."""

    __repr_fields__ = ("name", "url")

    name: str | None = None
    """The name of the author, or [`None`][] if not specified."""

    url: str | None = None
    """The URL that the author's name should act as a hyperlink to.

    This may be [`None`][] if no hyperlink on the author's name is specified.
    """

    icon: EmbedResourceWithProxy | None = None
    """The author's icon, or [`None`][] if not present."""


class EmbedField(structs.Model, kw_only=True):
    """Represents a field in a embed."""

    name: str
    """The name of the field."""

    value: str
    """The value of the field."""

    inline: bool = False
    """Whether the field should display inline. Same as [`hikari.embeds.EmbedField.is_inline`][]."""

    @property
    def is_inline(self) -> bool:
        """Whether the field should display inline.

        Defaults to [`False`][].
        """
        return self.inline


def _warn_naive_datetime() -> None:
    message = textwrap.dedent(
        """
        You forgot to set a timezone on the timestamp you just set in an embed!

        Hikari converts all datetime objects to UTC (GMT+0) internally, since
        Discord expects all timestamps to be provided using UTC. This means
        that failing to set a timezone may result in bugs where the time appears
        to be incorrectly offset by several hours.

        To avoid this, you should tell the datetime to use the system timezone
        explicitly, or specify a timezone when creating your datetime object.
        Hikari will detect this and perform the correct conversion for you.

          timestamp = datetime.datetime.now().astimezone()
          # or
          timestamp = datetime.datetime.now(tz=datetime.UTC)

        NOTE: datetime.utcnow WILL NOT WORK CORRECTLY WITH THIS IMPLEMENTATION.

        Relying on timezone-naive datetimes may be deprecated and result in
        an error in future releases.

        The offending line of code causing this warning was:"""
    )

    warnings.warn(message, category=errors.HikariWarning, stacklevel=3)


def _total_length(embed: Embed | EmbedBuilder) -> int:
    total = len(embed.title or "") + len(embed.description or "")

    for field in embed.fields:
        total += len(field.name) + len(field.value)

    if embed.footer and embed.footer.text:
        total += len(embed.footer.text)

    if embed.author and embed.author.name:
        total += len(embed.author.name)

    return total


if typing.TYPE_CHECKING:
    _EmbedMeta = structs.ABCStructMeta
else:

    class _EmbedMeta(structs.ABCStructMeta):
        # Struct types can't define __init__, so the deprecated `colour=` alias is handled here.
        def __call__(
            cls,  # noqa: N805 - metaclass method
            *args: object,
            colour: colors.Colorish | None = None,
            **kwargs: object,
        ) -> object:
            if colour is not None:
                deprecation.warn_deprecated(
                    "Embed(colour=...)",
                    removal_version=_DEPRECATION_REMOVAL_VERSION,
                    additional_info="Use 'color' instead, or build the embed with 'EmbedBuilder'.",
                    quote=False,
                )
                if kwargs.get("color") is not None:
                    msg = "Please provide one of color or colour to Embed(). Do not pass both."
                    raise TypeError(msg)

                kwargs["color"] = colour

            return super().__call__(*args, **kwargs)


class Embed(structs.Model, metaclass=_EmbedMeta, kw_only=True):
    """Represents an embed received from Discord.

    Embeds are read-only. Use [`hikari.embeds.EmbedBuilder`][] to build one to send, or
    [`hikari.embeds.EmbedBuilder.from_embed`][] to edit a copy of a received one. A received
    embed can also be sent as is.

    !!! deprecated 2.7.1
        The builder methods on this class (`set_author`, `add_field`, etc.) are deprecated:
        use [`hikari.embeds.EmbedBuilder`][] instead. Since embeds can no longer be changed,
        they return a new [`hikari.embeds.EmbedBuilder`][] with the change applied and leave
        this embed unchanged. Chained calls keep working, but calling them without using the
        returned value no longer changes anything.
    """

    __repr_fields__ = ("title", "color", "timestamp")

    title: str | None = None
    """The title of the embed, or [`None`][] if not set."""

    description: str | None = None
    """The description of the embed, or [`None`][] if not set."""

    url: str | None = None
    """The URL of the embed title, or [`None`][] if not set."""

    color: colors.Color | None = None
    """The colour of the embed, or [`None`][] if not set."""

    timestamp: datetime.datetime | None = None
    """The timestamp of the embed, or [`None`][] if not set.

    !!! warning
        Passing a timezone-naive datetime when constructing this by hand raises a warning
        and interprets it as using the system's current timezone. See
        [`hikari.embeds.EmbedBuilder.timestamp`][] for details.
    """

    image: EmbedImage | None = None
    """The image of the embed, or [`None`][] if not set."""

    thumbnail: EmbedImage | None = None
    """The thumbnail of the embed, or [`None`][] if not set."""

    video: EmbedVideo | None = None
    """The video of the embed, or [`None`][] if not set.

    !!! note
        This object cannot be set by bots or webhooks while sending an embed
        and will be ignored during serialization.
    """

    author: EmbedAuthor | None = None
    """The author of the embed, or [`None`][] if not set."""

    provider: EmbedProvider | None = None
    """The provider of the embed, or [`None`][] if not set.

    !!! note
        This object cannot be set by bots or webhooks while sending an embed
        and will be ignored during serialization.
    """

    footer: EmbedFooter | None = None
    """The footer of the embed, or [`None`][] if not set."""

    fields: typing.Sequence[EmbedField] = msgspec.field(default=[])
    """The fields of the embed."""

    flags: EmbedFlag = EmbedFlag.NONE
    """The flags of the embed.

    !!! note
        Flags cannot be set by bots or webhooks while sending an embed.
        Content scanning can finish after the message was sent, so the
        `CONTAINS_*` flags may only show up in a later message update.
    """

    def __post_init__(self) -> None:
        # Decoded values are already typed; coerce the raw ones allowed when constructing this by hand.
        if structs.current_context() is not None:
            return

        if self.color is not None:
            msgspec.structs.force_setattr(self, "color", colors.Color.of(self.color))

        if self.timestamp is not None and self.timestamp.tzinfo is None:
            _warn_naive_datetime()
            msgspec.structs.force_setattr(self, "timestamp", self.timestamp.astimezone())

    @property
    def colour(self) -> colors.Color | None:
        """Alias of [`hikari.embeds.Embed.color`][]."""
        return self.color

    def total_length(self) -> int:
        """Get the total character count of the embed.

        Returns
        -------
        int
            The total character count of this embed, including title, description,
            fields, footer, and author combined.
        """
        return _total_length(self)

    def _deprecated_builder(self, method: str) -> EmbedBuilder:
        deprecation.warn_deprecated(
            f"Embed.{method}",
            removal_version=_DEPRECATION_REMOVAL_VERSION,
            additional_info=(
                f"Use 'EmbedBuilder.{method}' instead. Embed is read-only now, so this returns a new "
                "EmbedBuilder with the change applied and leaves this embed unchanged."
            ),
            stack_level=4,
        )
        return EmbedBuilder.from_embed(self)

    @deprecation.deprecated("Use 'EmbedBuilder.set_author' instead.")
    def set_author(
        self, *, name: str | None = None, url: str | None = None, icon: files.Resourceish | None = None
    ) -> EmbedBuilder:
        """Return a builder copy of this embed with the author set.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.set_author`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("set_author").set_author(name=name, url=url, icon=icon)

    @deprecation.deprecated("Use 'EmbedBuilder.set_footer' instead.")
    def set_footer(self, text: str | None, *, icon: files.Resourceish | None = None) -> EmbedBuilder:
        """Return a builder copy of this embed with the footer set.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.set_footer`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("set_footer").set_footer(text, icon=icon)

    @deprecation.deprecated("Use 'EmbedBuilder.set_image' instead.")
    def set_image(self, image: files.Resourceish | None = None, /) -> EmbedBuilder:
        """Return a builder copy of this embed with the image set.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.set_image`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("set_image").set_image(image)

    @deprecation.deprecated("Use 'EmbedBuilder.set_thumbnail' instead.")
    def set_thumbnail(self, image: files.Resourceish | None = None, /) -> EmbedBuilder:
        """Return a builder copy of this embed with the thumbnail set.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.set_thumbnail`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("set_thumbnail").set_thumbnail(image)

    @deprecation.deprecated("Use 'EmbedBuilder.add_field' instead.")
    def add_field(self, name: str | None = None, value: str | None = None, *, inline: bool = False) -> EmbedBuilder:
        """Return a builder copy of this embed with a field added.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.add_field`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("add_field").add_field(name, value, inline=inline)

    @deprecation.deprecated("Use 'EmbedBuilder.edit_field' instead.")
    def edit_field(
        self,
        index: int,
        name: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        value: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        /,
        *,
        inline: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
    ) -> EmbedBuilder:
        """Return a builder copy of this embed with a field edited.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.edit_field`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("edit_field").edit_field(index, name, value, inline=inline)

    @deprecation.deprecated("Use 'EmbedBuilder.remove_field' instead.")
    def remove_field(self, index: int, /) -> EmbedBuilder:
        """Return a builder copy of this embed with a field removed.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.remove_field`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("remove_field").remove_field(index)

    @deprecation.deprecated("Use 'EmbedBuilder.clear_fields' instead.")
    def clear_fields(self) -> EmbedBuilder:
        """Return a builder copy of this embed without fields.

        !!! deprecated 2.7.1
            Use [`hikari.embeds.EmbedBuilder.clear_fields`][] instead.
            This no longer changes this embed.
        """
        return self._deprecated_builder("clear_fields").clear_fields()


def _ensure_embed_resource(resource: files.Resourceish) -> files.Resource[files.AsyncReader]:
    if isinstance(resource, EmbedResource):
        return resource.resource

    return files.ensure_resource(resource)


class EmbedBuilder:  # noqa: PLW1641 - No __hash__
    """A mutable builder for an embed to send."""

    __slots__: typing.Sequence[str] = (
        "_author",
        "_color",
        "_description",
        "_fields",
        "_flags",
        "_footer",
        "_image",
        "_provider",
        "_thumbnail",
        "_timestamp",
        "_title",
        "_url",
        "_video",
    )

    @classmethod
    def from_embed(cls, embed: Embed, /) -> Self:
        """Build an editable copy of an embed, for example one received from Discord.

        Parameters
        ----------
        embed
            The embed to copy.

        Returns
        -------
        EmbedBuilder
            The new builder.
        """
        builder = cls(
            title=embed.title,
            description=embed.description,
            url=embed.url,
            color=embed.color,
            timestamp=embed.timestamp,
        )
        builder._image = embed.image
        builder._thumbnail = embed.thumbnail
        builder._video = embed.video
        builder._author = embed.author
        builder._provider = embed.provider
        builder._footer = embed.footer
        builder._fields = list(embed.fields) or None
        builder._flags = embed.flags
        return builder

    def __init__(
        self,
        *,
        title: str | None = None,
        description: str | None = None,
        url: str | None = None,
        color: colors.Colorish | None = None,
        colour: colors.Colorish | None = None,
        timestamp: datetime.datetime | None = None,
    ) -> None:
        if color is not None and colour is not None:
            msg = "Please provide one of color or colour to EmbedBuilder(). Do not pass both."
            raise TypeError(msg)

        if colour is not None:
            color = colour

        self._color = colors.Color.of(color) if color is not None else None

        if timestamp is not None and timestamp.tzinfo is None:
            _warn_naive_datetime()
            timestamp = timestamp.astimezone()

        self._timestamp = timestamp

        self._title = title
        self._description = description
        self._url = url
        self._author: EmbedAuthor | None = None
        self._image: EmbedImage | None = None
        self._video: EmbedVideo | None = None
        self._provider: EmbedProvider | None = None
        self._thumbnail: EmbedImage | None = None
        self._footer: EmbedFooter | None = None
        self._flags = EmbedFlag.NONE

        # More boilerplate to allow this to be optional, but saves a useless list on every embed
        # when we don't always need it.
        self._fields: typing.MutableSequence[EmbedField] | None = None

    @property
    def title(self) -> str | None:
        """Return the title of the embed.

        This will be [`None`][] if not set.
        """
        return self._title

    @title.setter
    def title(self, value: str | None) -> None:
        self._title = value

    @property
    def description(self) -> str | None:
        """Return the description of the embed.

        This will be [`None`][] if not set.
        """
        return self._description

    @description.setter
    def description(self, value: str | None) -> None:
        self._description = value

    @property
    def url(self) -> str | None:
        """Return the URL of the embed title.

        This will be [`None`][] if not set.
        """
        return self._url

    @url.setter
    def url(self, value: str | None) -> None:
        self._url = value

    @property
    def color(self) -> colors.Color | None:
        """Return the colour of the embed.

        This will be [`None`][] if not set.
        """
        return self._color

    # As a note, MYPY currently complains about setting embed.color to a Colourish value which isn't explicitly Color.
    # see https://github.com/python/mypy/issues/3004
    @color.setter
    def color(self, value: colors.Colorish | None) -> None:
        self._color = colors.Color.of(value) if value is not None else None

    # Alias.
    @property
    def colour(self) -> colors.Color | None:
        """Alias of [`hikari.colors.Color`][]."""
        return self._color

    # Alias.
    # As a note, MYPY currently complains about setting embed.color to a Colourish value which isn't explicitly Color.
    # see https://github.com/python/mypy/issues/3004
    @colour.setter
    def colour(self, value: colors.Colorish | None) -> None:
        self._color = colors.Color.of(value) if value is not None else None

    @property
    def timestamp(self) -> datetime.datetime | None:
        """Return the timestamp of the embed.

        This will be [`None`][] if not set.

        !!! warning
            Setting a non-timezone-aware datetime will result in a warning
            being raised. This is done due to potential confusion caused by
            Discord requiring a UTC timestamp for this field. Any non-timezone
            aware timestamp is interpreted as using the system's current
            timezone instead. Thus, using [`datetime.datetime.utcnow`][] will
            result in a potentially incorrect timezone being set.

            To generate a timezone aware timestamp, use one of the following
            snippets:

            ```py
            # Use UTC.
            >>> datetime.datetime.now(tz=datetime.UTC)
            datetime.datetime(2020, 6, 5, 18, 29, 56, 424744, tzinfo=datetime.timezone.utc)

            # Use your current timezone.
            >>> datetime.datetime.now().astimezone()
            datetime.datetime(2020, 7, 7, 8, 57, 9, 775328, tzinfo=..., 'BST'))
            ```

            By specifying a timezone, Hikari can automatically adjust the given
            time to UTC without you needing to think about it.

            You can generate a timezone-aware timestamp instead of a timezone-naive
            one by specifying a timezone. Hikari will detect any difference in
            timezone if the timestamp is non timezone-naive and fix it for you:

            ```py
            # I am British, and it is June, so we are in daylight saving
            # (UTC+1 or GMT+1, specifically).
            >>> import datetime

            # This is timezone naive, notice no timezone in the repr that
            # gets printed. This is no good to us, as Discord will interpret it
            # as being in the future!
            >>> datetime.datetime.now()
            datetime.datetime(2020, 6, 5, 19, 29, 48, 281716)

            # Instead, this is a timezone-aware timestamp, and we can use this
            # correctly. This will always return the current time in UTC.
            >>> datetime.datetime.now(tz=datetime.UTC)
            datetime.datetime(2020, 6, 5, 18, 29, 56, 424744, tzinfo=datetime.timezone.utc)

            # We could instead use a custom timezone. Since the timezone is
            # explicitly specified, Hikari will convert it to UTC for you when
            # you send the embed.
            >>> ...
            ```

            A library on PyPI called [tzlocal](https://pypi.org/project/tzlocal/)
            also exists that may be useful to you if you need to get your local
            timezone for any reason:

            ```py
            >>> import datetime
            >>> import tzlocal

            # Naive datetime that will show the wrong time on Discord.
            >>> datetime.datetime.now()
            datetime.datetime(2020, 6, 5, 19, 33, 21, 329950)

            # Timezone-aware datetime that uses my local timezone correctly.
            >>> datetime.datetime.now(tz=tzlocal.get_localzone())
            datetime.datetime(2020, 6, 5, 19, 33, 40, 967939, tzinfo=<DstTzInfo 'Europe/London' BST+1:00:00 DST>)

            # Changing timezones.
            >>> dt = datetime.datetime.now(tz=datetime.UTC)
            >>> print(dt)
            datetime.datetime(2020, 6, 5, 18, 38, 27, 863990, tzinfo=datetime.timezone.utc)
            >>> dt.astimezone(tzlocal.get_localzone())
            datetime.datetime(2020, 6, 5, 19, 38, 27, 863990, tzinfo=<DstTzInfo 'Europe/London' BST+1:00:00 DST>)
            ```

            ...this is not required, but you may find it more useful if using the
            timestamps in debug logs, for example.
        """
        return self._timestamp

    @timestamp.setter
    def timestamp(self, value: datetime.datetime | None) -> None:
        if value is not None and value.tzinfo is None:
            _warn_naive_datetime()
            value = value.astimezone()

        self._timestamp = value

    @property
    def footer(self) -> EmbedFooter | None:
        """Return the footer of the embed.

        Will be [`None`][] if not set.
        """
        return self._footer

    @property
    def image(self) -> EmbedImage | None:
        """Return the image set in the embed.

        Will be [`None`][] if not set.

        !!! note
            Use [`hikari.embeds.EmbedBuilder.set_image`][] to update this value.
        """
        return self._image

    @property
    def thumbnail(self) -> EmbedImage | None:
        """Return the thumbnail set in the embed.

        Will be [`None`][] if not set.

        !!! note
            Use [`hikari.embeds.EmbedBuilder.set_thumbnail`][] to update this value.
        """
        return self._thumbnail

    @property
    def flags(self) -> EmbedFlag:
        """Return the flags of the embed.

        !!! note
            Flags cannot be set by bots or webhooks while sending an embed.
            Content scanning can finish after the message was sent, so the
            `CONTAINS_*` flags may only show up in a later message update.
        """
        return self._flags

    @property
    def video(self) -> EmbedVideo | None:
        """Return the video to show in the embed.

        Will be [`None`][] if not set.

        !!! note
            This object cannot be set by bots or webhooks while sending an embed
            and will be ignored during serialization. Expect this to be
            populated on any received embed attached to a message event with a
            video attached.
        """
        return self._video

    @property
    def provider(self) -> EmbedProvider | None:
        """Return the provider to show in the embed.

        Will be [`None`][] if not set.

        !!! note
            This object cannot be set by bots or webhooks while sending an embed
            and will be ignored during serialization. Expect this to be
            populated on any received embed attached to a message event with a
            custom provider set.
        """
        return self._provider

    @property
    def author(self) -> EmbedAuthor | None:
        """Return the author to show in the embed.

        Will be [`None`][] if not set.

        !!! note
            Use [`hikari.embeds.EmbedBuilder.set_author`][] to update this value.
        """
        return self._author

    @property
    def fields(self) -> typing.Sequence[EmbedField]:
        """Return the sequence of fields in the embed.

        !!! note
            Use [`hikari.embeds.EmbedBuilder.add_field`][] to add a new field,
            [`hikari.embeds.EmbedBuilder.edit_field`][] to edit an existing field, or
            [`hikari.embeds.EmbedBuilder.remove_field`][] to remove a field.
        """
        return self._fields or []

    def set_author(
        self, *, name: str | None = None, url: str | None = None, icon: files.Resourceish | None = None
    ) -> Self:
        """Set the author of this embed.

        Parameters
        ----------
        name
            The optional name of the author.
        url
            The optional URL of the author.
        icon
            The optional image to show next to the embed author.

            This can be many different things, to aid in convenience.

            - If [`None`][], nothing is set.
            - If a [`pathlib.PurePath`][] or [`str`][] to a valid URL, the URL
                is linked to directly.
            - Subclasses of [`hikari.files.WebResource`][] such as
                [`hikari.files.URL`][],
                [`hikari.messages.Attachment`][],
                [`hikari.emojis.Emoji`][],
                [`hikari.embeds.EmbedResource`][], etc will have their URL linked to directly.
                this field.
            - If a [`hikari.files.Bytes`][] is passed, or a [`str`][]
                that contains a valid data URI is passed, then this is uploaded
                as an attachment and linked into the embed.
            - If a [`hikari.files.File`][], [`pathlib.PurePath`][] or
                [`str`][] that is an absolute or relative path to a file
                on your file system is passed, then this resource is uploaded
                as an attachment using non-blocking code internally and linked
                into the embed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        if name is None and url is None and icon is None:
            self._author = None
        else:
            real_icon = EmbedResourceWithProxy(resource=_ensure_embed_resource(icon)) if icon is not None else None
            self._author = EmbedAuthor(name=name, url=url, icon=real_icon)
        return self

    def set_footer(self, text: str | None, *, icon: files.Resourceish | None = None) -> Self:
        """Set the footer of this embed.

        Parameters
        ----------
        text
            The mandatory text string to set in the footer.
            If [`None`][], the footer is removed.
        icon
            The optional image to show next to the embed footer.

            This can be many different things, to aid in convenience.

            - If [`None`][], nothing is set.
            - If a [`pathlib.PurePath`][] or [`str`][] to a valid URL, the URL
                is linked to directly.
            - Subclasses of [`hikari.files.WebResource`][] such as
                [`hikari.files.URL`][],
                [`hikari.messages.Attachment`][],
                [`hikari.emojis.Emoji`][],
                [`hikari.embeds.EmbedResource`][], etc. will have their URL linked to directly.
                this field.
            - If a [`hikari.files.Bytes`][] is passed, or a [`str`][]
                that contains a valid data URI is passed, then this is uploaded
                as an attachment and linked into the embed.
            - If a [`hikari.files.File`][], [`pathlib.PurePath`][] or
                [`str`][] that is an absolute or relative path to a file
                on your file system is passed, then this resource is uploaded
                as an attachment using non-blocking code internally and linked
                into the embed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        if text is None:
            if icon is not None:
                msg = (
                    "Cannot specify footer text in embed to be None while setting a non-None icon. "
                    "Set some textual content in order to use a footer icon."
                )
                raise TypeError(msg)

            self._footer = None
        else:
            real_icon = EmbedResourceWithProxy(resource=_ensure_embed_resource(icon)) if icon is not None else None
            self._footer = EmbedFooter(icon=real_icon, text=text)
        return self

    def set_image(self, image: files.Resourceish | None = None, /) -> Self:
        """Set the image on this embed.

        Parameters
        ----------
        image
            The optional resource to show for the embed image.

            This can be many different things, to aid in convenience.

            - If [`None`][], nothing is set.
            - If a [`pathlib.PurePath`][] or [`str`][] to a valid URL, the URL
                is linked to directly.
            - Subclasses of [`hikari.files.WebResource`][] such as
                [`hikari.files.URL`][],
                [`hikari.messages.Attachment`][],
                [`hikari.emojis.Emoji`][],
                [`hikari.embeds.EmbedResource`][], etc will have their URL linked to directly.
                this field.
            - If a [`hikari.files.Bytes`][] is passed, or a [`str`][]
                that contains a valid data URI is passed, then this is uploaded
                as an attachment and linked into the embed.
            - If a [`hikari.files.File`][], [`pathlib.PurePath`][] or
                [`str`][] that is an absolute or relative path to a file
                on your file system is passed, then this resource is uploaded
                as an attachment using non-blocking code internally and linked
                into the embed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        if image is not None:
            self._image = EmbedImage(resource=_ensure_embed_resource(image))
        else:
            self._image = None

        return self

    def set_thumbnail(self, image: files.Resourceish | None = None, /) -> Self:
        """Set the image on this embed.

        Parameters
        ----------
        image
            The optional resource to show for the embed thumbnail.

            This can be many different things, to aid in convenience.

            - If [`None`][], nothing is set.
            - If a [`pathlib.PurePath`][] or [`str`][] to a valid URL, the URL
                is linked to directly.
            - Subclasses of [`hikari.files.WebResource`][] such as
                [`hikari.files.URL`][],
                [`hikari.messages.Attachment`][],
                [`hikari.emojis.Emoji`][],
                [`hikari.embeds.EmbedResource`][], etc will have their URL linked to directly.
            - If a [`hikari.files.Bytes`][] is passed, or a [`str`][]
                that contains a valid data URI is passed, then this is uploaded
                as an attachment and linked into the embed.
            - If a [`hikari.files.File`][], [`pathlib.PurePath`][] or
                [`str`][] that is an absolute or relative path to a file
                on your file system is passed, then this resource is uploaded
                as an attachment using non-blocking code internally and linked
                into the embed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        if image is not None:
            self._thumbnail = EmbedImage(resource=_ensure_embed_resource(image))
        else:
            self._thumbnail = None

        return self

    def add_field(self, name: str | None = None, value: str | None = None, *, inline: bool = False) -> Self:
        """Add a new field to this embed.

        Parameters
        ----------
        name
            The field name.
        value
            The field value.
        inline
            If [`True`][], the embed field may be shown "inline" on some
            Discord clients with other fields. If [`False`][], it is always placed
            on a separate line. This will default to [`False`][].

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        if self._fields is None:
            self._fields = []
        if name is None:
            name = ""
        if value is None:
            value = ""
        self._fields.append(EmbedField(name=name, value=value, inline=inline))
        return self

    def edit_field(
        self,
        index: int,
        name: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        value: undefined.UndefinedOr[str] = undefined.UNDEFINED,
        /,
        *,
        inline: undefined.UndefinedOr[bool] = undefined.UNDEFINED,
    ) -> Self:
        """Edit an existing field on this embed.

        Parameters
        ----------
        index
            The index of the field to edit.
        name
            The new field name to use. If left to the default ([`hikari.undefined.UNDEFINED`][]),
            then it will not be changed.
        value
            The new field value to use. If left to the default ([`hikari.undefined.UNDEFINED`][]),
            then it will not be changed.
        inline
            [`True`][] to inline the field, or [`False`][] to force
            it to be on a separate line. If left to the default ([`hikari.undefined.UNDEFINED`][]),
            then it will not be changed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.

        Raises
        ------
        IndexError
            Raised if the index is greater than `len(embed.fields) - 1` or
            less than `-len(embed.fields)`
        """
        if not self._fields:
            raise IndexError(index)

        field = self._fields[index]
        self._fields[index] = EmbedField(
            name=field.name if name is undefined.UNDEFINED else name,
            value=field.value if value is undefined.UNDEFINED else value,
            inline=field.inline if inline is undefined.UNDEFINED else inline,
        )
        return self

    def remove_field(self, index: int, /) -> Self:
        """Remove an existing field from this embed.

        Parameters
        ----------
        index
            The index of the embed field to remove.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.

        Raises
        ------
        IndexError
            Raised if the index is greater than `len(embed.fields) - 1` or
            less than `-len(embed.fields)`
        """
        if self._fields:
            del self._fields[index]
        if not self._fields:
            self._fields = None
        return self

    def clear_fields(self) -> Self:
        """Remove all existing fields from this embed.

        Returns
        -------
        EmbedBuilder
            This builder. Allows for call chaining.
        """
        self._fields = None
        return self

    @typing_extensions.override
    def __repr__(self) -> str:
        return f"EmbedBuilder(title={self.title}, color={self.color}, timestamp={self.timestamp})"

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if isinstance(other, type(self)):
            for attrsib in self.__slots__:
                if getattr(self, attrsib) != getattr(other, attrsib):
                    break
            else:
                return True
        return False

    def total_length(self) -> int:
        """Get the total character count of the embed.

        Returns
        -------
        int
            The total character count of this embed, including title, description,
            fields, footer, and author combined.
        """
        return _total_length(self)
