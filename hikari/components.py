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
"""Application and entities that are used to describe components on Discord."""

from __future__ import annotations

__all__: typing.Sequence[str] = (
    "ActionRowComponent",
    "ButtonComponent",
    "ButtonStyle",
    "ChannelSelectMenuComponent",
    "ComponentType",
    "ContainerComponent",
    "ContainerTypesT",
    "ContentScanFlag",
    "FileComponent",
    "InteractiveButtonTypes",
    "InteractiveButtonTypesT",
    "MediaGalleryComponent",
    "MediaGalleryItem",
    "MediaLoadingType",
    "MediaResource",
    "MediaResourceFlag",
    "MessageActionRowComponent",
    "MessageComponentTypesT",
    "ModalActionRowComponent",
    "ModalComponentTypesT",
    "PartialComponent",
    "SectionComponent",
    "SelectMenuComponent",
    "SelectMenuOption",
    "SeparatorComponent",
    "SpacingType",
    "TextDisplayComponent",
    "TextInputComponent",
    "TextInputStyle",
    "TextSelectMenuComponent",
    "ThumbnailComponent",
    "TopLevelComponentTypesT",
)

import typing

import msgspec

from hikari import channels
from hikari import colors
from hikari import emojis
from hikari import files
from hikari import undefined
from hikari.internal import enums
from hikari.internal import structs
from hikari.internal import typing_extensions

if typing.TYPE_CHECKING:
    import concurrent.futures


@typing.final
class ComponentType(int, enums.Enum):
    """Types of components found within Discord."""

    ACTION_ROW = 1
    """A non-interactive container component for other types of components.

    !!! note
        As of writing this can only contain one component type.
    """

    BUTTON = 2
    """A button component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    TEXT_SELECT_MENU = 3
    """A text select component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    TEXT_INPUT = 4
    """A text input component.

    !!! note
        This component may only be used inside a modal container.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    USER_SELECT_MENU = 5
    """A user select component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    ROLE_SELECT_MENU = 6
    """A role select component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    MENTIONABLE_SELECT_MENU = 7
    """A mentionable (users and roles) select component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    CHANNEL_SELECT_MENU = 8
    """A channel select component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.ACTION_ROW`][].
    """

    SECTION = 9
    """A section component.

    !!! note
        As this is a container component it can never be contained within another
        component and therefore will always be top-level.
    """

    TEXT_DISPLAY = 10
    """A text display component."""

    THUMBNAIL = 11
    """A thumbnail component.

    !!! note
        This cannot be top-level and must be within a container component such
        as [`hikari.components.ComponentType.SECTION`][].
    """

    MEDIA_GALLERY = 12
    """A media gallery component."""

    FILE = 13
    """A file component."""

    SEPARATOR = 14
    """A separator component."""

    CONTAINER = 17
    """A container component.

    !!! note
        As this is a container component it can never be contained within another
        component and therefore will always be top-level.
    """


@typing.final
class ButtonStyle(int, enums.Enum):
    """Enum of the available button styles.

    More information, such as how these look, can be found at
    https://discord.com/developers/docs/interactions/message-components#button-object-button-styles
    """

    PRIMARY = 1
    """A blurple "call to action" button."""

    SECONDARY = 2
    """A grey neutral button."""

    SUCCESS = 3
    """A green button."""

    DANGER = 4
    """A red button (usually indicates a destructive action)."""

    LINK = 5
    """A grey button which navigates to a URL.

    !!! warning
        Unlike the other button styles, clicking this one will not trigger an
        interaction and custom_id shouldn't be included for this style.
    """

    PREMIUM = 6
    """A button that will link to a specific SKU item.

    !!! warning
        Unlike the other button styles, clicking this one will not trigger an
        interaction and custom_id shouldn't be included for this style.
    """


@typing.final
class TextInputStyle(int, enums.Enum):
    """A text input style."""

    SHORT = 1
    """Intended for short single-line text."""

    PARAGRAPH = 2
    """Intended for much longer inputs."""


@typing.final
class SpacingType(int, enums.Enum):
    """Spacing Type.

    The type of spacing for a [SeparatorComponent][]
    """

    SMALL = 1
    """A small separator."""

    LARGE = 2
    """A large separator."""


@typing.final
class MediaLoadingType(int, enums.Enum):
    """Media loading type."""

    UNKNOWN = 0
    """Media is in an unknown loading state."""

    LOADING = 1
    """Media is loading."""

    LOADED_SUCCESS = 2
    """Media has successfully loaded."""

    LOADED_NOT_FOUND = 3
    """Media was not found."""


@typing.final
class MediaResourceFlag(enums.Flag):
    """Additional flags for media resources."""

    NONE = 0
    """None."""

    IS_ANIMATED = 1 << 0
    """This image is animated."""


@typing.final
class ContentScanFlag(enums.Flag):
    """Results of Discord's content scanning of a media resource."""

    NONE = 0
    """None."""

    IS_EXPLICIT_CONTENT = 1 << 0
    """This media was flagged as explicit."""

    IS_GORE_CONTENT = 1 << 1
    """This media was flagged as gore."""

    IS_SELF_HARM_CONTENT = 1 << 2
    """This media was flagged as self-harm."""


class PartialComponent(structs.Model, kw_only=True):
    """Base class for all component entities.

    Concrete components are tagged on `type`, so whole component trees decode in one pass.
    """

    type: ComponentType
    """The type of component this is."""

    id: int
    """The ID of the interaction."""


AllowedComponentsT = typing.TypeVar("AllowedComponentsT", bound="PartialComponent")


class ActionRowComponent(
    PartialComponent,
    typing.Generic[AllowedComponentsT],
    kw_only=True,
    tag_field="type",
    tag=ComponentType.ACTION_ROW.value,
):
    """Represents a row of components."""

    type: ComponentType = structs.tag_type_field(ComponentType.ACTION_ROW)

    components: typing.Sequence[AllowedComponentsT]
    """Sequence of the components contained within this row."""

    @typing.overload
    def __getitem__(self, index: int, /) -> PartialComponent: ...

    @typing.overload
    def __getitem__(self, slice_: slice, /) -> typing.Sequence[AllowedComponentsT]: ...

    def __getitem__(self, index_or_slice: int | slice, /) -> PartialComponent | typing.Sequence[AllowedComponentsT]:
        return self.components[index_or_slice]

    def __iter__(self) -> typing.Iterator[AllowedComponentsT]:
        return iter(self.components)

    def __len__(self) -> int:
        return len(self.components)


class ButtonComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.BUTTON.value):
    """Represents a button component."""

    type: ComponentType = structs.tag_type_field(ComponentType.BUTTON)

    style: ButtonStyle
    """The button's style."""

    label: str | None = None
    """Text label which appears on the button."""

    emoji: emojis.Emoji | None = None
    """Custom or unicode emoji which appears on the button."""

    custom_id: str | None = None
    """Developer defined identifier for this button (will be <= 100 characters).

    !!! note
        This is required for the following button styles:

        * [`hikari.components.ButtonStyle.PRIMARY`][]
        * [`hikari.components.ButtonStyle.SECONDARY`][]
        * [`hikari.components.ButtonStyle.SUCCESS`][]
        * [`hikari.components.ButtonStyle.DANGER`][]
    """

    url: str | None = None
    """Url for [`hikari.components.ButtonStyle.LINK`][] style buttons."""

    is_disabled: bool = msgspec.field(default=False, name="disabled")
    """Whether the button is disabled."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.type == other.type and self.id == other.id and self.custom_id == other.custom_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.type, self.id, self.custom_id))


class SelectMenuOption(structs.Model, kw_only=True):
    """Represents an option for a [`hikari.components.SelectMenuComponent`][]."""

    label: str
    """User-facing name of the option, max 100 characters."""

    value: str
    """Dev-defined value of the option, max 100 characters."""

    description: str | None = None
    """Optional description of the option, max 100 characters."""

    emoji: emojis.Emoji | None = None
    """Custom or unicode emoji which appears on the button."""

    is_default: bool = msgspec.field(default=False, name="default")
    """Whether this option will be selected by default."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return (
            self.label == other.label
            and self.value == other.value
            and self.description == other.description
            and self.is_default == other.is_default
        )

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.label, self.value, self.description, self.is_default))


class SelectMenuComponent(PartialComponent, kw_only=True):
    """Represents a select menu component."""

    custom_id: str
    """Developer defined identifier for this menu (will be <= 100 characters)."""

    placeholder: str | None = None
    """Custom placeholder text shown if nothing is selected, max 100 characters."""

    min_values: int = 1
    """The minimum amount of options which must be chosen for this menu.

    This will be greater than or equal to 0 and will be less than or equal to
    [`hikari.components.SelectMenuComponent.max_values`][].
    """

    max_values: int = 1
    """The minimum amount of options which can be chosen for this menu.

    This will be less than or equal to 25 and will be greater than or equal to
    [`hikari.components.SelectMenuComponent.min_values`][].
    """

    is_disabled: bool = msgspec.field(default=False, name="disabled")
    """Whether the select menu is disabled."""

    @typing_extensions.override
    def __eq__(self, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return self.type == other.type and self.id == other.id and self.custom_id == other.custom_id

    @typing_extensions.override
    def __ne__(self, other: object) -> bool:
        # Needed so msgspec's own __ne__ on Structs doesn't take over.
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    @typing_extensions.override
    def __hash__(self) -> int:
        return hash((self.type, self.id, self.custom_id))


class TextSelectMenuComponent(
    SelectMenuComponent, kw_only=True, tag_field="type", tag=ComponentType.TEXT_SELECT_MENU.value
):
    """Represents a text select menu component."""

    type: ComponentType = structs.tag_type_field(ComponentType.TEXT_SELECT_MENU)

    options: typing.Sequence[SelectMenuOption] = msgspec.field(default=[])
    """Sequence of up to 25 of the options set for this menu."""


class ChannelSelectMenuComponent(
    SelectMenuComponent, kw_only=True, tag_field="type", tag=ComponentType.CHANNEL_SELECT_MENU.value
):
    """Represents a channel select menu component."""

    type: ComponentType = structs.tag_type_field(ComponentType.CHANNEL_SELECT_MENU)

    channel_types: typing.Sequence[channels.ChannelType] = msgspec.field(default=[])
    """The valid channel types for this menu."""


class TextInputComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.TEXT_INPUT.value):
    """Represents a text input component."""

    type: ComponentType = structs.tag_type_field(ComponentType.TEXT_INPUT)

    custom_id: str
    """Developer set custom ID used for identifying interactions with this modal."""

    value: str
    """Value provided for this text input."""


class MediaResource(structs.Model, files.Resource[files.AsyncReader], kw_only=True):
    """Represents a media resource."""

    __repr_fields__ = ("resource", "width", "height", "content_type", "loading_state")

    resource: files.Resource[files.AsyncReader]
    """The resource this object wraps around."""

    proxy_resource: files.Resource[files.AsyncReader] | None = None
    """The proxied version of the resource, or [`None`][] if not present.

    !!! note
        This field cannot be set by bots or webhooks while sending an embed
        and will be ignored during serialization. Expect this to be
        populated on any received embed attached to a message event.
    """

    width: undefined.UndefinedNoneOr[int]
    """The width of media item."""

    height: undefined.UndefinedNoneOr[int]
    """The height of the media item."""

    content_type: undefined.UndefinedNoneOr[str]
    """The content type of the media item."""

    loading_state: undefined.UndefinedNoneOr[MediaLoadingType]
    """The loading state of the media item."""

    placeholder: undefined.UndefinedNoneOr[str] = undefined.UNDEFINED
    """A thumbhash placeholder of the media item, if it is an image or video."""

    placeholder_version: undefined.UndefinedNoneOr[int] = undefined.UNDEFINED
    """The version of the placeholder."""

    flags: undefined.UndefinedOr[MediaResourceFlag] = undefined.UNDEFINED
    """The flags of the media item."""

    content_scan_flags: undefined.UndefinedOr[ContentScanFlag] = undefined.UNDEFINED
    """The results of Discord's content scanning of the media item.

    Scanning can finish after the message was sent, so this may be
    undefined at first and only show up in a later message update.
    """

    @property
    @typing_extensions.override
    def url(self) -> str:
        """URL of this embed resource."""
        return self.resource.url

    @property
    @typing_extensions.override
    def filename(self) -> str:
        """File name of this embed resource."""
        return self.resource.filename

    @property
    def proxy_url(self) -> str | None:
        """Proxied URL of this embed resource if applicable, else [`None`][]."""
        return self.proxy_resource.url if self.proxy_resource else None

    @property
    def proxy_filename(self) -> str | None:
        """File name of the proxied version of this embed resource if applicable, else [`None`][]."""
        return self.proxy_resource.filename if self.proxy_resource else None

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


class SectionComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.SECTION.value):
    """Represents a section component."""

    type: ComponentType = structs.tag_type_field(ComponentType.SECTION)

    components: typing.Sequence[SectionComponentTypesT]
    """The sections components."""

    accessory: SectionAccessoryTypesT
    """The sections accessory."""


class ThumbnailComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.THUMBNAIL.value):
    """Represents a thumbnail component."""

    type: ComponentType = structs.tag_type_field(ComponentType.THUMBNAIL)

    media: MediaResource
    """The media for the thumbnail."""

    description: str | None = None
    """The description of the thumbnail."""

    is_spoiler: bool = msgspec.field(default=False, name="spoiler")
    """Whether the thumbnail is marked as a spoiler."""


class TextDisplayComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.TEXT_DISPLAY.value):
    """Represents a text display component."""

    type: ComponentType = structs.tag_type_field(ComponentType.TEXT_DISPLAY)

    content: str
    """The content of the text display."""


class MediaGalleryComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.MEDIA_GALLERY.value):
    """Represents a media gallery component."""

    type: ComponentType = structs.tag_type_field(ComponentType.MEDIA_GALLERY)

    items: typing.Sequence[MediaGalleryItem]
    """The media gallery's items."""


class MediaGalleryItem(structs.Model, kw_only=True):
    """Represents a media gallery item."""

    media: MediaResource
    """The media for the gallery item."""

    description: str | None = None
    """The description of the gallery item."""

    is_spoiler: bool = msgspec.field(default=False, name="spoiler")
    """Whether the gallery item is marked as a spoiler."""


class SeparatorComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.SEPARATOR.value):
    """Represents the separator component."""

    type: ComponentType = structs.tag_type_field(ComponentType.SEPARATOR)

    spacing: SpacingType
    """The spacing for the separator."""

    divider: bool = False
    """If there is a divider for the separator."""


class FileComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.FILE.value):
    """Represents a file component."""

    type: ComponentType = structs.tag_type_field(ComponentType.FILE)

    file: MediaResource
    """The media for the file."""

    is_spoiler: bool = msgspec.field(default=False, name="spoiler")
    """If the file has a spoiler."""

    name: str | None = None
    """The name of the file, if provided by Discord."""

    size: int | None = None
    """The size of the file in bytes, if provided by Discord."""


class ContainerComponent(PartialComponent, kw_only=True, tag_field="type", tag=ComponentType.CONTAINER.value):
    """Represents a container component."""

    type: ComponentType = structs.tag_type_field(ComponentType.CONTAINER)

    accent_color: colors.Color | None
    """The accent colour for the container."""

    is_spoiler: bool = msgspec.field(default=False, name="spoiler")
    """Whether the container is marked as a spoiler."""

    components: typing.Sequence[ContainerTypesT]
    """The components within the container."""


TopLevelComponentTypesT = (
    ActionRowComponent[PartialComponent]
    | TextDisplayComponent
    | SectionComponent
    | MediaGalleryComponent
    | SeparatorComponent
    | FileComponent
    | ContainerComponent
)
"""Type hints of the values which are valid for top level components.

The following values are valid for this:

* [`hikari.components.ActionRowComponent`][]
* [`hikari.components.TextDisplayComponent`][]
* [`hikari.components.SectionComponent`][]
* [`hikari.components.MediaGalleryComponent`][]
* [`hikari.components.SeparatorComponent`][]
* [`hikari.components.FileComponent`][]
* [`hikari.components.ContainerComponent`][]
"""

ContainerTypesT = (
    ActionRowComponent[PartialComponent]
    | TextDisplayComponent
    | SectionComponent
    | MediaGalleryComponent
    | SeparatorComponent
    | FileComponent
)
"""Type hints of the values which are valid for container components.

The following values are valid for this:

* [`hikari.components.ActionRowComponent`][]
* [`hikari.components.TextDisplayComponent`][]
* [`hikari.components.SectionComponent`][]
* [`hikari.components.MediaGalleryComponent`][]
* [`hikari.components.SeparatorComponent`][]
* [`hikari.components.FileComponent`][]
"""

SectionComponentTypesT = TextDisplayComponent
"""Type hints of the values which are valid for section components.

The following values are valid for this:

* [`hikari.components.TextDisplayComponent`][]
"""

SectionAccessoryTypesT = ButtonComponent | ThumbnailComponent
"""Type hints of the values which are valid for section accessories.

The following values are valid for this:

* [`hikari.components.ButtonComponent`][]
* [`hikari.components.ThumbnailComponent`][]
"""

SelectMenuTypesT = typing.Literal[
    ComponentType.TEXT_SELECT_MENU,
    3,
    ComponentType.USER_SELECT_MENU,
    5,
    ComponentType.ROLE_SELECT_MENU,
    6,
    ComponentType.MENTIONABLE_SELECT_MENU,
    7,
    ComponentType.CHANNEL_SELECT_MENU,
    8,
]
"""Type hints of the [`hikari.components.ComponentType`][] values which are valid for select menus.

The following values are valid for this:

* [`hikari.components.ComponentType.TEXT_SELECT_MENU`][]/`3`
* [`hikari.components.ComponentType.USER_SELECT_MENU`][]/`5`
* [`hikari.components.ComponentType.ROLE_SELECT_MENU`][]/`6`
* [`hikari.components.ComponentType.MENTIONABLE_SELECT_MENU`][]`/`7`
* [`hikari.components.ComponentType.CHANNEL_SELECT_MENU`][]`/`8`
"""

SelectMenuTypes: typing.AbstractSet[SelectMenuTypesT] = frozenset(
    (
        ComponentType.TEXT_SELECT_MENU,
        ComponentType.USER_SELECT_MENU,
        ComponentType.ROLE_SELECT_MENU,
        ComponentType.MENTIONABLE_SELECT_MENU,
        ComponentType.CHANNEL_SELECT_MENU,
    )
)
"""Set of the [`hikari.components.ComponentType`][] values which are valid for select menus.

The following values are included in this:

* [`hikari.components.ComponentType.TEXT_SELECT_MENU`][]
* [`hikari.components.ComponentType.USER_SELECT_MENU`][]
* [`hikari.components.ComponentType.ROLE_SELECT_MENU`][]
* [`hikari.components.ComponentType.MENTIONABLE_SELECT_MENU`][]
* [`hikari.components.ComponentType.CHANNEL_SELECT_MENU`][]
"""

InteractiveButtonTypesT = typing.Literal[
    ButtonStyle.PRIMARY, 1, ButtonStyle.SECONDARY, 2, ButtonStyle.SUCCESS, 3, ButtonStyle.DANGER, 4
]
"""Type hints of the [`hikari.components.ButtonStyle`][] values which are valid for interactive buttons.

The following values are valid for this:

* [`hikari.components.ButtonStyle.PRIMARY`][]
* [`hikari.components.ButtonStyle.SECONDARY`][]
* [`hikari.components.ButtonStyle.SUCCESS`][]
* [`hikari.components.ButtonStyle.DANGER`][]
"""

InteractiveButtonTypes: typing.AbstractSet[InteractiveButtonTypesT] = frozenset(
    [ButtonStyle.PRIMARY, ButtonStyle.SECONDARY, ButtonStyle.SUCCESS, ButtonStyle.DANGER]
)
"""Set of the [`hikari.components.ButtonStyle`][] which are valid for interactive buttons.

The following values are included in this:

* [`hikari.components.ButtonStyle.PRIMARY`][]
* [`hikari.components.ButtonStyle.SECONDARY`][]
* [`hikari.components.ButtonStyle.SUCCESS`][]
* [`hikari.components.ButtonStyle.DANGER`][]
"""

MessageComponentTypesT = ButtonComponent | SelectMenuComponent
"""Type hint of the [`hikari.components.PartialComponent`][] that be contained in a [`hikari.components.PartialComponent`][].

The following values are valid for this:

* [`hikari.components.ButtonComponent`][]
* [`hikari.components.SelectMenuComponent`][]
"""  # noqa: E501
ModalComponentTypesT = TextInputComponent
"""Type hint of the [`hikari.components.PartialComponent`][] that be contained in a [`hikari.components.PartialComponent`][].

The following values are valid for this:

* [`hikari.components.TextInputComponent`][]
"""  # noqa: E501

MessageActionRowComponent = ActionRowComponent[MessageComponentTypesT]
"""A message action row component."""
ModalActionRowComponent = ActionRowComponent[ModalComponentTypesT]
"""A modal action row component."""

COMPONENT_V2_TYPES: typing.Final[frozenset[ComponentType]] = frozenset(
    (
        ComponentType.SECTION,
        ComponentType.TEXT_DISPLAY,
        ComponentType.THUMBNAIL,
        ComponentType.MEDIA_GALLERY,
        ComponentType.FILE,
        ComponentType.SEPARATOR,
        ComponentType.CONTAINER,
    )
)
"""Set of the component types which are considered v2 components and can only be used with the appropriate flag.

The following values are included in this:

* [`hikari.components.ComponentType.SECTION`][]
* [`hikari.components.ComponentType.TEXT_DISPLAY`][]
* [`hikari.components.ComponentType.THUMBNAIL`][]
* [`hikari.components.ComponentType.MEDIA_GALLERY`][]
* [`hikari.components.ComponentType.FILE`][]
* [`hikari.components.ComponentType.SEPARATOR`][]
* [`hikari.components.ComponentType.CONTAINER`][]
"""
