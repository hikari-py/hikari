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
from __future__ import annotations
from __future__ import annotations

import datetime

import mock
import msgspec
import pytest

from hikari import colors
from hikari import embeds
from hikari import errors
from hikari import files
from hikari.internal import deprecation


class TestEmbedResource:
    @pytest.fixture
    def resource(self):
        return embeds.EmbedResource(resource=mock.Mock())

    def test_url(self, resource):
        assert resource.url is resource.resource.url

    def test_filename(self, resource):
        assert resource.filename is resource.resource.filename

    def test_stream(self, resource):
        mock_executor = object()

        assert resource.stream(executor=mock_executor, head_only=True) is resource.resource.stream.return_value

        resource.resource.stream.assert_called_once_with(executor=mock_executor, head_only=True)

    def test_is_a_resource(self, resource):
        assert isinstance(resource, files.Resource)


class TestEmbedResourceWithProxy:
    @pytest.fixture
    def resource_with_proxy(self):
        return embeds.EmbedResourceWithProxy(resource=mock.Mock(), proxy_resource=mock.Mock())

    def test_proxy_url(self, resource_with_proxy):
        assert resource_with_proxy.proxy_url is resource_with_proxy.proxy_resource.url

    def test_proxy_url_when_resource_is_none(self, resource_with_proxy):
        resource_with_proxy = resource_with_proxy.replace(proxy_resource=None)
        assert resource_with_proxy.proxy_url is None

    def test_proxy_filename(self, resource_with_proxy):
        assert resource_with_proxy.proxy_filename is resource_with_proxy.proxy_resource.filename

    def test_proxy_filename_when_resource_is_none(self, resource_with_proxy):
        resource_with_proxy = resource_with_proxy.replace(proxy_resource=None)
        assert resource_with_proxy.proxy_filename is None


class TestEmbedField:
    def test_is_inline(self):
        assert embeds.EmbedField(name="a", value="b", inline=True).is_inline is True
        assert embeds.EmbedField(name="a", value="b").is_inline is False


@pytest.fixture
def full_embed() -> embeds.Embed:
    return embeds.Embed(
        title="title",
        description="description",
        url="https://some-url",
        color=colors.Color(0xFF0000),
        timestamp=datetime.datetime(2020, 5, 29, 20, 37, 22, tzinfo=datetime.UTC),
        image=embeds.EmbedImage(resource=files.URL("https://image")),
        thumbnail=embeds.EmbedImage(resource=files.URL("https://thumbnail")),
        video=embeds.EmbedVideo(resource=files.URL("https://video")),
        author=embeds.EmbedAuthor(name="author name"),
        provider=embeds.EmbedProvider(name="provider"),
        footer=embeds.EmbedFooter(text="footer text"),
        fields=[embeds.EmbedField(name="field name", value="field value", inline=True)],
        flags=embeds.EmbedFlag.CONTAINS_EXPLICIT_CONTENT,
    )


class TestEmbed:
    def test_defaults(self):
        embed = embeds.Embed()

        assert embed.title is None
        assert embed.color is None
        assert embed.fields == []
        assert embed.flags == embeds.EmbedFlag.NONE

    def test_is_frozen(self):
        with pytest.raises(AttributeError):
            embeds.Embed().title = "title"  # type: ignore[misc]

    @pytest.mark.parametrize("color", [0xFF0000, "#FF0000", (255, 0, 0)])
    def test_color_is_coerced(self, color):
        embed = embeds.Embed(color=color)

        assert embed.color == colors.Color(0xFF0000)
        assert isinstance(embed.color, colors.Color)
        assert embed.colour is embed.color

    def test_naive_timestamp_warns_and_is_made_aware(self):
        naive = datetime.datetime(2020, 5, 29, 20, 37, 22)

        with pytest.warns(errors.HikariWarning):
            embed = embeds.Embed(timestamp=naive)

        assert embed.timestamp == naive.astimezone()

    def test_total_length(self, full_embed):
        assert full_embed.total_length() == len("titledescriptionfield namefield valuefooter textauthor name")

    def test_colour_kwarg_is_deprecated(self):
        with mock.patch.object(deprecation, "warn_deprecated") as warn_deprecated:
            embed = embeds.Embed(colour=0x00FF00)

        assert embed.color == colors.Color(0x00FF00)
        warn_deprecated.assert_called_once_with(
            "Embed(colour=...)",
            removal_version="2.9.0",
            additional_info="Use 'color' instead, or build the embed with 'EmbedBuilder'.",
            quote=False,
        )

    def test_colour_and_color_kwargs_raises(self):
        with mock.patch.object(deprecation, "warn_deprecated"), pytest.raises(TypeError):
            embeds.Embed(color=1, colour=2)

    def test_deprecated_setters_return_builder_and_leave_embed_unchanged(self, full_embed):
        with mock.patch.object(deprecation, "warn_deprecated") as warn_deprecated:
            builder = full_embed.add_field("name", "value", inline=True)

        warn_deprecated.assert_called_once_with(
            "Embed.add_field",
            removal_version="2.9.0",
            additional_info=(
                "Use 'EmbedBuilder.add_field' instead. Embed is read-only now, so this returns a new "
                "EmbedBuilder with the change applied and leaves this embed unchanged."
            ),
            stack_level=4,
        )

        assert isinstance(builder, embeds.EmbedBuilder)
        assert len(builder.fields) == 2
        assert builder.fields[1] == embeds.EmbedField(name="name", value="value", inline=True)
        assert len(full_embed.fields) == 1

    def test_deprecated_setters_can_be_chained(self):
        with mock.patch.object(deprecation, "warn_deprecated") as warn_deprecated:
            builder = (
                embeds.Embed(title="title")
                .set_author(name="author")
                .add_field("name", "value")
                .set_footer("footer")
                .set_image("https://image")
            )

        warn_deprecated.assert_called_once()
        assert warn_deprecated.call_args.args == ("Embed.set_author",)
        assert builder.title == "title"
        assert builder.author == embeds.EmbedAuthor(name="author")
        assert builder.fields == [embeds.EmbedField(name="name", value="value")]
        assert builder.footer == embeds.EmbedFooter(text="footer")
        assert builder.image is not None
        assert builder.image.url == "https://image"

    @pytest.mark.parametrize(
        ("method", "args", "kwargs"),
        [
            ("set_author", (), {"name": "author"}),
            ("set_footer", ("footer",), {}),
            ("set_image", ("https://image",), {}),
            ("set_thumbnail", ("https://thumbnail",), {}),
            ("add_field", ("name", "value"), {"inline": True}),
            ("edit_field", (0, "new name"), {}),
            ("remove_field", (0,), {}),
            ("clear_fields", (), {}),
        ],
    )
    def test_each_deprecated_setter_matches_builder(self, full_embed, method, args, kwargs):
        fields_before = list(full_embed.fields)

        with mock.patch.object(deprecation, "warn_deprecated") as warn_deprecated:
            result = getattr(full_embed, method)(*args, **kwargs)

        assert warn_deprecated.call_args.args == (f"Embed.{method}",)

        expected = getattr(embeds.EmbedBuilder.from_embed(full_embed), method)(*args, **kwargs)
        assert result == expected
        assert full_embed.fields == fields_before


class TestEmbedBuilder:
    def test_total_length_when_embed_is_empty(self):
        embed = embeds.EmbedBuilder()
        assert embed.total_length() == 0

    def test_total_length_when_title_is_none(self):
        embed = embeds.EmbedBuilder(title=None)
        assert embed.total_length() == 0

    def test_total_length_title(self):
        embed = embeds.EmbedBuilder(title="title")
        assert embed.total_length() == 5

    def test_total_length_when_description_is_none(self):
        embed = embeds.EmbedBuilder(description=None)
        assert embed.total_length() == 0

    def test_total_length_description(self):
        embed = embeds.EmbedBuilder(description="description")
        assert embed.total_length() == 11

    def test_total_length_author_name(self):
        embed = embeds.EmbedBuilder().set_author(name="author name")
        assert embed.total_length() == 11

    def test_total_length_footer_text(self):
        embed = embeds.EmbedBuilder().set_footer(text="footer text")
        assert embed.total_length() == 11

    def test_total_length_field_name(self):
        embed = embeds.EmbedBuilder().add_field(name="field name", value="")
        assert embed.total_length() == 10

    def test_total_length_field_value(self):
        embed = embeds.EmbedBuilder().add_field(name="", value="field value")
        assert embed.total_length() == 11

    def test_total_length_all(self):
        embed = embeds.EmbedBuilder(title="title", description="description")
        embed.set_author(name="author name")
        embed.set_footer(text="footer text")
        embed.add_field(name="field name 1", value="field value 2")
        embed.add_field(name="field name 3", value="field value 4")
        assert embed.total_length() == 88

    def test_adding_field_with_none_values(self):
        embed = embeds.EmbedBuilder().add_field(name=None, value=None)
        assert embed.total_length() == 0
        assert embed.fields[0].name == ""
        assert embed.fields[0].value == ""

    def test_edit_field(self):
        embed = embeds.EmbedBuilder().add_field("name", "value")

        embed.edit_field(0, "new name", inline=True)

        assert embed.fields == [embeds.EmbedField(name="new name", value="value", inline=True)]

    def test_edit_field_when_no_fields(self):
        with pytest.raises(IndexError):
            embeds.EmbedBuilder().edit_field(0, "name")

    def test_colour_and_color_kwargs_raises(self):
        with pytest.raises(TypeError):
            embeds.EmbedBuilder(color=1, colour=2)

    def test_naive_timestamp_warns(self):
        with pytest.warns(errors.HikariWarning):
            embeds.EmbedBuilder(timestamp=datetime.datetime(2020, 5, 29, 20, 37, 22))

    def test_from_embed_round_trip(self, full_embed):
        builder = embeds.EmbedBuilder.from_embed(full_embed)

        for name in msgspec.structs.fields(embeds.Embed):
            assert getattr(builder, name.name) == getattr(full_embed, name.name)

    def test_from_embed_copies_fields(self, full_embed):
        builder = embeds.EmbedBuilder.from_embed(full_embed)

        builder.add_field("name", "value")

        assert len(full_embed.fields) == 1

    def test_from_embed_with_empty_embed(self):
        assert embeds.EmbedBuilder.from_embed(embeds.Embed()) == embeds.EmbedBuilder()
