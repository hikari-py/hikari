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

import datetime

import mock
import pytest

from hikari import channels as channels_
from hikari import colors
from hikari import guilds
from hikari import permissions
from hikari import snowflakes
from hikari import undefined
from hikari import urls
from hikari import users
from hikari.impl import gateway_bot
from hikari.internal import routes
from hikari.internal import time
from tests.hikari import hikari_test_helpers


@pytest.fixture
def mock_app():
    return mock.Mock(spec_set=gateway_bot.GatewayBot)


class TestPartialRole:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.PartialRole(id=snowflakes.Snowflake(1106913972), name="The Big Cool")

    def test_str_operator(self, model):
        assert str(model) == "The Big Cool"

    def test_mention_property(self, model):
        assert model.mention == "<@&1106913972>"


def test_PartialApplication_str_operator():
    mock_application = mock.Mock(guilds.PartialApplication)
    mock_application.name = "beans"
    assert guilds.PartialApplication.__str__(mock_application) == "beans"


class TestPartialApplication:
    @pytest.fixture
    def model(self):
        return guilds.PartialApplication(
            id=snowflakes.Snowflake(123), name="app", description=None, icon_hash="ahashicon"
        )

    def test_make_icon_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_APPLICATION_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, application_id=123, hash="ahashicon", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_icon_url_when_hash_is_None(self, model):
        model = model.replace(icon_hash=None)

        with mock.patch.object(
            routes, "CDN_APPLICATION_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG", size=1) is None

        route.compile_to_file.assert_not_called()

    def test_make_icon_url_when_hash_is_not_None(self, model):
        with mock.patch.object(
            routes, "CDN_APPLICATION_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG", size=1) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, application_id=123, hash="ahashicon", size=1, file_format="JPEG", lossless=True
        )


class TestIntegrationAccount:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.IntegrationAccount(id="foo", name="bar")

    def test_str_operator(self, model):
        assert str(model) == "bar"

    def test_str_operator_when_name_is_none(self, model):
        assert str(model.replace(name=None)) == "Unnamed account ID foo"


class TestPartialIntegration:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.PartialIntegration(
            account=mock.Mock(return_value=guilds.IntegrationAccount),
            id=snowflakes.Snowflake(69420),
            name="nice",
            type="illegal",
        )

    def test_str_operator(self, model):
        assert str(model) == "nice"

    def test_str_operator_when_name_is_none(self, model):
        assert str(model.replace(name=None)) == "Unnamed PartialIntegration ID 69420"


class TestRole:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.Role(
            id=snowflakes.Snowflake(979899100),
            name="@everyone",
            color=colors.Color(0x1A2B3C),
            colors=colors.ColorGradient(
                primary_color=colors.Color(0x1A2B3C),
                secondary_color=colors.Color(0x2B3C4D),
                tertiary_color=colors.Color(0x3C4D5E),
            ),
            guild_id=snowflakes.Snowflake(112233),
            is_hoisted=False,
            icon_hash="icon_hash",
            unicode_emoji=None,
            is_managed=False,
            is_mentionable=True,
            permissions=permissions.Permissions.CONNECT,
            position=12,
            bot_id=None,
            integration_id=None,
            is_premium_subscriber_role=False,
            is_guild_linked_role=True,
            subscription_listing_id=snowflakes.Snowflake(10),
            is_available_for_purchase=True,
        )

    def test_colour_property(self, model):
        assert model.colour == colors.Color(0x1A2B3C)

    def test_colours_property(self, model):
        assert model.colours is model.colors

    def test_make_icon_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_ROLE_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, role_id=979899100, hash="icon_hash", size=4096, file_format="JPEG", lossless=True
        )

    def test_mention_property(self, model):
        assert model.mention == "<@&979899100>"

    def test_mention_property_when_is_everyone_role(self, model):
        model = model.replace(id=model.guild_id)
        assert model.mention == "@everyone"

    def test_make_icon_url_when_hash_is_None(self, model):
        model = model.replace(icon_hash=None)

        with mock.patch.object(
            routes, "CDN_ROLE_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG", size=1) is None

        route.compile_to_file.assert_not_called()

    def test_make_icon_url_when_hash_is_not_None(self, model):
        with mock.patch.object(
            routes, "CDN_ROLE_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG", size=1) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, role_id=979899100, hash="icon_hash", size=1, file_format="JPEG", lossless=True
        )


class TestGuildWidget:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.GuildWidget(channel_id=snowflakes.Snowflake(420), is_enabled=True)

    def test_channel_property(self, model):
        assert model.channel_id == snowflakes.Snowflake(420)

    def test_is_enabled_property(self, model):
        assert model.is_enabled is True


class TestMember:
    @pytest.fixture
    def mock_user(self):
        return mock.Mock(id=snowflakes.Snowflake(123))

    @pytest.fixture
    def model(self, mock_user):
        return guilds.Member(
            guild_id=snowflakes.Snowflake(456),
            is_deaf=True,
            is_mute=True,
            is_pending=False,
            joined_at=datetime.datetime.now().astimezone(),
            nickname="davb",
            guild_avatar_decoration=users.AvatarDecoration(
                asset_hash="dimmadab",
                sku_id=snowflakes.Snowflake(123456789),
                expires_at=datetime.datetime(2025, 4, 4, 1, 1, 1),
            ),
            guild_avatar_hash="dab",
            guild_banner_hash="dimma",
            premium_since=None,
            role_ids=[snowflakes.Snowflake(456), snowflakes.Snowflake(1234)],
            user=mock_user,
            raw_communication_disabled_until=None,
            guild_flags=guilds.GuildMemberFlags.NONE,
        )

    def test_str_operator(self, model, mock_user):
        assert str(model) == str(mock_user)

    def test_id_property(self, model):
        assert model.id is model.user.id

    def test_username_property(self, model):
        assert model.username is model.user.username

    def test_discriminator_property(self, model):
        assert model.discriminator is model.user.discriminator

    def test_avatar_hash_property(self, model):
        assert model.avatar_hash is model.user.avatar_hash

    def test_is_bot_property(self, model):
        assert model.is_bot is model.user.is_bot

    def test_is_system_property(self, model):
        assert model.is_system is model.user.is_system

    def test_flags_property(self, model):
        assert model.flags is model.user.flags

    def test_display_avatar_decoration_property_when_guild_avatar_decoration_is_set(self, model):
        assert model.display_avatar_decoration is model.guild_avatar_decoration

    def test_display_avatar_decoration_property_when_guild_avatar_decoration_is_None(self, model):
        model = model.replace(guild_avatar_decoration=None)
        assert model.display_avatar_decoration is model.user.display_avatar_decoration

    def test_display_avatar_url_when_guild_hash_is_None(self, model):
        with mock.patch.object(guilds.Member, "make_guild_avatar_url") as mock_make_guild_avatar_url:
            assert model.display_avatar_url is mock_make_guild_avatar_url.return_value

    def test_display_guild_avatar_url_when_guild_hash_is_not_None(self, model):
        with mock.patch.object(guilds.Member, "make_guild_avatar_url", return_value=None):
            assert model.display_avatar_url is model.user.display_avatar_url

    def test_display_banner_url_when_guild_hash_is_None(self, model):
        with mock.patch.object(guilds.Member, "make_guild_banner_url") as mock_make_guild_banner_url:
            assert model.display_banner_url is mock_make_guild_banner_url.return_value

    def test_display_banner_url_when_guild_hash_is_not_None(self, model):
        with mock.patch.object(guilds.Member, "make_guild_banner_url", return_value=None):
            assert model.display_banner_url is model.user.display_banner_url

    def test_banner_hash_property(self, model):
        assert model.banner_hash is model.user.banner_hash

    def test_accent_color_property(self, model):
        assert model.accent_color is model.user.accent_color

    def test_communication_disabled_until(self, model):
        model = model.replace(raw_communication_disabled_until=datetime.datetime(2021, 11, 22))

        with mock.patch.object(time, "utc_datetime", return_value=datetime.datetime(2021, 10, 18)):
            assert model.communication_disabled_until() == datetime.datetime(2021, 11, 22)

    def test_communication_disabled_until_when_raw_communication_disabled_until_is_None(self, model):
        model = model.replace(raw_communication_disabled_until=None)

        with mock.patch.object(time, "utc_datetime", return_value=datetime.datetime(2021, 10, 18)):
            assert model.communication_disabled_until() is None

    def test_communication_disabled_until_when_raw_communication_disabled_until_is_in_the_past(self, model):
        model = model.replace(raw_communication_disabled_until=datetime.datetime(2021, 10, 18))

        with mock.patch.object(time, "utc_datetime", return_value=datetime.datetime(2021, 11, 22)):
            assert model.communication_disabled_until() is None

    def test_make_avatar_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_MEMBER_AVATAR", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_avatar_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=456, user_id=123, hash="dab", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_avatar_url(self, model):
        result = model.make_avatar_url(file_format="PNG", size=4096)

        model.user.make_avatar_url.assert_called_once_with(file_format="PNG", size=4096, lossless=True)
        assert result is model.user.make_avatar_url.return_value

    def test_make_guild_avatar_url_when_no_hash(self, model):
        model = model.replace(guild_avatar_hash=None)
        assert model.make_guild_avatar_url(file_format="PNG", size=1024) is None

    def test_make_guild_avatar_url_when_format_is_None_and_avatar_hash_is_for_animated(self, model):
        model = model.replace(guild_avatar_hash="a_18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_AVATAR", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_avatar_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            guild_id=model.guild_id,
            user_id=model.id,
            hash=model.guild_avatar_hash,
            size=4096,
            file_format="GIF",
            lossless=True,
        )

    def test_make_guild_avatar_url_when_format_is_None_and_avatar_hash_is_not_for_animated(self, model):
        model = model.replace(guild_avatar_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_AVATAR", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_avatar_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            guild_id=model.guild_id,
            user_id=model.id,
            hash=model.guild_avatar_hash,
            size=4096,
            file_format="PNG",
            lossless=True,
        )

    def test_make_guild_avatar_url_with_all_args(self, model):
        model = model.replace(guild_avatar_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_AVATAR", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_avatar_url(file_format="URL", size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            guild_id=model.guild_id,
            user_id=model.id,
            hash=model.guild_avatar_hash,
            size=4096,
            file_format="URL",
            lossless=True,
        )

    def test_make_banner_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_MEMBER_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_banner_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            user_id=model.id,
            guild_id=model.guild_id,
            hash=model.guild_banner_hash,
            size=4096,
            file_format="JPEG",
            lossless=True,
        )

    def test_make_banner_url(self, model):
        result = model.make_banner_url(file_format="PNG", size=4096)

        model.user.make_banner_url.assert_called_once_with(file_format="PNG", size=4096, lossless=True)
        assert result is model.user.make_banner_url.return_value

    def test_make_guild_banner_url_when_no_hash(self, model):
        model = model.replace(guild_banner_hash=None)
        assert model.make_guild_banner_url(file_format="PNG", size=1024) is None

    def test_make_guild_banner_url_when_format_is_None_and_banner_hash_is_for_animated(self, model):
        model = model.replace(guild_banner_hash="a_18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_banner_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            user_id=model.id,
            guild_id=model.guild_id,
            hash=model.guild_banner_hash,
            size=4096,
            file_format="GIF",
            lossless=True,
        )

    def test_make_guild_banner_url_when_format_is_None_and_banner_hash_is_not_for_animated(self, model):
        model = model.replace(guild_banner_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_banner_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            user_id=model.id,
            guild_id=model.guild_id,
            hash=model.guild_banner_hash,
            size=4096,
            file_format="PNG",
            lossless=True,
        )

    def test_make_guild_banner_url_with_all_args(self, model):
        model = model.replace(guild_banner_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_MEMBER_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_guild_banner_url(file_format="URL", size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL,
            guild_id=model.guild_id,
            user_id=model.id,
            hash=model.guild_banner_hash,
            size=4096,
            file_format="URL",
            lossless=True,
        )

    def test_default_avatar_url_property(self, model):
        assert model.default_avatar_url is model.user.default_avatar_url

    def test_display_name_property_when_nickname(self, model):
        assert model.display_name == "davb"

    def test_display_name_property_when_no_nickname(self, model):
        model = model.replace(nickname=None)
        assert model.display_name is model.user.global_name

    def test_mention_property(self, model):
        assert model.mention == model.user.mention


class TestPartialGuild:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.PartialGuild(id=snowflakes.Snowflake(90210), icon_hash="yeet", name="hikari")

    def test_str_operator(self, model):
        assert str(model) == "hikari"

    def test_make_icon_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_GUILD_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=90210, hash="yeet", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_icon_url_when_no_hash(self, model):
        model = model.replace(icon_hash=None)

        assert model.make_icon_url(file_format="PNG", size=2048) is None

    def test_make_icon_url_when_format_is_None_and_avatar_hash_is_for_animated(self, model):
        model = model.replace(icon_hash="a_yeet")

        with mock.patch.object(
            routes, "CDN_GUILD_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format=None, size=1024) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=90210, hash="a_yeet", size=1024, file_format="GIF", lossless=True
        )

    def test_make_icon_url_when_format_is_None_and_avatar_hash_is_not_for_animated(self, model):
        with mock.patch.object(
            routes, "CDN_GUILD_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=90210, hash="yeet", size=4096, file_format="PNG", lossless=True
        )

    def test_make_icon_url_with_all_args(self, model):
        with mock.patch.object(
            routes, "CDN_GUILD_ICON", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_icon_url(file_format="URL", size=2048) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=90210, hash="yeet", size=2048, file_format="URL", lossless=True
        )


class TestGuildPreview:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.GuildPreview(
            features=["huge super secret nsfw channel"],
            id=snowflakes.Snowflake(123),
            icon_hash="dis is mah icon hash",
            name="DAPI",
            splash_hash="dis is also mah splash hash",
            discovery_splash_hash=None,
            emojis={},
            approximate_active_member_count=12,
            approximate_member_count=999_283_252_124_633,
            description="the place for quality shitposting!",
        )

    def test_make_splash_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        with mock.patch.object(
            routes, "CDN_GUILD_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_splash_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="dis is also mah splash hash", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_discovery_splash_url_format_set_to_deprecated_ext_argument_if_provided(self, model):
        model = model.replace(discovery_splash_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_DISCOVERY_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_discovery_splash_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="18dnf8dfbakfdh", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_splash_url_when_hash(self, model):
        model = model.replace(splash_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_splash_url(file_format="URL", size=1024) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="18dnf8dfbakfdh", size=1024, file_format="URL", lossless=True
        )

    def test_make_splash_url_when_no_hash(self, model):
        model = model.replace(splash_hash=None)
        assert model.make_splash_url(file_format="png", size=512) is None

    def test_make_discovery_splash_url_when_hash(self, model):
        model = model.replace(discovery_splash_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_DISCOVERY_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_discovery_splash_url(file_format="URL", size=2048) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="18dnf8dfbakfdh", size=2048, file_format="URL", lossless=True
        )

    def test_make_discovery_splash_url_when_no_hash(self, model):
        model = model.replace(discovery_splash_hash=None)
        assert model.make_discovery_splash_url(file_format="PNG", size=4096) is None


class TestGuild:
    @pytest.fixture
    def model(self, mock_app):
        return hikari_test_helpers.mock_class_namespace(guilds.Guild)(
            id=snowflakes.Snowflake(123),
            splash_hash="splash_hash",
            discovery_splash_hash="discovery_splash_hash",
            banner_hash="banner_hash",
            icon_hash="icon_hash",
            features=[guilds.GuildFeature.ANIMATED_ICON],
            incidents=guilds.GuildIncidents(
                invites_disabled_until=None,
                dms_disabled_until=None,
                dm_spam_detected_at=datetime.datetime(2015, 5, 13, 1, 1, 1, 1, tzinfo=datetime.UTC),
                raid_detected_at=None,
            ),
            name="some guild",
            application_id=snowflakes.Snowflake(9876),
            afk_channel_id=snowflakes.Snowflake(1234),
            afk_timeout=datetime.timedelta(seconds=60),
            default_message_notifications=guilds.GuildMessageNotificationsLevel.ONLY_MENTIONS,
            description=None,
            explicit_content_filter=guilds.GuildExplicitContentFilterLevel.ALL_MEMBERS,
            is_widget_enabled=False,
            max_video_channel_users=10,
            mfa_level=guilds.GuildMFALevel.NONE,
            nsfw_level=guilds.GuildNSFWLevel.AGE_RESTRICTED,
            owner_id=snowflakes.Snowflake(1111),
            preferred_locale="en-GB",
            premium_subscription_count=12,
            premium_tier=guilds.GuildPremiumTier.TIER_3,
            public_updates_channel_id=snowflakes.Snowflake(99699),
            rules_channel_id=snowflakes.Snowflake(123445),
            system_channel_id=snowflakes.Snowflake(123888),
            vanity_url_code="yeet",
            verification_level=guilds.GuildVerificationLevel.VERY_HIGH,
            widget_channel_id=snowflakes.Snowflake(192729),
            system_channel_flags=guilds.GuildSystemChannelFlag.SUPPRESS_PREMIUM_SUBSCRIPTION,
        )

    @pytest.mark.asyncio
    async def test_invites_disabled_default(self, model):
        assert model.invites_disabled is False

    @pytest.mark.asyncio
    async def test_invites_disabled_via_incidents(self, model):
        model = model.replace(
            incidents=guilds.GuildIncidents(
                invites_disabled_until=datetime.datetime(2021, 11, 17),
                dms_disabled_until=None,
                dm_spam_detected_at=None,
                raid_detected_at=None,
            )
        )
        assert model.invites_disabled is True

    @pytest.mark.asyncio
    async def test_invites_disabled_via_feature(self, model):
        model.features.append(guilds.GuildFeature.INVITES_DISABLED)
        assert model.invites_disabled is True

    def test_make_splash_url_when_hash(self, model):
        model = model.replace(splash_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_splash_url(file_format="URL", size=2) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="18dnf8dfbakfdh", size=2, file_format="URL", lossless=True
        )

    def test_make_splash_url_when_no_hash(self, model):
        model = model.replace(splash_hash=None)
        assert model.make_splash_url(file_format="PNG", size=1024) is None

    def test_make_discovery_splash_url_when_hash(self, model):
        model = model.replace(discovery_splash_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_DISCOVERY_SPLASH", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_discovery_splash_url(file_format="URL", size=1024) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="18dnf8dfbakfdh", size=1024, file_format="URL", lossless=True
        )

    def test_make_discovery_splash_url_when_no_hash(self, model):
        model = model.replace(discovery_splash_hash=None)
        assert model.make_discovery_splash_url(file_format="png", size=2048) is None

    def test_make_banner_url_when_hash(self, model):
        with mock.patch.object(
            routes, "CDN_GUILD_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_banner_url(file_format="URL", size=512) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=123, hash="banner_hash", size=512, file_format="URL", lossless=True
        )

    def test_make_banner_url_when_format_is_None_and_banner_hash_is_for_animated(self, model):
        model = model.replace(banner_hash="a_18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_banner_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=model.id, hash="a_18dnf8dfbakfdh", size=4096, file_format="GIF", lossless=True
        )

    def test_make_banner_url_when_format_is_None_and_banner_hash_is_not_for_animated(self, model):
        model = model.replace(banner_hash="18dnf8dfbakfdh")

        with mock.patch.object(
            routes, "CDN_GUILD_BANNER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert model.make_banner_url(file_format=None, size=4096) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, guild_id=model.id, hash=model.banner_hash, size=4096, file_format="PNG", lossless=True
        )

    def test_make_banner_url_when_no_hash(self, model):
        model = model.replace(banner_hash=None)
        assert model.make_banner_url(file_format="PNG", size=2048) is None


class TestRestGuild:
    @pytest.fixture
    def model(self, mock_app):
        return guilds.RESTGuild(
            id=snowflakes.Snowflake(123),
            splash_hash="splash_hash",
            discovery_splash_hash="discovery_splash_hash",
            banner_hash="banner_hash",
            icon_hash="icon_hash",
            features=[guilds.GuildFeature.ANIMATED_ICON],
            incidents=guilds.GuildIncidents(
                invites_disabled_until=None,
                dms_disabled_until=None,
                dm_spam_detected_at=datetime.datetime(2015, 5, 13, 1, 1, 1, 1, tzinfo=datetime.UTC),
                raid_detected_at=None,
            ),
            name="some guild",
            application_id=snowflakes.Snowflake(9876),
            afk_channel_id=snowflakes.Snowflake(1234),
            afk_timeout=datetime.timedelta(seconds=60),
            default_message_notifications=guilds.GuildMessageNotificationsLevel.ONLY_MENTIONS,
            description=None,
            explicit_content_filter=guilds.GuildExplicitContentFilterLevel.ALL_MEMBERS,
            is_widget_enabled=False,
            max_video_channel_users=10,
            mfa_level=guilds.GuildMFALevel.NONE,
            owner_id=snowflakes.Snowflake(1111),
            preferred_locale="en-GB",
            premium_subscription_count=12,
            premium_tier=guilds.GuildPremiumTier.TIER_3,
            public_updates_channel_id=None,
            rules_channel_id=None,
            system_channel_id=None,
            vanity_url_code="yeet",
            verification_level=guilds.GuildVerificationLevel.VERY_HIGH,
            widget_channel_id=None,
            system_channel_flags=guilds.GuildSystemChannelFlag.SUPPRESS_PREMIUM_SUBSCRIPTION,
            emojis={},
            stickers={},
            roles={},
            approximate_active_member_count=1000,
            approximate_member_count=100,
            max_presences=100,
            max_members=100,
            nsfw_level=guilds.GuildNSFWLevel.AGE_RESTRICTED,
        )
