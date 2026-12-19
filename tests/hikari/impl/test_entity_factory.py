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
import typing

import mock
import msgspec
import pytest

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
from hikari import locales
from hikari import messages as message_models
from hikari import monetization as monetization_models
from hikari import permissions as permission_models
from hikari import polls as poll_models
from hikari import presences as presence_models
from hikari import scheduled_events as scheduled_event_models
from hikari import sessions as gateway_models
from hikari import snowflakes
from hikari import stage_instances as stage_instance_models
from hikari import stickers as sticker_models
from hikari import traits
from hikari import undefined
from hikari import users as user_models
from hikari import voices as voice_models
from hikari import webhooks as webhook_models
from hikari.api import entity_factory as api_entity_factory
from hikari.impl import entity_factory
from hikari.interactions import base_interactions
from hikari.interactions import command_interactions
from hikari.interactions import component_interactions
from hikari.interactions import modal_interactions
from hikari.internal import structs
from tests.hikari import hikari_test_helpers


def _maybe_raw(payload: typing.Any, as_raw: bool) -> typing.Any:
    return msgspec.Raw(msgspec.json.encode(payload)) if as_raw else payload


def _deep_fields(obj: typing.Any) -> typing.Any:
    # Models compare by ID or skip fields, so this compares everything (but the app) with the exact types.
    if isinstance(obj, msgspec.Struct):
        fields = {name: _deep_fields(getattr(obj, name)) for name in obj.__struct_fields__ if name != "app"}
        return type(obj), fields
    if isinstance(obj, (list, tuple)):
        return [_deep_fields(item) for item in obj]
    if isinstance(obj, dict):
        return {key: _deep_fields(value) for key, value in obj.items()}
    return type(obj), obj


@pytest.fixture
def permission_overwrite_payload():
    return {"id": "4242", "type": 1, "allow": 65, "deny": 49152, "allow_new": "65", "deny_new": "49152"}


@pytest.fixture
def guild_text_channel_payload(permission_overwrite_payload):
    return {
        "id": "123",
        "guild_id": "567",
        "application_id": "323123123",
        "name": "general",
        "type": 0,
        "position": 6,
        "permission_overwrites": [permission_overwrite_payload],
        "rate_limit_per_user": 2,
        "nsfw": True,
        "topic": "¯\\_(ツ)_/¯",
        "last_message_id": "123456",
        "last_pin_timestamp": "2020-05-27T15:58:51.545252+00:00",
        "parent_id": "987",
        "default_auto_archive_duration": 10080,
        "flags": 131072,
    }


@pytest.fixture
def guild_voice_channel_payload(permission_overwrite_payload):
    return {
        "id": "555",
        "guild_id": "789",
        "name": "Secret Developer Discussions",
        "type": 2,
        "nsfw": True,
        "position": 4,
        "permission_overwrites": [permission_overwrite_payload],
        "bitrate": 64000,
        "user_limit": 3,
        "rtc_region": "europe",
        "parent_id": "456",
        "video_quality_mode": 1,
        "last_message_id": 1234567890,
        "flags": 131072,
    }


@pytest.fixture
def guild_news_channel_payload(permission_overwrite_payload):
    return {
        "id": "7777",
        "guild_id": "123",
        "name": "Important Announcements",
        "type": 5,
        "position": 0,
        "permission_overwrites": [permission_overwrite_payload],
        "nsfw": True,
        "topic": "Super Important Announcements",
        "last_message_id": "456",
        "parent_id": "654",
        "last_pin_timestamp": "2020-05-27T15:58:51.545252+00:00",
        "default_auto_archive_duration": 4320,
        "flags": 131072,
    }


@pytest.fixture
def thread_member_payload() -> dict[str, typing.Any]:
    return {
        "id": "123321",
        "user_id": "494949494",
        "join_timestamp": "2022-02-28T01:49:03.599821+00:00",
        "flags": 696969,
        "mute_config": None,
        "muted": False,
    }


@pytest.fixture
def guild_news_thread_payload(thread_member_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
    return {
        "id": "946900871160164393",
        "guild_id": "574921006817476608",
        "parent_id": "881729820747268137",
        "owner_id": "115590097100865541",
        "type": 10,
        "name": "meow",
        "last_message_id": "947692646883803166",
        "thread_metadata": {
            "archived": True,
            "archive_timestamp": "2022-02-28T03:15:04.379000+00:00",
            "auto_archive_duration": 10080,
            "locked": False,
            "create_timestamp": "2022-02-28T03:12:04.379000+00:00",
        },
        "message_count": 1,
        "member_count": 3,
        "rate_limit_per_user": 53,
        "flags": 0,
        "member": thread_member_payload,
    }


@pytest.fixture
def guild_public_thread_payload(thread_member_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
    return {
        "id": "947643783913308301",
        "guild_id": "574921006817476608",
        "parent_id": "744183190998089820",
        "owner_id": "115590097100865541",
        "type": 11,
        "name": "e",
        "last_message_id": "947690877000753252",
        "thread_metadata": {
            "archived": False,
            "archive_timestamp": "2022-02-28T03:05:10.529000+00:00",
            "auto_archive_duration": 1440,
            "locked": False,
            "create_timestamp": "2022-02-28T03:05:09.529000+00:00",
        },
        "message_count": 1,
        "member_count": 3,
        "rate_limit_per_user": 23,
        "flags": 2,
        "applied_tags": ["123", "456"],
        "member": thread_member_payload,
    }


@pytest.fixture
def guild_private_thread_payload(thread_member_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
    return {
        "id": "947690637610844210",
        "guild_id": "574921006817476608",
        "parent_id": "744183190998089820",
        "owner_id": "115590097100865541",
        "type": 12,
        "name": "ea",
        "last_message_id": "947690683144237128",
        "thread_metadata": {
            "archived": False,
            "archive_timestamp": "2022-02-28T03:04:56.247000+00:00",
            "auto_archive_duration": 4320,
            "locked": False,
            "create_timestamp": "2022-02-28T03:04:15.247000+00:00",
            "invitable": True,
        },
        "message_count": 2,
        "member_count": 3,
        "rate_limit_per_user": 0,
        "flags": 0,
        "member": thread_member_payload,
    }


@pytest.fixture
def primary_guild_payload() -> dict[str, typing.Any]:
    return {"identity_guild_id": "554454", "identity_enabled": True, "tag": "HKRI", "badge": "abcd1234"}


@pytest.fixture
def user_payload(primary_guild_payload: dict[str, typing.Any]):
    return {
        "id": "115590097100865541",
        "username": "nyaa",
        "avatar": "b3b24c6d7cbcdec129d5d537067061a8",
        "banner": "a_221313e1e2edsncsncsmcndsc",
        "accent_color": 231321,
        "discriminator": "6127",
        "bot": True,
        "system": True,
        "public_flags": int(user_models.UserFlag.EARLY_VERIFIED_DEVELOPER | user_models.UserFlag.ACTIVE_DEVELOPER),
        "primary_guild": primary_guild_payload,
    }


@pytest.fixture
def custom_emoji_payload():
    return {"id": "691225175349395456", "name": "test", "animated": True}


@pytest.fixture
def known_custom_emoji_payload(user_payload):
    return {
        "id": "12345",
        "name": "testing",
        "animated": False,
        "available": True,
        "roles": ["123", "456"],
        "user": user_payload,
        "require_colons": True,
        "managed": False,
    }


@pytest.fixture
def member_payload(user_payload):
    return {
        "nick": "foobarbaz",
        "roles": ["11111", "22222", "33333", "44444"],
        "joined_at": "2015-04-26T06:26:56.936000+00:00",
        "premium_since": "2019-05-17T06:26:56.936000+00:00",
        "avatar": "estrogen",
        "deaf": False,
        "mute": True,
        "pending": False,
        "user": user_payload,
        "communication_disabled_until": "2021-10-18T06:26:56.936000+00:00",
        "flags": 1,
    }


@pytest.fixture
def presence_activity_payload(custom_emoji_payload):
    return {
        "name": "an activity",
        "type": 1,
        "url": "https://69.420.owouwunyaa",
        "created_at": 1584996792798,
        "timestamps": {"start": 1584996792798, "end": 1999999792798},
        "application_id": "40404040404040",
        "details": "They are doing stuff",
        "state": "STATED",
        "emoji": custom_emoji_payload,
        "party": {"id": "spotify:3234234234", "size": [2, 5]},
        "assets": {
            "large_image": "34234234234243",
            "large_text": "LARGE TEXT",
            "small_image": "3939393",
            "small_text": "small text",
        },
        "secrets": {"join": "who's a good secret?", "spectate": "I'm a good secret", "match": "No."},
        "instance": True,
        "flags": 3,
        "buttons": ["owo", "no"],
    }


@pytest.fixture
def member_presence_payload(user_payload, presence_activity_payload):
    return {
        "user": user_payload,
        "activity": presence_activity_payload,
        "guild_id": "44004040",
        "status": "dnd",
        "activities": [presence_activity_payload],
        "client_status": {"desktop": "online", "mobile": "idle", "web": "dnd", "vr": "online"},
    }


@pytest.fixture
def guild_role_payload():
    return {
        "id": "41771983423143936",
        "name": "WE DEM BOYZZ!!!!!!",
        "color": 3_447_003,
        "colors": {"primary_color": 3_447_003, "secondary_color": 16_759_788, "tertiary_color": 16_761_760},
        "hoist": True,
        "unicode_emoji": "\N{OK HAND SIGN}",
        "icon": "abc123hash",
        "position": 0,
        "permissions": "66321471",
        "managed": False,
        "mentionable": False,
        "tags": {
            "bot_id": "123",
            "integration_id": "456",
            "premium_subscriber": None,
            "guild_connections": None,
            "available_for_purchase": None,
            "subscription_listing_id": "9876",
        },
    }


@pytest.fixture
def voice_state_payload(member_payload):
    return {
        "guild_id": "929292929292992",
        "channel_id": "157733188964188161",
        "user_id": "115590097100865541",
        "member": member_payload,
        "session_id": "90326bd25d71d39b9ef95b299e3872ff",
        "deaf": True,
        "mute": True,
        "self_deaf": False,
        "self_mute": True,
        "self_stream": True,
        "self_video": True,
        "suppress": False,
        "request_to_speak_timestamp": "2021-04-17T10:11:19.970105+00:00",
    }


def test__with_int_cast():
    cast = mock.Mock()

    assert entity_factory._with_int_cast(cast)("42") is cast.return_value
    cast.assert_called_once_with(42)


def test__deserialize_seconds_timedelta():
    assert entity_factory._deserialize_seconds_timedelta(30) == datetime.timedelta(seconds=30)


def test__deserialize_day_timedelta():
    assert entity_factory._deserialize_day_timedelta("4") == datetime.timedelta(days=4)


def test__deserialize_max_uses_returns_int():
    assert entity_factory._deserialize_max_uses(120) == 120


def test__deserialize_max_uses_returns_none_when_zero():
    # Yes, I changed this from float("inf") so that it returns None. I did this
    # to provide some level of consistency with `max_age`. We need to revisit
    # this if possible.
    assert entity_factory._deserialize_max_uses(0) is None


def test__deserialize_max_age_returns_timedelta():
    assert entity_factory._deserialize_max_age(120) == datetime.timedelta(seconds=120)


def test__deserialize_max_age_returns_null():
    assert entity_factory._deserialize_max_age(0) is None


@pytest.fixture
def mock_app() -> traits.RESTAware:
    return mock.Mock()


@pytest.fixture
def entity_factory_impl(mock_app) -> entity_factory.EntityFactoryImpl:
    return hikari_test_helpers.mock_class_namespace(entity_factory.EntityFactoryImpl, slots_=False)(mock_app)


class TestGatewayGuildDefinition:
    def test_id_property(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "123123451234"}, user_id=snowflakes.Snowflake(43123)
        )

        assert guild_definition.id == 123123451234

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_channels(
        self,
        entity_factory_impl,
        guild_text_channel_payload,
        guild_voice_channel_payload,
        guild_news_channel_payload,
        as_raw,
    ):
        channels = [guild_text_channel_payload, guild_voice_channel_payload, guild_news_channel_payload]
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "channels": _maybe_raw(channels, as_raw)}, user_id=snowflakes.Snowflake(43123)
        )

        assert guild_definition.channels() == {
            123: entity_factory_impl.deserialize_guild_text_channel(
                guild_text_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
            555: entity_factory_impl.deserialize_guild_voice_channel(
                guild_voice_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
            7777: entity_factory_impl.deserialize_guild_news_channel(
                guild_news_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
        }

    def test_channels_returns_cached_values(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537"}, user_id=snowflakes.Snowflake(43123)
        )
        mock_channel = object()
        guild_definition._channels = {"123321": mock_channel}
        entity_factory_impl.deserialize_guild_text_channel = mock.Mock()
        entity_factory_impl.deserialize_guild_voice_channel = mock.Mock()
        entity_factory_impl.deserialize_guild_news_channel = mock.Mock()

        assert guild_definition.channels() == {"123321": mock_channel}

        entity_factory_impl.deserialize_guild_text_channel.assert_not_called()
        entity_factory_impl.deserialize_guild_voice_channel.assert_not_called()
        entity_factory_impl.deserialize_guild_news_channel.assert_not_called()

    def test_channels_ignores_unrecognised_channels(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "9494949", "channels": [{"id": 123, "type": 1000}]}, user_id=snowflakes.Snowflake(43123)
        )

        assert guild_definition.channels() == {}

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_channels_keeps_recognised_channels_next_to_unrecognised_ones(
        self, entity_factory_impl, guild_text_channel_payload, as_raw
    ):
        channels = [{"id": 1, "type": 1000}, guild_text_channel_payload]
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "9494949", "channels": _maybe_raw(channels, as_raw)}, user_id=snowflakes.Snowflake(43123)
        )

        assert guild_definition.channels() == {
            123: entity_factory_impl.deserialize_guild_text_channel(guild_text_channel_payload)
        }
        assert isinstance(guild_definition.channels()[123], channel_models.GuildTextChannel)

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_emojis(self, entity_factory_impl, known_custom_emoji_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "emojis": _maybe_raw([known_custom_emoji_payload], as_raw)},
            user_id=snowflakes.Snowflake(43123),
        )

        assert guild_definition.emojis() == {
            12345: entity_factory_impl.deserialize_known_custom_emoji(
                known_custom_emoji_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }

    def test_emojis_returns_cached_values(self, entity_factory_impl):
        mock_emoji = object()
        entity_factory_impl.deserialize_known_custom_emoji = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._emojis = {"21323232": mock_emoji}

        assert guild_definition.emojis() == {"21323232": mock_emoji}

        entity_factory_impl.deserialize_known_custom_emoji.assert_not_called()

    def test_guild(self, entity_factory_impl, mock_app):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "afk_channel_id": "99998888777766",
                "afk_timeout": 1200,
                "application_id": "39494949",
                "banner": "1a2b3c",
                "default_message_notifications": 1,
                "description": "This is a server I guess, its a bit crap though",
                "discovery_splash": "famfamFAMFAMfam",
                "embed_channel_id": "9439394949",
                "embed_enabled": True,
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": "1a2b3c4d",
                "id": "265828729970753537",
                "joined_at": "2019-05-17T06:26:56.936000+00:00",
                "large": False,
                "max_members": 25000,
                "max_presences": 250,
                "max_video_channel_users": 25,
                "member_count": 14,
                "mfa_level": 1,
                "name": "L33t guild",
                "owner_id": "6969696",
                "preferred_locale": "en-GB",
                "premium_subscription_count": 1,
                "premium_tier": 2,
                "public_updates_channel_id": "33333333",
                "rules_channel_id": "42042069",
                "splash": "0ff0ff0ff",
                "system_channel_flags": 3,
                "system_channel_id": "19216801",
                "unavailable": False,
                "vanity_url_code": "loool",
                "verification_level": 4,
                "widget_channel_id": "9439394949",
                "widget_enabled": True,
                "nsfw_level": 0,
            },
            user_id=snowflakes.Snowflake(43123),
        )

        guild = guild_definition.guild()
        assert guild.app is mock_app
        assert guild.id == 265828729970753537
        assert guild.name == "L33t guild"
        assert guild.icon_hash == "1a2b3c4d"
        assert guild.features == [
            guild_models.GuildFeature.ANIMATED_ICON,
            guild_models.GuildFeature.MORE_EMOJI,
            guild_models.GuildFeature.NEWS,
            "SOME_UNDOCUMENTED_FEATURE",
        ]
        assert guild.incidents.invites_disabled_until is None
        assert guild.incidents.dms_disabled_until is None
        assert guild.incidents.dm_spam_detected_at == datetime.datetime(2015, 5, 13, 1, 1, 1, 1, tzinfo=datetime.UTC)
        assert guild.incidents.raid_detected_at is None
        assert guild.splash_hash == "0ff0ff0ff"
        assert guild.discovery_splash_hash == "famfamFAMFAMfam"
        assert guild.owner_id == 6969696
        assert guild.afk_channel_id == 99998888777766
        assert guild.afk_timeout == datetime.timedelta(seconds=1200)
        assert guild.verification_level == guild_models.GuildVerificationLevel.VERY_HIGH
        assert guild.default_message_notifications == guild_models.GuildMessageNotificationsLevel.ONLY_MENTIONS
        assert guild.explicit_content_filter == guild_models.GuildExplicitContentFilterLevel.ALL_MEMBERS
        assert guild.mfa_level == guild_models.GuildMFALevel.ELEVATED
        assert guild.application_id == 39494949
        assert guild.widget_channel_id == 9439394949
        assert guild.is_widget_enabled is True
        assert guild.system_channel_id == 19216801
        assert guild.system_channel_flags == guild_models.GuildSystemChannelFlag(3)
        assert guild.rules_channel_id == 42042069
        assert guild.joined_at == datetime.datetime(2019, 5, 17, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert guild.is_large is False
        assert guild.member_count == 14
        assert guild.max_video_channel_users == 25
        assert guild.vanity_url_code == "loool"
        assert guild.description == "This is a server I guess, its a bit crap though"
        assert guild.banner_hash == "1a2b3c"
        assert guild.premium_tier == guild_models.GuildPremiumTier.TIER_2
        assert guild.premium_subscription_count == 1
        assert guild.preferred_locale == "en-GB"
        assert guild.public_updates_channel_id == 33333333
        assert guild.nsfw_level == guild_models.GuildNSFWLevel.DEFAULT

    def test_guild_with_unset_fields(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "afk_channel_id": "99998888777766",
                "afk_timeout": 1200,
                "application_id": "39494949",
                "banner": "1a2b3c",
                "default_message_notifications": 1,
                "description": "This is a server I guess, its a bit crap though",
                "discovery_splash": "famfamFAMFAMfam",
                "emojis": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": "1a2b3c4d",
                "id": "265828729970753537",
                "mfa_level": 1,
                "name": "L33t guild",
                "owner_id": "6969696",
                "preferred_locale": "en-GB",
                "premium_tier": 2,
                "public_updates_channel_id": "33333333",
                "roles": [],
                "rules_channel_id": "42042069",
                "splash": "0ff0ff0ff",
                "system_channel_flags": 3,
                "system_channel_id": "19216801",
                "vanity_url_code": "loool",
                "verification_level": 4,
                "nsfw_level": 0,
            },
            user_id=snowflakes.Snowflake(43123),
        )
        guild = guild_definition.guild()
        assert guild.joined_at is None
        assert guild.is_large is None
        assert guild.max_video_channel_users is None
        assert guild.member_count is None
        assert guild.premium_subscription_count is None
        assert guild.widget_channel_id is None
        assert guild.is_widget_enabled is None

    def test_guild_with_null_fields(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "afk_channel_id": None,
                "afk_timeout": 1200,
                "application_id": None,
                "banner": None,
                "channels": [],
                "default_message_notifications": 1,
                "description": None,
                "discovery_splash": None,
                "embed_channel_id": None,
                "embed_enabled": True,
                "emojis": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": None,
                "id": "265828729970753537",
                "joined_at": "2019-05-17T06:26:56.936000+00:00",
                "large": False,
                "max_members": 25000,
                "max_presences": None,
                "max_video_channel_users": 25,
                "member_count": 14,
                "members": [],
                "mfa_level": 1,
                "name": "L33t guild",
                "owner_id": "6969696",
                "permissions": 66_321_471,
                "preferred_locale": "en-GB",
                "premium_subscription_count": None,
                "premium_tier": 2,
                "presences": [],
                "public_updates_channel_id": None,
                "roles": [],
                "rules_channel_id": None,
                "splash": None,
                "system_channel_flags": 3,
                "system_channel_id": None,
                "unavailable": False,
                "vanity_url_code": None,
                "verification_level": 4,
                "voice_states": [],
                "widget_channel_id": None,
                "widget_enabled": True,
                "nsfw_level": 0,
            },
            user_id=snowflakes.Snowflake(43123),
        )
        guild = guild_definition.guild()
        assert guild.icon_hash is None
        assert guild.splash_hash is None
        assert guild.discovery_splash_hash is None
        assert guild.afk_channel_id is None
        assert guild.application_id is None
        assert guild.widget_channel_id is None
        assert guild.system_channel_id is None
        assert guild.rules_channel_id is None
        assert guild.vanity_url_code is None
        assert guild.description is None
        assert guild.banner_hash is None
        assert guild.premium_subscription_count is None
        assert guild.public_updates_channel_id is None

    def test_guild_returns_cached_values(self, entity_factory_impl):
        mock_guild = object()
        entity_factory_impl.set_guild_attributes = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "9393939"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._guild = mock_guild

        assert guild_definition.guild() is mock_guild

        entity_factory_impl.set_guild_attributes.assert_not_called()

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_members(self, entity_factory_impl, member_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "members": _maybe_raw([member_payload], as_raw)},
            user_id=snowflakes.Snowflake(43123),
        )

        assert guild_definition.members() == {
            115590097100865541: entity_factory_impl.deserialize_member(
                member_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }

    def test_members_returns_cached_values(self, entity_factory_impl):
        mock_member = object()
        entity_factory_impl.deserialize_member = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "92929292"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._members = {"93939393": mock_member}

        assert guild_definition.members() == {"93939393": mock_member}

        entity_factory_impl.deserialize_member.assert_not_called()

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_presences(self, entity_factory_impl, member_presence_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "presences": _maybe_raw([member_presence_payload], as_raw)},
            user_id=snowflakes.Snowflake(43123),
        )
        expected = entity_factory_impl.deserialize_member_presence(
            member_presence_payload, guild_id=snowflakes.Snowflake(265828729970753537)
        )

        presences = guild_definition.presences()

        assert presences == {115590097100865541: expected}
        # Presences only compare their IDs.
        assert presences[115590097100865541].guild_id == 265828729970753537
        assert presences[115590097100865541].activities == expected.activities
        assert presences[115590097100865541].client_status == expected.client_status

    def test_presences_returns_cached_values(self, entity_factory_impl):
        mock_presence = object()
        entity_factory_impl.deserialize_member_presence = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "29292992"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._presences = {"3939393993": mock_presence}

        assert guild_definition.presences() == {"3939393993": mock_presence}

        entity_factory_impl.deserialize_member_presence.assert_not_called()

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_roles(self, entity_factory_impl, guild_role_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "roles": _maybe_raw([guild_role_payload], as_raw)},
            user_id=snowflakes.Snowflake(43123),
        )

        assert guild_definition.roles() == {
            41771983423143936: entity_factory_impl.deserialize_role(
                guild_role_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }

    def test_roles_returns_cached_values(self, entity_factory_impl):
        mock_role = object()
        entity_factory_impl.deserialize_role = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "9292929"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._roles = {"32132123123": mock_role}

        assert guild_definition.roles() == {"32132123123": mock_role}

        entity_factory_impl.deserialize_role.assert_not_called()

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_threads(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
        as_raw: bool,
    ):
        threads = [guild_news_thread_payload, guild_public_thread_payload, guild_private_thread_payload]
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "4312312312", "threads": _maybe_raw(threads, as_raw)}, user_id=snowflakes.Snowflake(43123443223)
        )

        assert guild_definition.threads() == {
            947643783913308301: entity_factory_impl.deserialize_guild_public_thread(
                guild_public_thread_payload,
                guild_id=snowflakes.Snowflake(4312312312),
                user_id=snowflakes.Snowflake(43123443223),
            ),
            947690637610844210: entity_factory_impl.deserialize_guild_private_thread(
                guild_private_thread_payload,
                guild_id=snowflakes.Snowflake(4312312312),
                user_id=snowflakes.Snowflake(43123443223),
            ),
            946900871160164393: entity_factory_impl.deserialize_guild_news_thread(
                guild_news_thread_payload,
                guild_id=snowflakes.Snowflake(4312312312),
                user_id=snowflakes.Snowflake(43123443223),
            ),
        }
        for thread_id, thread in guild_definition.threads().items():
            assert thread.member is not None
            assert type(thread.member) is channel_models.ThreadMember
            assert thread.member.thread_id == thread_id
            assert thread.member.user_id == 43123443223

    def test_threads_returns_cached_values(self, entity_factory_impl: entity_factory.EntityFactoryImpl):
        mock_thread = object()
        entity_factory_impl.deserialize_guild_thread = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "92929292"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._threads = {54312312: mock_thread}

        assert guild_definition.threads() == {54312312: mock_thread}

        entity_factory_impl.deserialize_guild_thread.assert_not_called()

    def test_threads_when_no_threads_field(self, entity_factory_impl: entity_factory.EntityFactoryImpl):
        entity_factory_impl.deserialize_guild_thread = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "92929292"}, user_id=snowflakes.Snowflake(43123)
        )

        with pytest.raises(LookupError, match="'threads' not in payload"):
            guild_definition.threads()

        entity_factory_impl.deserialize_guild_thread.assert_not_called()

    def test_threads_ignores_unrecognised_and_threads(self, entity_factory_impl: entity_factory.EntityFactoryImpl):
        thread_types = {*channel_models.ChannelType, -99999}.difference(
            {
                channel_models.ChannelType.GUILD_PRIVATE_THREAD,
                channel_models.ChannelType.GUILD_NEWS_THREAD,
                channel_models.ChannelType.GUILD_PUBLIC_THREAD,
            }
        )
        threads = [{"id": str(id_), "type": type_} for id_, type_ in zip(iter(range(len(thread_types))), thread_types)]
        assert threads
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "4212312", "threads": threads}, user_id=123321
        )

        assert guild_definition.threads() == {}

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_voice_states(self, entity_factory_impl, member_payload, voice_state_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "id": "265828729970753537",
                "voice_states": _maybe_raw([voice_state_payload], as_raw),
                "members": _maybe_raw([member_payload], as_raw),
            },
            user_id=snowflakes.Snowflake(43123),
        )
        assert guild_definition.voice_states() == {
            115590097100865541: entity_factory_impl.deserialize_voice_state(
                voice_state_payload,
                guild_id=snowflakes.Snowflake(265828729970753537),
                member=entity_factory_impl.deserialize_member(
                    member_payload, guild_id=snowflakes.Snowflake(265828729970753537)
                ),
            )
        }

    def test_voice_states_returns_cached_values(self, entity_factory_impl):
        mock_voice_state = object()
        entity_factory_impl.deserialize_voice_state = mock.Mock()
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "292929"}, user_id=snowflakes.Snowflake(43123)
        )
        guild_definition._voice_states = {"9393939393": mock_voice_state}

        assert guild_definition.voice_states() == {"9393939393": mock_voice_state}

        entity_factory_impl.deserialize_voice_state.assert_not_called()


class TestEntityFactoryImpl:
    def test_app(self, entity_factory_impl, mock_app):
        assert entity_factory_impl.app is mock_app

    ######################
    # APPLICATION MODELS #
    ######################

    @pytest.fixture
    def partial_integration(self):
        return {
            "id": "123123123123123",
            "name": "A Name",
            "type": "twitch",
            "account": {"name": "twitchUsername", "id": "123123"},
        }

    @pytest.fixture
    def own_connection_payload(self, partial_integration):
        return {
            "friend_sync": False,
            "id": "2513849648abc",
            "integrations": [partial_integration],
            "name": "FS",
            "revoked": False,
            "show_activity": True,
            "type": "twitter",
            "verified": True,
            "visibility": 0,
        }

    def test_deserialize_own_connection(self, entity_factory_impl, own_connection_payload, partial_integration):
        own_connection = entity_factory_impl.deserialize_own_connection(own_connection_payload)
        assert own_connection.id == "2513849648abc"
        assert own_connection.name == "FS"
        assert own_connection.type == "twitter"
        assert own_connection.is_revoked is False
        assert own_connection.integrations == [entity_factory_impl.deserialize_partial_integration(partial_integration)]
        assert own_connection.is_verified is True
        assert own_connection.is_friend_sync_enabled is False
        assert own_connection.is_activity_visible is True
        assert own_connection.visibility == application_models.ConnectionVisibility.NONE
        assert isinstance(own_connection, application_models.OwnConnection)

    def test_deserialize_own_connection_with_nullable_and_optional_fields(
        self, entity_factory_impl, own_connection_payload
    ):
        del own_connection_payload["integrations"]
        del own_connection_payload["revoked"]
        own_connection = entity_factory_impl.deserialize_own_connection(own_connection_payload)
        assert own_connection.id == "2513849648abc"
        assert own_connection.name == "FS"
        assert own_connection.type == "twitter"
        assert own_connection.is_revoked is False
        assert own_connection.integrations == []
        assert own_connection.is_verified is True
        assert own_connection.is_friend_sync_enabled is False
        assert own_connection.is_activity_visible is True
        assert own_connection.visibility == application_models.ConnectionVisibility.NONE
        assert isinstance(own_connection, application_models.OwnConnection)

    @pytest.fixture
    def own_guild_payload(self):
        return {
            "id": "152559372126519269",
            "name": "Isopropyl",
            "icon": "d4a983885dsaa7691ce8bcaaf945a",
            "owner": False,
            "permissions": "2147483647",
            "features": ["DISCOVERABLE", "FORCE_RELAY"],
            "approximate_member_count": 3268,
            "approximate_presence_count": 784,
        }

    def test_deserialize_own_guild(self, entity_factory_impl, mock_app, own_guild_payload):
        own_guild = entity_factory_impl.deserialize_own_guild(own_guild_payload)

        assert own_guild.id == 152559372126519269
        assert own_guild.name == "Isopropyl"
        assert own_guild.icon_hash == "d4a983885dsaa7691ce8bcaaf945a"
        assert own_guild.features == [guild_models.GuildFeature.DISCOVERABLE, "FORCE_RELAY"]
        assert own_guild.is_owner is False
        assert own_guild.my_permissions == permission_models.Permissions(2147483647)
        assert own_guild.approximate_member_count == 3268
        assert own_guild.approximate_active_member_count == 784

    def test_deserialize_own_guild_with_null_and_unset_fields(self, entity_factory_impl):
        own_guild = entity_factory_impl.deserialize_own_guild(
            {
                "id": "152559372126519269",
                "name": "Isopropyl",
                "icon": None,
                "owner": False,
                "permissions": "2147483647",
                "features": ["DISCOVERABLE", "FORCE_RELAY"],
                "approximate_member_count": 3268,
                "approximate_presence_count": 784,
            }
        )
        assert own_guild.icon_hash is None

    @pytest.fixture
    def role_connection_payload(self):
        return {
            "platform_name": "Muck",
            "platform_username": "Muck Muck Muck",
            "metadata": {"key": "value", "key2": "value2"},
        }

    def test_deserialize_own_application_role_connection(self, entity_factory_impl, role_connection_payload):
        role_connection = entity_factory_impl.deserialize_own_application_role_connection(role_connection_payload)

        assert role_connection.platform_name == "Muck"
        assert role_connection.platform_username == "Muck Muck Muck"
        assert role_connection.metadata == {"key": "value", "key2": "value2"}
        assert isinstance(role_connection, application_models.OwnApplicationRoleConnection)

    @pytest.fixture
    def owner_payload(self, user_payload):
        return {**user_payload, "flags": 1 << 10}

    @pytest.fixture
    def application_payload(self, owner_payload, user_payload):
        return {
            "id": "209333111222",
            "name": "Dream Sweet in Sea Major",
            "icon": "iwiwiwiwiw",
            "description": "I am an application",
            "rpc_origins": ["127.0.0.0"],
            "bot_public": True,
            "bot_require_code_grant": False,
            "owner": owner_payload,
            "verify_key": "698c5d0859abb686be1f8a19e0e7634d8471e33817650f9fb29076de227bca90",
            "flags": 65536,
            "flags_new": "2147549184",
            "team": {
                "icon": "hashtag",
                "id": "202020202",
                "name": "Hikari Development",
                "members": [
                    {"membership_state": 1, "permissions": ["*"], "team_id": "209333111222", "user": user_payload}
                ],
                "owner_user_id": "393030292",
            },
            "cover_image": "hashmebaby",
            "privacy_policy_url": "hahaha://hahaha",
            "terms_of_service_url": "haha2:2h2h2h2",
            "role_connections_verification_url": "https://verifymethis.com",
            "custom_install_url": "https://dontinstallme.com",
            "tags": ["i", "like", "hikari"],
            "install_params": {"scopes": ["bot", "applications.commands"], "permissions": 8},
            "approximate_guild_count": 10000,
            "approximate_user_install_count": 10001,
            "integration_types_config": {
                "0": {"oauth2_install_params": {"scopes": ["applications.commands", "bot"], "permissions": "0"}},
                "1": {},
            },
            "event_webhooks_url": "https://eventme.com",
            "event_webhooks_status": 2,
            "event_webhooks_types": ["APPLICATION_AUTHORIZED"],
            "guild_id": "4949494949",
            "guild": {"id": "4949494949", "name": "Hikari Support", "icon": "supporticon"},
        }

    def test_deserialize_application(
        self, entity_factory_impl, mock_app, application_payload, owner_payload, user_payload
    ):
        application = entity_factory_impl.deserialize_application(application_payload)

        assert application.app is mock_app
        assert application.id == 209333111222
        assert application.name == "Dream Sweet in Sea Major"
        assert application.description == "I am an application"
        assert application.is_bot_public is True
        assert application.is_bot_code_grant_required is False
        assert application.owner == entity_factory_impl.deserialize_user(owner_payload)
        assert application.rpc_origins == ["127.0.0.0"]
        assert (
            application.public_key
            == b'i\x8c]\x08Y\xab\xb6\x86\xbe\x1f\x8a\x19\xe0\xe7cM\x84q\xe38\x17e\x0f\x9f\xb2\x90v\xde"{\xca\x90'
        )
        assert application.flags == application_models.ApplicationFlags(2147549184)
        assert application_models.ApplicationFlags.VERIFICATION_PENDING_GUILD_LIMIT in application.flags
        assert application.privacy_policy_url == "hahaha://hahaha"
        assert application.terms_of_service_url == "haha2:2h2h2h2"
        assert application.role_connections_verification_url == "https://verifymethis.com"
        assert application.custom_install_url == "https://dontinstallme.com"
        assert application.tags == ["i", "like", "hikari"]
        assert application.icon_hash == "iwiwiwiwiw"
        assert application.approximate_guild_count == 10000
        assert application.approximate_user_install_count == 10001
        # Install Parameters
        assert application.install_parameters.scopes == [
            application_models.OAuth2Scope.BOT,
            application_models.OAuth2Scope.APPLICATIONS_COMMANDS,
        ]
        assert application.install_parameters.permissions == permission_models.Permissions.ADMINISTRATOR
        assert isinstance(application.install_parameters, application_models.ApplicationInstallParameters)
        # Team
        assert application.team.id == 202020202
        assert application.team.name == "Hikari Development"
        assert application.team.icon_hash == "hashtag"
        assert application.team.owner_id == 393030292
        assert isinstance(application.team, application_models.Team)
        # TeamMember
        assert len(application.team.members) == 1
        member = application.team.members[115590097100865541]
        assert member.membership_state == application_models.TeamMembershipState.INVITED
        assert member.permissions == ["*"]
        assert member.team_id == 209333111222
        assert member.user == entity_factory_impl.deserialize_user(user_payload)
        assert isinstance(member, application_models.TeamMember)

        # IntegrationTypesConfig
        guild_integration_config = application.integration_types_config[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ]
        assert isinstance(guild_integration_config, application_models.ApplicationIntegrationConfiguration)
        assert guild_integration_config.oauth2_install_parameters

        assert guild_integration_config.oauth2_install_parameters.scopes == [
            application_models.OAuth2Scope.APPLICATIONS_COMMANDS,
            application_models.OAuth2Scope.BOT,
        ]
        assert guild_integration_config.oauth2_install_parameters.permissions == permission_models.Permissions.NONE

        user_integration_config = application.integration_types_config[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ]
        assert isinstance(user_integration_config, application_models.ApplicationIntegrationConfiguration)

        assert user_integration_config.oauth2_install_parameters is None

        assert application.cover_image_hash == "hashmebaby"
        assert application.event_webhooks_url == "https://eventme.com"
        assert application.event_webhooks_status == application_models.ApplicationEventWebhookStatus.ENABLED
        assert application.event_webhooks_types == [
            application_models.ApplicationEventWebhookType.APPLICATION_AUTHORIZED
        ]
        assert application.guild_id == 4949494949
        assert application.guild.app is mock_app
        assert application.guild.id == 4949494949
        assert application.guild.name == "Hikari Support"
        assert application.guild.icon_hash == "supporticon"
        assert isinstance(application.guild, guild_models.PartialGuild)
        assert isinstance(application, application_models.Application)

    def test_deserialize_application_with_unset_fields(self, entity_factory_impl, mock_app, owner_payload):
        application = entity_factory_impl.deserialize_application(
            {
                "id": "209333111222",
                "name": "Dream Sweet in Sea Major",
                "description": "I am an application",
                "bot_public": True,
                "bot_require_code_grant": False,
                "verify_key": "1232313223",
                "flags": 0,
                "flags_new": "0",
                "owner": owner_payload,
                "approximate_guild_count": 10000,
                "approximate_user_install_count": 10001,
            }
        )

        assert application.rpc_origins is None
        assert application.team is None
        assert application.icon_hash is None
        assert application.cover_image_hash is None
        assert application.privacy_policy_url is None
        assert application.terms_of_service_url is None
        assert application.role_connections_verification_url is None
        assert application.event_webhooks_url is None
        assert application.event_webhooks_status is application_models.ApplicationEventWebhookStatus.DISABLED
        assert application.event_webhooks_types == []
        assert application.guild_id is None
        assert application.guild is None

    def test_deserialize_application_with_only_guild(self, entity_factory_impl, application_payload):
        del application_payload["guild_id"]

        application = entity_factory_impl.deserialize_application(application_payload)

        assert application.guild_id == 4949494949
        assert application.guild.id == 4949494949

    def test_deserialize_application_with_only_guild_id(self, entity_factory_impl, application_payload):
        del application_payload["guild"]

        application = entity_factory_impl.deserialize_application(application_payload)

        assert application.guild_id == 4949494949
        assert application.guild is None

    def test_deserialize_application_with_null_fields(self, entity_factory_impl, mock_app, owner_payload):
        application = entity_factory_impl.deserialize_application(
            {
                "id": "209333111222",
                "name": "Dream Sweet in Sea Major",
                "icon": None,
                "description": "",
                "team": None,
                "owner": owner_payload,
                "bot_public": True,
                "bot_require_code_grant": False,
                "verify_key": "1232313223",
                "flags": 0,
                "flags_new": "0",
                "approximate_guild_count": 10000,
                "approximate_user_install_count": 10001,
                "event_webhooks_url": None,
            }
        )

        assert application.description is None
        assert application.icon_hash is None
        assert application.terms_of_service_url is None
        assert application.privacy_policy_url is None
        assert application.custom_install_url is None
        assert application.role_connections_verification_url is None
        assert application.cover_image_hash is None
        assert application.team is None
        assert application.install_parameters is None
        assert application.tags == []
        assert application.event_webhooks_url is None

    @pytest.fixture
    def invite_application_payload(self):
        return {
            "id": "773336526917861400",
            "name": "Betrayal.io",
            "icon": "0227b2e89ea08d666c43003fbadbc72a",
            "description": "Play inside Discord with your friends!",
            "cover_image": "0227b2e89ea08d666c43003fbadbc72a (but as cover)",
            "verify_key": "1bf78fdbfcbabe2e1256f9b133818976591203a22febabba5ff89f86f24760ff",
        }

    @pytest.fixture
    def activity_instance_payload(self):
        return {
            "application_id": "1215413995645968394",
            "instance_id": "i-1276580072400224306-gc-912952092627435520-912954213460484116",
            "launch_id": "1276580072400224306",
            "location": {
                "id": "gc-912952092627435520-912954213460484116",
                "kind": "gc",
                "channel_id": "912954213460484116",
                "guild_id": "912952092627435520",
            },
            "users": ["205519959982473217", "115590097100865541"],
        }

    def test_deserialize_activity_instance(self, entity_factory_impl, activity_instance_payload):
        activity_instance = entity_factory_impl.deserialize_activity_instance(activity_instance_payload)

        assert activity_instance.application_id == 1215413995645968394
        assert activity_instance.instance_id == "i-1276580072400224306-gc-912952092627435520-912954213460484116"
        assert activity_instance.launch_id == 1276580072400224306
        assert activity_instance.location.id == "gc-912952092627435520-912954213460484116"
        assert activity_instance.location.kind is application_models.ActivityLocationKind.GUILD_CHANNEL
        assert activity_instance.location.channel_id == 912954213460484116
        assert activity_instance.location.guild_id == 912952092627435520
        assert activity_instance.users == [205519959982473217, 115590097100865541]
        assert isinstance(activity_instance, application_models.ActivityInstance)
        assert isinstance(activity_instance.location, application_models.ActivityLocation)

    @pytest.mark.parametrize("guild_id_field", [{"guild_id": None}, {}])
    def test_deserialize_activity_instance_when_no_guild(
        self, entity_factory_impl, activity_instance_payload, guild_id_field
    ):
        activity_instance_payload["location"] = {
            "id": "pc-912954213460484116",
            "kind": "pc",
            "channel_id": "912954213460484116",
            **guild_id_field,
        }

        activity_instance = entity_factory_impl.deserialize_activity_instance(activity_instance_payload)

        assert activity_instance.location.kind is application_models.ActivityLocationKind.PRIVATE_CHANNEL
        assert activity_instance.location.guild_id is None

    @pytest.fixture
    def authorization_information_payload(self, user_payload):
        return {
            "application": {
                "id": "4123123123123",
                "name": "abotnotabot",
                "icon": "7c635c3cc8c7b109d254d8fcc1be85e6",
                "description": "2123",
                "hook": True,
                "bot_public": True,
                "bot_require_code_grant": False,
                "verify_key": "6f6b6f6b6f646f646f646f",
                "terms_of_service_url": "htttpyptptp",
                "privacy_policy_url": "hphphphphph",
            },
            "scopes": ["identify", "guilds", "applications.commands.update"],
            "expires": "2021-02-01T18:03:20.888000+00:00",
            "user": user_payload,
        }

    def test_deserialize_authorization_information(
        self, entity_factory_impl, authorization_information_payload, user_payload
    ):
        authorization_information = entity_factory_impl.deserialize_authorization_information(
            authorization_information_payload
        )
        # AuthorizationApplication
        application = authorization_information.application
        assert application.id == 4123123123123
        assert application.name == "abotnotabot"
        assert application.description == "2123"
        assert application.icon_hash == "7c635c3cc8c7b109d254d8fcc1be85e6"
        assert application.public_key == b"okokodododo"
        assert application.is_bot_public is True
        assert application.is_bot_code_grant_required is False
        assert application.terms_of_service_url == "htttpyptptp"
        assert application.privacy_policy_url == "hphphphphph"
        assert isinstance(application, application_models.AuthorizationApplication)

        assert authorization_information.expires_at == datetime.datetime(
            2021, 2, 1, 18, 3, 20, 888000, tzinfo=datetime.UTC
        )
        assert authorization_information.scopes == ["identify", "guilds", "applications.commands.update"]
        assert authorization_information.user == entity_factory_impl.deserialize_user(user_payload)

    def test_deserialize_authorization_information_with_unset_fields(
        self, entity_factory_impl, authorization_information_payload
    ):
        del authorization_information_payload["application"]["icon"]
        del authorization_information_payload["application"]["bot_public"]
        del authorization_information_payload["application"]["bot_require_code_grant"]
        del authorization_information_payload["application"]["terms_of_service_url"]
        del authorization_information_payload["application"]["privacy_policy_url"]
        del authorization_information_payload["user"]
        authorization_information = entity_factory_impl.deserialize_authorization_information(
            authorization_information_payload
        )

        assert authorization_information.user is None
        assert authorization_information.application.icon_hash is None
        assert authorization_information.application.is_bot_public is None
        assert authorization_information.application.is_bot_code_grant_required is None
        assert authorization_information.application.terms_of_service_url is None
        assert authorization_information.application.privacy_policy_url is None

    @pytest.fixture
    def application_connection_metadata_record_payload(self):
        return {
            "type": 7,
            "key": "developer_value",
            "name": "A thing",
            "description": "Description of the thing",
            "name_localizations": {"en-UK": "A thing (but in Bri'ish)", "es": "Una cosa"},
            "description_localizations": {
                "en-UK": "Description of the thing (but in Bri'ish)",
                "es": "Descripción de la cosa",
            },
        }

    def test_deserialize_application_connection_metadata_record(
        self, entity_factory_impl, application_connection_metadata_record_payload
    ):
        record = entity_factory_impl.deserialize_application_connection_metadata_record(
            application_connection_metadata_record_payload
        )

        assert record.type == application_models.ApplicationRoleConnectionMetadataRecordType.BOOLEAN_EQUAL
        assert record.key == "developer_value"
        assert record.name == "A thing"
        assert record.description == "Description of the thing"
        assert record.name_localizations == {"en-UK": "A thing (but in Bri'ish)", "es": "Una cosa"}
        assert record.description_localizations == {
            "en-UK": "Description of the thing (but in Bri'ish)",
            "es": "Descripción de la cosa",
        }

    def test_deserialize_application_connection_metadata_record_with_missing_fields(
        self, entity_factory_impl, application_connection_metadata_record_payload
    ):
        del application_connection_metadata_record_payload["name_localizations"]
        del application_connection_metadata_record_payload["description_localizations"]

        record = entity_factory_impl.deserialize_application_connection_metadata_record(
            application_connection_metadata_record_payload
        )

        assert record.name_localizations == {}
        assert record.description_localizations == {}

    def test_serialize_application_connection_metadata_record(self, entity_factory_impl):
        record = application_models.ApplicationRoleConnectionMetadataRecord(
            type=application_models.ApplicationRoleConnectionMetadataRecordType.BOOLEAN_EQUAL,
            key="some_key",
            name="Testing this out",
            description="Describing this out",
            name_localizations={"some_language": "Its name localization"},
            description_localizations={"some_other_language": "Its description localization"},
        )

        expected_result = {
            "type": 7,
            "key": "some_key",
            "name": "Testing this out",
            "description": "Describing this out",
            "name_localizations": {"some_language": "Its name localization"},
            "description_localizations": {"some_other_language": "Its description localization"},
        }

        assert entity_factory_impl.serialize_application_connection_metadata_record(record) == expected_result

    @pytest.fixture
    def client_credentials_payload(self):
        return {
            "access_token": "6qrZcUqja7812RVdnEKjpzOL4CvHBFG",
            "token_type": "Bearer",
            "expires_in": 604800,
            "scope": "identify connections",
        }

    def test_deserialize_partial_token(self, entity_factory_impl, client_credentials_payload):
        partial_token = entity_factory_impl.deserialize_partial_token(client_credentials_payload)

        assert partial_token.access_token == "6qrZcUqja7812RVdnEKjpzOL4CvHBFG"
        assert partial_token.token_type is application_models.TokenType.BEARER
        assert partial_token.expires_in == datetime.timedelta(weeks=1)
        assert partial_token.scopes == [
            application_models.OAuth2Scope.IDENTIFY,
            application_models.OAuth2Scope.CONNECTIONS,
        ]
        assert isinstance(partial_token, application_models.PartialOAuth2Token)

    @pytest.fixture
    def access_token_payload(self, rest_guild_payload, incoming_webhook_payload):
        return {
            "token_type": "Bearer",
            "guild": rest_guild_payload,
            "access_token": "zMndOe7jFLXGawdlxMOdNvXjjOce5X",
            "scope": "bot webhook.incoming",
            "expires_in": 2419200,
            "refresh_token": "mgp8qnvBwJcmadwgCYKyYD5CAzGAX4",
            "webhook": incoming_webhook_payload,
        }

    def test_deserialize_authorization_token(
        self, entity_factory_impl, access_token_payload, rest_guild_payload, incoming_webhook_payload
    ):
        access_token = entity_factory_impl.deserialize_authorization_token(access_token_payload)

        assert access_token.token_type is application_models.TokenType.BEARER
        assert access_token.guild == entity_factory_impl.deserialize_rest_guild(rest_guild_payload)
        assert access_token.access_token == "zMndOe7jFLXGawdlxMOdNvXjjOce5X"
        assert access_token.scopes == [
            application_models.OAuth2Scope.BOT,
            application_models.OAuth2Scope.WEBHOOK_INCOMING,
        ]
        assert access_token.expires_in == datetime.timedelta(weeks=4)
        assert access_token.refresh_token == "mgp8qnvBwJcmadwgCYKyYD5CAzGAX4"
        assert access_token.webhook == entity_factory_impl.deserialize_incoming_webhook(incoming_webhook_payload)

    def test_deserialize_authorization_token_without_optional_fields(self, entity_factory_impl, access_token_payload):
        del access_token_payload["guild"]
        del access_token_payload["webhook"]

        access_token = entity_factory_impl.deserialize_authorization_token(access_token_payload)

        assert access_token.guild is None
        assert access_token.webhook is None

    @pytest.fixture
    def implicit_token_payload(self):
        return {
            "access_token": "RTfP0OK99U3kbRtHOoKLmJbOn45PjL",
            "token_type": "Basic",
            "expires_in": 1209600,
            "scope": "identify",
            "state": "15773059ghq9183habn",
        }

    def test_deserialize_implicit_token(self, entity_factory_impl, implicit_token_payload):
        implicit_token = entity_factory_impl.deserialize_implicit_token(implicit_token_payload)

        assert implicit_token.access_token == "RTfP0OK99U3kbRtHOoKLmJbOn45PjL"
        assert implicit_token.token_type is application_models.TokenType.BASIC
        assert implicit_token.expires_in == datetime.timedelta(weeks=2)
        assert implicit_token.scopes == [application_models.OAuth2Scope.IDENTIFY]
        assert implicit_token.state == "15773059ghq9183habn"
        assert isinstance(implicit_token, application_models.OAuth2ImplicitToken)

    def test_deserialize_implicit_token_without_state(self, entity_factory_impl, implicit_token_payload):
        del implicit_token_payload["state"]

        implicit_token = entity_factory_impl.deserialize_implicit_token(implicit_token_payload)

        assert implicit_token.state is None

    #####################
    # AUDIT LOGS MODELS #
    #####################

    def test__deserialize_audit_log_change_roles(self, entity_factory_impl):
        test_role_payloads = [{"id": "24", "name": "roleA"}]
        roles = entity_factory_impl._deserialize_audit_log_change_roles(test_role_payloads)
        assert len(roles) == 1
        role = roles[24]
        assert role.id == 24
        assert role.name == "roleA"
        assert isinstance(role, guild_models.PartialRole)

    def test__deserialize_audit_log_overwrites(self, entity_factory_impl):
        test_overwrite_payloads = [
            {"id": "24", "type": 0, "allow": "21", "deny": "0"},
            {"id": "48", "type": 1, "deny": "42", "allow": "0"},
        ]
        overwrites = entity_factory_impl._deserialize_audit_log_overwrites(test_overwrite_payloads)
        assert overwrites == {
            24: entity_factory_impl.deserialize_permission_overwrite(
                {"id": "24", "type": 0, "allow": "21", "deny": "0"}
            ),
            48: entity_factory_impl.deserialize_permission_overwrite(
                {"id": "48", "type": 1, "deny": "42", "allow": "0"}
            ),
        }

    @pytest.fixture
    def overwrite_info_payload(self):
        return {"id": "123123123", "type": 0, "role_name": "aRole"}

    def test__deserialize_channel_overwrite_entry_info(self, entity_factory_impl, overwrite_info_payload):
        overwrite_entry_info = entity_factory_impl._deserialize_channel_overwrite_entry_info(overwrite_info_payload)
        assert overwrite_entry_info.id == 123123123
        assert overwrite_entry_info.type is channel_models.PermissionOverwriteType.ROLE
        assert overwrite_entry_info.role_name == "aRole"
        assert isinstance(overwrite_entry_info, audit_log_models.ChannelOverwriteEntryInfo)

    @pytest.fixture
    def channel_position_update_info_payload(self):
        return {"count": "42"}

    def test__deserialize_channel_position_update_entry_info(
        self, entity_factory_impl, channel_position_update_info_payload
    ):
        channel_position_update_entry_info = entity_factory_impl._deserialize_channel_position_update_entry_info(
            channel_position_update_info_payload
        )
        assert channel_position_update_entry_info.count == 42
        assert isinstance(channel_position_update_entry_info, audit_log_models.ChannelPositionUpdateEntryInfo)

    @pytest.fixture
    def message_pin_info_payload(self):
        return {"channel_id": "123123123", "message_id": "69696969"}

    def test__deserialize_message_pin_entry_info(self, entity_factory_impl, message_pin_info_payload):
        message_pin_info = entity_factory_impl._deserialize_message_pin_entry_info(message_pin_info_payload)
        assert message_pin_info.channel_id == 123123123
        assert message_pin_info.message_id == 69696969
        assert isinstance(message_pin_info, audit_log_models.MessagePinEntryInfo)

    @pytest.fixture
    def member_prune_info_payload(self):
        return {"delete_member_days": "7", "members_removed": "1"}

    def test__deserialize_member_prune_entry_info(self, entity_factory_impl, member_prune_info_payload):
        member_prune_info = entity_factory_impl._deserialize_member_prune_entry_info(member_prune_info_payload)
        assert member_prune_info.delete_member_days == datetime.timedelta(days=7)
        assert member_prune_info.members_removed == 1
        assert isinstance(member_prune_info, audit_log_models.MemberPruneEntryInfo)

    @pytest.fixture
    def message_bulk_delete_info_payload(self):
        return {"count": "42"}

    def test__deserialize_message_bulk_delete_entry_info(self, entity_factory_impl, message_bulk_delete_info_payload):
        message_bulk_delete_entry_info = entity_factory_impl._deserialize_message_bulk_delete_entry_info(
            message_bulk_delete_info_payload
        )
        assert message_bulk_delete_entry_info.count == 42
        assert isinstance(message_bulk_delete_entry_info, audit_log_models.MessageBulkDeleteEntryInfo)

    @pytest.fixture
    def message_delete_info_payload(self):
        return {"count": "42", "channel_id": "4206942069"}

    def test__deserialize_message_delete_entry_info(self, entity_factory_impl, message_delete_info_payload):
        message_delete_entry_info = entity_factory_impl._deserialize_message_delete_entry_info(
            message_delete_info_payload
        )
        assert message_delete_entry_info.count == 42
        assert message_delete_entry_info.channel_id == 4206942069
        assert isinstance(message_delete_entry_info, audit_log_models.MessageDeleteEntryInfo)

    @pytest.fixture
    def member_disconnect_info_payload(self):
        return {"count": "42"}

    def test__deserialize_member_disconnect_entry_info(self, entity_factory_impl, member_disconnect_info_payload):
        member_disconnect_entry_info = entity_factory_impl._deserialize_member_disconnect_entry_info(
            member_disconnect_info_payload
        )
        assert member_disconnect_entry_info.count == 42
        assert isinstance(member_disconnect_entry_info, audit_log_models.MemberDisconnectEntryInfo)

    @pytest.fixture
    def member_move_info_payload(self):
        return {"count": "42", "channel_id": "22222222"}

    def test__deserialize_member_move_entry_info(self, entity_factory_impl, member_move_info_payload):
        member_move_entry_info = entity_factory_impl._deserialize_member_move_entry_info(member_move_info_payload)
        assert member_move_entry_info.channel_id == 22222222
        assert isinstance(member_move_entry_info, audit_log_models.MemberMoveEntryInfo)

    @pytest.fixture
    def role_position_update_info_payload(self):
        return {"count": "42"}

    def test__deserialize_role_position_update_entry_info(self, entity_factory_impl, role_position_update_info_payload):
        role_position_update_entry_info = entity_factory_impl._deserialize_role_position_update_entry_info(
            role_position_update_info_payload
        )
        assert role_position_update_entry_info.count == 42
        assert isinstance(role_position_update_entry_info, audit_log_models.RolePositionUpdateEntryInfo)

    @pytest.fixture
    def voice_channel_status_create_info_payload(self):
        return {"channel_id": "22222222", "status": "very cool status"}

    def test__deserialize_voice_channel_status_create_entry_info(
        self, entity_factory_impl, voice_channel_status_create_info_payload
    ):
        info = entity_factory_impl._deserialize_voice_channel_status_create_entry_info(
            voice_channel_status_create_info_payload
        )
        assert info.channel_id == 22222222
        assert info.status == "very cool status"
        assert isinstance(info, audit_log_models.VoiceChannelStatusCreateEntryInfo)

    @pytest.fixture
    def voice_channel_status_delete_info_payload(self):
        return {"channel_id": "22222222"}

    def test__deserialize_voice_channel_status_delete_entry_info(
        self, entity_factory_impl, voice_channel_status_delete_info_payload
    ):
        info = entity_factory_impl._deserialize_voice_channel_status_delete_entry_info(
            voice_channel_status_delete_info_payload
        )
        assert info.channel_id == 22222222
        assert isinstance(info, audit_log_models.VoiceChannelStatusDeleteEntryInfo)

    @pytest.fixture
    def audit_log_entry_payload(self):
        return {
            "action_type": 14,
            "changes": [
                {
                    "key": "$add",
                    "new_value": [{"id": "568651298858074123", "name": "Casual"}],
                    "old_value": [{"id": "123123123312312", "name": "aRole"}],
                }
            ],
            "id": "694026906592477214",
            "options": {"id": "115590097100865541", "type": 1},
            "target_id": "115590097100865541",
            "user_id": "560984860634644482",
            "reason": "An artificial insanity.",
        }

    @pytest.fixture
    def partial_integration_payload(self):
        return {"id": "4949494949", "name": "Blah blah", "type": "twitch", "account": {"id": "543453", "name": "Blam"}}

    def test_deserialize_audit_log_entry(
        self,
        entity_factory_impl,
        auto_mod_rule_payload,
        audit_log_entry_payload,
        application_webhook_payload,
        incoming_webhook_payload,
        follower_webhook_payload,
        partial_integration_payload,
        mock_app,
    ):
        entry = entity_factory_impl.deserialize_audit_log_entry(
            audit_log_entry_payload, guild_id=snowflakes.Snowflake(123321)
        )

        assert entry.app is mock_app
        assert entry.id == 694026906592477214
        assert entry.target_id == 115590097100865541
        assert entry.user_id == 560984860634644482
        assert entry.action_type == audit_log_models.AuditLogEventType.CHANNEL_OVERWRITE_UPDATE
        assert entry.options.id == 115590097100865541
        assert entry.options.type == channel_models.PermissionOverwriteType.MEMBER
        assert entry.options.role_name is None
        assert entry.guild_id == 123321
        assert entry.reason == "An artificial insanity."

        assert len(entry.changes) == 1
        change = entry.changes[0]
        assert change.key == audit_log_models.AuditLogChangeKey.ADD_ROLE_TO_MEMBER

        assert len(change.new_value) == 1
        role = change.new_value[568651298858074123]
        role.app is mock_app
        role.id == 568651298858074123
        role.name == "Casual"

        assert len(change.old_value) == 1
        role = change.old_value[123123123312312]
        role.app is mock_app
        role.id == 123123123312312
        role.name == "aRole"

    def test_deserialize_audit_log_entry_when_guild_id_in_payload(
        self, entity_factory_impl, audit_log_entry_payload, mock_app
    ):
        audit_log_entry_payload["guild_id"] = 431123123

        entry = entity_factory_impl.deserialize_audit_log_entry(audit_log_entry_payload)

        assert entry.guild_id == 431123123

    def test_deserialize_audit_log_entry_with_unset_or_unknown_fields(
        self, entity_factory_impl, audit_log_entry_payload
    ):
        # Unset fields
        audit_log_entry_payload["changes"] = None
        audit_log_entry_payload["target_id"] = None
        audit_log_entry_payload["user_id"] = None
        audit_log_entry_payload["options"] = None
        audit_log_entry_payload["action_type"] = 69
        del audit_log_entry_payload["reason"]

        entry = entity_factory_impl.deserialize_audit_log_entry(
            audit_log_entry_payload, guild_id=snowflakes.Snowflake(1234321)
        )

        assert entry.changes == []
        assert entry.target_id is None
        assert entry.user_id is None
        assert entry.action_type == 69
        assert entry.options is None
        assert entry.reason is None

    def test_deserialize_audit_log_entry_with_unhandled_change_key(self, entity_factory_impl, audit_log_entry_payload):
        # Unset fields
        audit_log_entry_payload["changes"][0]["key"] = "name"

        entry = entity_factory_impl.deserialize_audit_log_entry(
            audit_log_entry_payload, guild_id=snowflakes.Snowflake(4123123)
        )

        assert len(entry.changes) == 1
        change = entry.changes[0]
        assert change.key == audit_log_models.AuditLogChangeKey.NAME
        assert change.new_value == [{"id": "568651298858074123", "name": "Casual"}]
        assert change.old_value == [{"id": "123123123312312", "name": "aRole"}]

    def test_deserialize_audit_log_entry_with_change_key_unknown(self, entity_factory_impl, audit_log_entry_payload):
        # Unset fields
        audit_log_entry_payload["changes"][0]["key"] = "unknown"

        with mock.patch.object(entity_factory, "_LOGGER") as logger:
            entry = entity_factory_impl.deserialize_audit_log_entry(
                audit_log_entry_payload, guild_id=snowflakes.Snowflake(123312)
            )

        logger.debug.assert_called_once_with("Unknown audit log change key found %r", "unknown")
        assert len(entry.changes) == 1
        change = entry.changes[0]
        assert change.key == "unknown"
        assert change.new_value == [{"id": "568651298858074123", "name": "Casual"}]
        assert change.old_value == [{"id": "123123123312312", "name": "aRole"}]

    def test_deserialize_audit_log_entry_for_unknown_action_type(self, entity_factory_impl, audit_log_entry_payload):
        # Unset fields
        audit_log_entry_payload["action_type"] = 1000
        audit_log_entry_payload["options"] = {"field1": "value1", "field2": 96}

        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_audit_log_entry(
                audit_log_entry_payload, guild_id=snowflakes.Snowflake(341123)
            )

    @pytest.fixture
    def audit_log_payload(
        self,
        audit_log_entry_payload,
        auto_mod_rule_payload,
        user_payload,
        incoming_webhook_payload,
        application_webhook_payload,
        follower_webhook_payload,
        partial_integration_payload,
        guild_public_thread_payload,
        guild_private_thread_payload,
        guild_news_thread_payload,
    ):
        return {
            "audit_log_entries": [audit_log_entry_payload],
            "auto_moderation_rules": [auto_mod_rule_payload],
            "integrations": [partial_integration_payload],
            "threads": [guild_public_thread_payload, guild_private_thread_payload, guild_news_thread_payload],
            "users": [user_payload],
            "webhooks": [incoming_webhook_payload, application_webhook_payload, follower_webhook_payload],
        }

    def test_deserialize_audit_log(
        self,
        entity_factory_impl,
        mock_app,
        audit_log_payload,
        audit_log_entry_payload,
        auto_mod_rule_payload,
        user_payload,
        incoming_webhook_payload,
        application_webhook_payload,
        follower_webhook_payload,
        partial_integration_payload,
        guild_public_thread_payload,
        guild_private_thread_payload,
        guild_news_thread_payload,
    ):
        audit_log = entity_factory_impl.deserialize_audit_log(audit_log_payload, guild_id=snowflakes.Snowflake(123321))

        assert audit_log.auto_mod_rules == {
            94594949494: entity_factory_impl.deserialize_auto_mod_rule(auto_mod_rule_payload)
        }

        assert audit_log.entries == {
            694026906592477214: entity_factory_impl.deserialize_audit_log_entry(
                audit_log_entry_payload, guild_id=snowflakes.Snowflake(123321)
            )
        }

        assert audit_log.integrations == {
            4949494949: entity_factory_impl.deserialize_partial_integration(partial_integration_payload)
        }
        assert audit_log.threads == {
            947643783913308301: entity_factory_impl.deserialize_guild_public_thread(guild_public_thread_payload),
            947690637610844210: entity_factory_impl.deserialize_guild_private_thread(guild_private_thread_payload),
            946900871160164393: entity_factory_impl.deserialize_guild_news_thread(guild_news_thread_payload),
        }
        assert audit_log.users == {115590097100865541: entity_factory_impl.deserialize_user(user_payload)}
        assert audit_log.webhooks == {
            223704706495545344: entity_factory_impl.deserialize_incoming_webhook(incoming_webhook_payload),
            658822586720976555: entity_factory_impl.deserialize_application_webhook(application_webhook_payload),
            752831914402115456: entity_factory_impl.deserialize_channel_follower_webhook(follower_webhook_payload),
        }

    def test_deserialize_audit_log_with_action_type_unknown_gets_ignored(self, entity_factory_impl, audit_log_payload):
        # Unset fields
        audit_log_payload["audit_log_entries"][0]["action_type"] = 1000
        audit_log_payload["audit_log_entries"][0]["options"] = {"field1": "value1", "field2": 96}

        audit_log = entity_factory_impl.deserialize_audit_log(audit_log_payload, guild_id=snowflakes.Snowflake(341123))

        assert len(audit_log.entries) == 0

    def test_deserialize_audit_log_skips_unknown_webhook_type(
        self, entity_factory_impl, incoming_webhook_payload, application_webhook_payload
    ):
        audit_log = entity_factory_impl.deserialize_audit_log(
            {
                "auto_moderation_rules": [],
                "webhooks": [incoming_webhook_payload, {"type": -99999}, application_webhook_payload],
                "threads": [],
                "users": [],
                "audit_log_entries": [],
                "integrations": [],
            },
            guild_id=snowflakes.Snowflake(53123123),
        )

        assert audit_log.webhooks == {
            223704706495545344: entity_factory_impl.deserialize_incoming_webhook(incoming_webhook_payload),
            658822586720976555: entity_factory_impl.deserialize_application_webhook(application_webhook_payload),
        }

    def test_deserialize_audit_log_skips_unknown_thread_type(
        self, entity_factory_impl, guild_public_thread_payload, guild_private_thread_payload
    ):
        audit_log = entity_factory_impl.deserialize_audit_log(
            {
                "auto_moderation_rules": [],
                "webhooks": {},
                "threads": [guild_public_thread_payload, {"type": -99998}, guild_private_thread_payload],
                "users": [],
                "audit_log_entries": [],
                "integrations": [],
            },
            guild_id=snowflakes.Snowflake(5412123),
        )

        assert audit_log.threads == {
            947643783913308301: entity_factory_impl.deserialize_guild_public_thread(guild_public_thread_payload),
            947690637610844210: entity_factory_impl.deserialize_guild_private_thread(guild_private_thread_payload),
        }

    def test_deserialize_audit_log_skips_unknown_auto_mod_rule_type(self, entity_factory_impl, auto_mod_rule_payload):
        audit_log = entity_factory_impl.deserialize_audit_log(
            {
                "auto_moderation_rules": [{"id": "4949", "trigger_type": -6959595}, auto_mod_rule_payload],
                "webhooks": [],
                "users": [],
                "audit_log_entries": [],
                "integrations": [],
                "threads": [],
            },
            guild_id=snowflakes.Snowflake(123321),
        )

        assert audit_log.auto_mod_rules == {
            94594949494: entity_factory_impl.deserialize_auto_mod_rule(auto_mod_rule_payload)
        }

    ##################
    # CHANNEL MODELS #
    ##################

    def test_deserialize_channel_follow(self, entity_factory_impl, mock_app):
        follow = entity_factory_impl.deserialize_channel_follow({"channel_id": "41231", "webhook_id": "939393"})
        assert follow.app is mock_app
        assert follow.channel_id == 41231
        assert follow.webhook_id == 939393

    @pytest.mark.parametrize("type", [0, 1])
    def test_deserialize_permission_overwrite(self, entity_factory_impl, type):
        permission_overwrite_payload = {
            "id": "4242",
            "type": type,
            "allow": 65,
            "deny": 49152,
            "allow_new": "65",
            "deny_new": "49152",
        }
        overwrite = entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        assert overwrite.type == channel_models.PermissionOverwriteType(type)
        assert overwrite.allow == permission_models.Permissions(65)
        assert overwrite.deny == permission_models.Permissions(49152)
        assert isinstance(overwrite, channel_models.PermissionOverwrite)

    @pytest.mark.parametrize(
        "type", [channel_models.PermissionOverwriteType.MEMBER, channel_models.PermissionOverwriteType.ROLE]
    )
    def test_serialize_permission_overwrite(self, entity_factory_impl, type):
        overwrite = channel_models.PermissionOverwrite(id=123123, type=type, allow=42, deny=62)
        payload = entity_factory_impl.serialize_permission_overwrite(overwrite)
        assert payload == {"id": "123123", "type": int(type), "allow": "42", "deny": "62"}

    @pytest.fixture
    def partial_channel_payload(self):
        return {"id": "561884984214814750", "name": "general", "type": 0}

    def test_deserialize_partial_channel(self, entity_factory_impl, mock_app, partial_channel_payload):
        partial_channel = entity_factory_impl.deserialize_partial_channel(partial_channel_payload)
        assert partial_channel.app is mock_app
        assert partial_channel.id == 561884984214814750
        assert partial_channel.name == "general"
        assert partial_channel.type == channel_models.ChannelType.GUILD_TEXT
        assert isinstance(partial_channel, channel_models.PartialChannel)

    def test_deserialize_partial_channel_with_unset_fields(self, entity_factory_impl):
        assert entity_factory_impl.deserialize_partial_channel({"id": "22", "type": 0}).name is None

    @pytest.fixture
    def dm_channel_payload(self, user_payload):
        return {"id": "123", "last_message_id": "456", "type": 1, "recipients": [user_payload]}

    def test_deserialize_dm_channel(self, entity_factory_impl, mock_app, dm_channel_payload, user_payload):
        dm_channel = entity_factory_impl.deserialize_dm(dm_channel_payload)
        assert dm_channel.app is mock_app
        assert dm_channel.id == 123
        assert dm_channel.name is None
        assert dm_channel.last_message_id == 456
        assert dm_channel.type is channel_models.ChannelType.DM
        assert dm_channel.recipient == entity_factory_impl.deserialize_user(user_payload)
        assert isinstance(dm_channel, channel_models.DMChannel)

    def test_deserialize_dm_channel_with_null_fields(self, entity_factory_impl, user_payload):
        dm_channel = entity_factory_impl.deserialize_dm(
            {"id": "123", "last_message_id": None, "type": 1, "recipients": [user_payload]}
        )
        assert dm_channel.last_message_id is None

    def test_deserialize_dm_channel_with_unsetfields(self, entity_factory_impl, user_payload):
        dm_channel = entity_factory_impl.deserialize_dm({"id": "123", "type": 1, "recipients": [user_payload]})
        assert dm_channel.last_message_id is None

    @pytest.fixture
    def group_dm_channel_payload(self, user_payload):
        return {
            "id": "123",
            "name": "Secret Developer Group",
            "icon": "123asdf123adsf",
            "owner_id": "456",
            "application_id": "123789",
            "managed": True,
            "last_message_id": "456",
            "nicks": [{"id": "115590097100865541", "nick": "nyaa"}],
            "type": 3,
            "recipients": [user_payload],
        }

    def test_deserialize_group_dm_channel(self, entity_factory_impl, mock_app, group_dm_channel_payload, user_payload):
        group_dm = entity_factory_impl.deserialize_group_dm(group_dm_channel_payload)
        assert group_dm.app is mock_app
        assert group_dm.id == 123
        assert group_dm.name == "Secret Developer Group"
        assert group_dm.icon_hash == "123asdf123adsf"
        assert group_dm.application_id == 123789
        assert group_dm.is_managed is True
        assert group_dm.nicknames == {115590097100865541: "nyaa"}
        assert group_dm.last_message_id == 456
        assert group_dm.type == channel_models.ChannelType.GROUP_DM
        assert group_dm.recipients == {115590097100865541: entity_factory_impl.deserialize_user(user_payload)}
        assert isinstance(group_dm, channel_models.GroupDMChannel)

    def test_test_deserialize_group_dm_channel_with_unset_fields(self, entity_factory_impl, user_payload):
        group_dm = entity_factory_impl.deserialize_group_dm(
            {
                "id": "123",
                "name": "Secret Developer Group",
                "icon": "123asdf123adsf",
                "owner_id": "456",
                "type": 3,
                "recipients": [user_payload],
            }
        )
        assert group_dm.nicknames == {}
        assert group_dm.application_id is None
        assert group_dm.is_managed is False
        assert group_dm.last_message_id is None

    def test_deserialize_group_dm_channel_with_null_application_id(self, entity_factory_impl, group_dm_channel_payload):
        group_dm_channel_payload["application_id"] = None

        group_dm = entity_factory_impl.deserialize_group_dm(group_dm_channel_payload)

        assert group_dm.application_id is None

    @pytest.fixture
    def guild_category_payload(self, permission_overwrite_payload):
        return {
            "id": "123",
            "permission_overwrites": [permission_overwrite_payload],
            "name": "Test",
            "parent_id": "664565",
            "nsfw": True,
            "position": 3,
            "guild_id": "9876",
            "type": 4,
            "flags": 131072,
        }

    def test_deserialize_guild_category(
        self, entity_factory_impl, mock_app, guild_category_payload, permission_overwrite_payload
    ):
        guild_category = entity_factory_impl.deserialize_guild_category(guild_category_payload)
        assert guild_category.app is mock_app
        assert guild_category.id == 123
        assert guild_category.name == "Test"
        assert guild_category.type == channel_models.ChannelType.GUILD_CATEGORY
        assert guild_category.guild_id == 9876
        assert guild_category.position == 3
        assert guild_category.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert guild_category.is_nsfw is True
        # Categories cannot have parents, this field should be ignored as it is erroneous if included here.
        assert guild_category.parent_id is None
        assert guild_category.flags == channel_models.ChannelFlag.CHANNEL_OBFUSCATED
        assert isinstance(guild_category, channel_models.GuildCategory)

    def test_deserialize_guild_category_with_unset_fields(self, entity_factory_impl, permission_overwrite_payload):
        guild_category = entity_factory_impl.deserialize_guild_category(
            {
                "id": "123",
                "permission_overwrites": [permission_overwrite_payload],
                "name": "Test",
                "position": 3,
                "type": 4,
                "guild_id": "123123",
            }
        )
        assert guild_category.parent_id is None
        assert guild_category.is_nsfw is False
        assert guild_category.flags == channel_models.ChannelFlag.NONE

    def test_deserialize_guild_category_with_null_fields(self, entity_factory_impl, permission_overwrite_payload):
        guild_category = entity_factory_impl.deserialize_guild_category(
            {
                "id": "123",
                "permission_overwrites": [permission_overwrite_payload],
                "name": "Test",
                "parent_id": None,
                "nsfw": True,
                "position": 3,
                "guild_id": "9876",
                "type": 4,
            }
        )
        assert guild_category.parent_id is None

    def test_deserialize_guild_text_channel(
        self, entity_factory_impl, mock_app, guild_text_channel_payload, permission_overwrite_payload
    ):
        guild_text_channel = entity_factory_impl.deserialize_guild_text_channel(guild_text_channel_payload)
        assert guild_text_channel.app is mock_app
        assert guild_text_channel.id == 123
        assert guild_text_channel.name == "general"
        assert guild_text_channel.type == channel_models.ChannelType.GUILD_TEXT
        assert guild_text_channel.guild_id == 567
        assert guild_text_channel.application_id == 323123123
        assert guild_text_channel.position == 6
        assert guild_text_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert guild_text_channel.is_nsfw is True
        assert guild_text_channel.parent_id == 987
        assert guild_text_channel.topic == "¯\\_(ツ)_/¯"
        assert guild_text_channel.last_message_id == 123456
        assert guild_text_channel.rate_limit_per_user == datetime.timedelta(seconds=2)
        assert guild_text_channel.last_pin_timestamp == datetime.datetime(
            2020, 5, 27, 15, 58, 51, 545252, tzinfo=datetime.UTC
        )
        assert guild_text_channel.default_auto_archive_duration == datetime.timedelta(minutes=10080)
        assert guild_text_channel.flags == channel_models.ChannelFlag.CHANNEL_OBFUSCATED
        assert isinstance(guild_text_channel, channel_models.GuildTextChannel)

    def test_deserialize_guild_text_channel_with_unset_fields(self, entity_factory_impl):
        guild_text_channel = entity_factory_impl.deserialize_guild_text_channel(
            {
                "id": "123",
                "name": "general",
                "type": 0,
                "position": 6,
                "permission_overwrites": [],
                "topic": "¯\\_(ツ)_/¯",
                "guild_id": "123123123",
            }
        )
        assert guild_text_channel.is_nsfw is False
        assert guild_text_channel.rate_limit_per_user.total_seconds() == 0
        assert guild_text_channel.last_pin_timestamp is None
        assert guild_text_channel.parent_id is None
        assert guild_text_channel.application_id is None
        assert guild_text_channel.last_message_id is None
        assert guild_text_channel.default_auto_archive_duration == datetime.timedelta(minutes=1440)
        assert guild_text_channel.flags == channel_models.ChannelFlag.NONE

    def test_deserialize_guild_text_channel_with_null_fields(self, entity_factory_impl):
        guild_text_channel = entity_factory_impl.deserialize_guild_text_channel(
            {
                "id": "123",
                "guild_id": "567",
                "name": "general",
                "type": 0,
                "position": 6,
                "permission_overwrites": [],
                "rate_limit_per_user": 2,
                "nsfw": True,
                "topic": None,
                "last_message_id": None,
                "last_pin_timestamp": None,
                "parent_id": None,
                "application_id": None,
            }
        )
        assert guild_text_channel.topic is None
        assert guild_text_channel.last_message_id is None
        assert guild_text_channel.last_pin_timestamp is None
        assert guild_text_channel.parent_id is None
        assert guild_text_channel.application_id is None

    def test_deserialize_guild_news_channel(
        self, entity_factory_impl, mock_app, guild_news_channel_payload, permission_overwrite_payload
    ):
        news_channel = entity_factory_impl.deserialize_guild_news_channel(guild_news_channel_payload)
        assert news_channel.app is mock_app
        assert news_channel.id == 7777
        assert news_channel.name == "Important Announcements"
        assert news_channel.type == channel_models.ChannelType.GUILD_NEWS
        assert news_channel.guild_id == 123
        assert news_channel.position == 0
        assert news_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert news_channel.is_nsfw is True
        assert news_channel.parent_id == 654
        assert news_channel.topic == "Super Important Announcements"
        assert news_channel.last_message_id == 456
        assert news_channel.last_pin_timestamp == datetime.datetime(
            2020, 5, 27, 15, 58, 51, 545252, tzinfo=datetime.UTC
        )
        assert news_channel.default_auto_archive_duration == datetime.timedelta(minutes=4320)
        assert news_channel.flags == channel_models.ChannelFlag.CHANNEL_OBFUSCATED
        assert isinstance(news_channel, channel_models.GuildNewsChannel)

    def test_deserialize_guild_news_channel_with_unset_fields(self, entity_factory_impl):
        news_channel = entity_factory_impl.deserialize_guild_news_channel(
            {
                "id": "567",
                "name": "Important Announcements",
                "type": 5,
                "position": 0,
                "permission_overwrites": [],
                "topic": "Super Important Announcements",
                "guild_id": "4123",
            }
        )
        assert news_channel.is_nsfw is False
        assert news_channel.parent_id is None
        assert news_channel.last_pin_timestamp is None
        assert news_channel.last_message_id is None
        assert news_channel.default_auto_archive_duration == datetime.timedelta(minutes=1440)
        assert news_channel.flags == channel_models.ChannelFlag.NONE

    def test_deserialize_guild_news_channel_with_null_fields(self, entity_factory_impl):
        news_channel = entity_factory_impl.deserialize_guild_news_channel(
            {
                "id": "567",
                "guild_id": "123",
                "name": "Important Announcements",
                "type": 5,
                "position": 0,
                "permission_overwrites": [],
                "nsfw": True,
                "topic": None,
                "last_message_id": None,
                "parent_id": None,
                "last_pin_timestamp": None,
            }
        )
        assert news_channel.topic is None
        assert news_channel.last_message_id is None
        assert news_channel.parent_id is None
        assert news_channel.last_pin_timestamp is None

    def test_deserialize_guild_voice_channel(
        self, entity_factory_impl, mock_app, guild_voice_channel_payload, permission_overwrite_payload
    ):
        voice_channel = entity_factory_impl.deserialize_guild_voice_channel(guild_voice_channel_payload)
        assert voice_channel.id == 555
        assert voice_channel.name == "Secret Developer Discussions"
        assert voice_channel.type == channel_models.ChannelType.GUILD_VOICE
        assert voice_channel.guild_id == 789
        assert voice_channel.position == 4
        assert voice_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert voice_channel.is_nsfw is True
        assert voice_channel.parent_id == 456
        assert voice_channel.region == "europe"
        assert voice_channel.bitrate == 64000
        assert voice_channel.video_quality_mode is channel_models.VideoQualityMode.AUTO
        assert voice_channel.user_limit == 3
        assert voice_channel.flags == channel_models.ChannelFlag.CHANNEL_OBFUSCATED
        assert isinstance(voice_channel, channel_models.GuildVoiceChannel)

    def test_deserialize_guild_voice_channel_with_null_fields(self, entity_factory_impl):
        voice_channel = entity_factory_impl.deserialize_guild_voice_channel(
            {
                "id": "123",
                "permission_overwrites": [],
                "name": "Half Life 3",
                "parent_id": None,
                "nsfw": True,
                "position": 2,
                "guild_id": "1234",
                "bitrate": 64000,
                "user_limit": 3,
                "rtc_region": None,
                "type": 2,
                "video_quality_mode": 1,
            }
        )
        assert voice_channel.parent_id is None
        assert voice_channel.region is None

    def test_deserialize_guild_voice_channel_with_unset_fields(self, entity_factory_impl):
        voice_channel = entity_factory_impl.deserialize_guild_voice_channel(
            {
                "id": "123",
                "permission_overwrites": [],
                "name": "Half Life 3",
                "position": 2,
                "bitrate": 64000,
                "user_limit": 3,
                "type": 2,
                "guild_id": "123123",
            }
        )
        assert voice_channel.video_quality_mode is channel_models.VideoQualityMode.AUTO
        assert voice_channel.flags == channel_models.ChannelFlag.NONE
        assert voice_channel.parent_id is None
        assert voice_channel.is_nsfw is False
        assert voice_channel.region is None

    @pytest.fixture
    def guild_stage_channel_payload(self, permission_overwrite_payload):
        return {
            "id": "555",
            "guild_id": "666",
            "name": "Secret Developer Discussions",
            "type": 13,
            "nsfw": False,
            "position": 6,
            "permission_overwrites": [permission_overwrite_payload],
            "bitrate": 64000,
            "user_limit": 3,
            "rtc_region": "euoo",
            "parent_id": "543",
            "last_message_id": "1000101",
            "flags": 131072,
        }

    def test_deserialize_guild_stage_channel(
        self, entity_factory_impl, mock_app, guild_stage_channel_payload, permission_overwrite_payload
    ):
        voice_channel = entity_factory_impl.deserialize_guild_stage_channel(guild_stage_channel_payload)
        assert voice_channel.id == 555
        assert voice_channel.name == "Secret Developer Discussions"
        assert voice_channel.type == channel_models.ChannelType.GUILD_STAGE
        assert voice_channel.guild_id == 666
        assert voice_channel.position == 6
        assert voice_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert voice_channel.is_nsfw is False
        assert voice_channel.parent_id == 543
        assert voice_channel.region == "euoo"
        assert voice_channel.bitrate == 64000
        assert voice_channel.user_limit == 3
        assert voice_channel.last_message_id == 1000101
        assert voice_channel.flags == channel_models.ChannelFlag.CHANNEL_OBFUSCATED
        assert isinstance(voice_channel, channel_models.GuildStageChannel)

    def test_deserialize_guild_stage_channel_with_null_fields(self, entity_factory_impl):
        voice_channel = entity_factory_impl.deserialize_guild_stage_channel(
            {
                "id": "123",
                "permission_overwrites": [],
                "name": "Half Life 3",
                "parent_id": None,
                "nsfw": True,
                "position": 2,
                "guild_id": "1234",
                "bitrate": 64000,
                "user_limit": 3,
                "rtc_region": None,
                "type": 13,
                "last_message_id": None,
            }
        )
        assert voice_channel.parent_id is None
        assert voice_channel.region is None
        assert voice_channel.last_message_id is None

    def test_deserialize_guild_stage_channel_with_unset_fields(self, entity_factory_impl):
        voice_channel = entity_factory_impl.deserialize_guild_stage_channel(
            {
                "id": "123",
                "permission_overwrites": [],
                "name": "Half Life 3",
                "position": 2,
                "bitrate": 64000,
                "user_limit": 3,
                "rtc_region": "europe",
                "type": 13,
                "guild_id": "123123",
            }
        )
        assert voice_channel.parent_id is None
        assert voice_channel.is_nsfw is False
        assert voice_channel.last_message_id is None
        assert voice_channel.flags == channel_models.ChannelFlag.NONE

    @pytest.fixture
    def guild_forum_channel_payload(self, permission_overwrite_payload):
        return {
            "id": "961367432532987974",
            "type": 15,
            "guild_id": "777192995619340299",
            "topic": "A fun place to discuss fun stuff!",
            "rate_limit_per_user": 100,
            "position": 2,
            "permission_overwrites": [permission_overwrite_payload],
            "parent_id": "1234567890",
            "nsfw": True,
            "name": "testing_forum_channel",
            "last_message_id": "1057301863181058088",
            "flags": 16,
            "default_auto_archive_duration": 101,
            "default_thread_rate_limit_per_user": 1400,
            "default_sort_order": 1,
            "default_forum_layout": 1,
            "default_reaction_emoji": {"emoji_id": "654395854798716938", "emoji_name": "some_emoji_name"},
            "available_tags": [
                {
                    "id": "924798733516800000",
                    "name": "First!",
                    "moderated": True,
                    "emoji_id": "51685451281621",
                    "emoji_name": None,
                },
                {"id": "970821992448000000", "name": "Big!", "moderated": False, "emoji_id": None, "emoji_name": "B"},
            ],
        }

    def test_deserialize_guild_forum_channel(
        self, entity_factory_impl, mock_app, guild_forum_channel_payload, permission_overwrite_payload
    ):
        forum_channel = entity_factory_impl.deserialize_guild_forum_channel(guild_forum_channel_payload)
        assert forum_channel.app is mock_app
        assert forum_channel.id == 961367432532987974
        assert forum_channel.name == "testing_forum_channel"
        assert forum_channel.topic == "A fun place to discuss fun stuff!"
        assert forum_channel.type == channel_models.ChannelType.GUILD_FORUM
        assert forum_channel.flags == channel_models.ChannelFlag.REQUIRE_TAG
        assert forum_channel.guild_id == 777192995619340299
        assert forum_channel.position == 2
        assert forum_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert forum_channel.is_nsfw is True
        assert forum_channel.parent_id == 1234567890
        assert forum_channel.last_thread_id == 1057301863181058088
        assert forum_channel.default_sort_order == channel_models.ForumSortOrderType.CREATION_DATE
        assert forum_channel.default_layout == channel_models.ForumLayoutType.LIST_VIEW
        assert forum_channel.rate_limit_per_user.total_seconds() == 100
        assert forum_channel.default_auto_archive_duration.total_seconds() == 6060
        assert forum_channel.default_thread_rate_limit_per_user.total_seconds() == 1400
        assert forum_channel.default_reaction_emoji_id == 654395854798716938
        assert forum_channel.default_reaction_emoji_name == "some_emoji_name"
        assert len(forum_channel.available_tags) == 2
        tag1 = forum_channel.available_tags[0]
        assert tag1.id == 924798733516800000
        assert tag1.name == "First!"
        assert tag1.moderated is True
        assert tag1.emoji_id == 51685451281621
        assert tag1.unicode_emoji is None
        assert isinstance(tag1, channel_models.ForumTag)
        tag2 = forum_channel.available_tags[1]
        assert tag2.id == 970821992448000000
        assert tag2.name == "Big!"
        assert tag2.moderated is False
        assert tag2.emoji_id is None
        assert tag2.unicode_emoji == "B"
        assert isinstance(tag2, channel_models.ForumTag)
        assert isinstance(forum_channel, channel_models.GuildForumChannel)

    def test_deserialize_guild_forum_channel_with_null_fields(self, entity_factory_impl, guild_forum_channel_payload):
        guild_forum_channel_payload["topic"] = None
        guild_forum_channel_payload["parent_id"] = None
        guild_forum_channel_payload["last_message_id"] = None
        guild_forum_channel_payload["default_sort_order"] = None
        guild_forum_channel_payload["default_reaction_emoji"]["emoji_id"] = None
        guild_forum_channel_payload["default_reaction_emoji"]["emoji_name"] = None

        forum_channel = entity_factory_impl.deserialize_guild_forum_channel(guild_forum_channel_payload)

        assert forum_channel.parent_id is None
        assert forum_channel.topic is None
        assert forum_channel.last_thread_id is None
        assert forum_channel.default_sort_order == channel_models.ForumSortOrderType.LATEST_ACTIVITY
        assert forum_channel.default_reaction_emoji_id is None
        assert forum_channel.default_reaction_emoji_name is None

    def test_deserialize_guild_forum_channel_with_unset_fields(self, entity_factory_impl, guild_forum_channel_payload):
        del guild_forum_channel_payload["available_tags"]
        del guild_forum_channel_payload["default_reaction_emoji"]
        del guild_forum_channel_payload["nsfw"]
        del guild_forum_channel_payload["last_message_id"]
        del guild_forum_channel_payload["default_auto_archive_duration"]
        del guild_forum_channel_payload["default_thread_rate_limit_per_user"]
        del guild_forum_channel_payload["rate_limit_per_user"]
        del guild_forum_channel_payload["default_sort_order"]
        del guild_forum_channel_payload["default_forum_layout"]

        forum_channel = entity_factory_impl.deserialize_guild_forum_channel(guild_forum_channel_payload)

        assert forum_channel.available_tags == []
        assert forum_channel.is_nsfw is False
        assert forum_channel.last_thread_id is None
        assert forum_channel.default_reaction_emoji_id is None
        assert forum_channel.default_reaction_emoji_name is None
        assert forum_channel.default_auto_archive_duration == datetime.timedelta(minutes=1440)
        assert forum_channel.default_thread_rate_limit_per_user == datetime.timedelta(minutes=0)
        assert forum_channel.rate_limit_per_user == datetime.timedelta(minutes=0)
        assert forum_channel.default_sort_order == channel_models.ForumSortOrderType.LATEST_ACTIVITY
        assert forum_channel.default_layout == channel_models.ForumLayoutType.NOT_SET

    def test_deserialize_guild_media_channel(
        self, entity_factory_impl, mock_app, guild_forum_channel_payload, permission_overwrite_payload
    ):
        guild_forum_channel_payload["type"] = 16

        media_channel = entity_factory_impl.deserialize_guild_media_channel(guild_forum_channel_payload)
        assert media_channel.app is mock_app
        assert media_channel.id == 961367432532987974
        assert media_channel.name == "testing_forum_channel"
        assert media_channel.topic == "A fun place to discuss fun stuff!"
        assert media_channel.type == channel_models.ChannelType.GUILD_MEDIA
        assert media_channel.flags == channel_models.ChannelFlag.REQUIRE_TAG
        assert media_channel.guild_id == 777192995619340299
        assert media_channel.position == 2
        assert media_channel.permission_overwrites == {
            4242: entity_factory_impl.deserialize_permission_overwrite(permission_overwrite_payload)
        }
        assert media_channel.is_nsfw is True
        assert media_channel.parent_id == 1234567890
        assert media_channel.last_thread_id == 1057301863181058088
        assert media_channel.default_sort_order == channel_models.ForumSortOrderType.CREATION_DATE
        assert media_channel.default_layout == channel_models.ForumLayoutType.LIST_VIEW
        assert media_channel.rate_limit_per_user.total_seconds() == 100
        assert media_channel.default_auto_archive_duration.total_seconds() == 6060
        assert media_channel.default_thread_rate_limit_per_user.total_seconds() == 1400
        assert media_channel.default_reaction_emoji_id == 654395854798716938
        assert media_channel.default_reaction_emoji_name == "some_emoji_name"
        assert len(media_channel.available_tags) == 2
        tag1 = media_channel.available_tags[0]
        assert tag1.id == 924798733516800000
        assert tag1.name == "First!"
        assert tag1.moderated is True
        assert tag1.emoji_id == 51685451281621
        assert tag1.unicode_emoji is None
        assert isinstance(tag1, channel_models.ForumTag)
        tag2 = media_channel.available_tags[1]
        assert tag2.id == 970821992448000000
        assert tag2.name == "Big!"
        assert tag2.moderated is False
        assert tag2.emoji_id is None
        assert tag2.unicode_emoji == "B"
        assert isinstance(tag2, channel_models.ForumTag)
        assert isinstance(media_channel, channel_models.GuildMediaChannel)

    def test_deserialize_guild_media_channel_with_null_fields(self, entity_factory_impl, guild_forum_channel_payload):
        guild_forum_channel_payload["type"] = 16

        guild_forum_channel_payload["topic"] = None
        guild_forum_channel_payload["parent_id"] = None
        guild_forum_channel_payload["last_message_id"] = None
        guild_forum_channel_payload["default_sort_order"] = None
        guild_forum_channel_payload["default_reaction_emoji"]["emoji_id"] = None
        guild_forum_channel_payload["default_reaction_emoji"]["emoji_name"] = None

        media_channel = entity_factory_impl.deserialize_guild_media_channel(guild_forum_channel_payload)

        assert media_channel.parent_id is None
        assert media_channel.topic is None
        assert media_channel.last_thread_id is None
        assert media_channel.default_sort_order == channel_models.ForumSortOrderType.LATEST_ACTIVITY
        assert media_channel.default_reaction_emoji_id is None
        assert media_channel.default_reaction_emoji_name is None

    def test_deserialize_guild_media_channel_with_unset_fields(self, entity_factory_impl, guild_forum_channel_payload):
        guild_forum_channel_payload["type"] = 16

        del guild_forum_channel_payload["available_tags"]
        del guild_forum_channel_payload["default_reaction_emoji"]
        del guild_forum_channel_payload["nsfw"]
        del guild_forum_channel_payload["last_message_id"]
        del guild_forum_channel_payload["default_auto_archive_duration"]
        del guild_forum_channel_payload["default_thread_rate_limit_per_user"]
        del guild_forum_channel_payload["rate_limit_per_user"]
        del guild_forum_channel_payload["default_sort_order"]
        del guild_forum_channel_payload["default_forum_layout"]

        media_channel = entity_factory_impl.deserialize_guild_media_channel(guild_forum_channel_payload)

        assert media_channel.available_tags == []
        assert media_channel.is_nsfw is False
        assert media_channel.last_thread_id is None
        assert media_channel.default_reaction_emoji_id is None
        assert media_channel.default_reaction_emoji_name is None
        assert media_channel.default_auto_archive_duration == datetime.timedelta(minutes=1440)
        assert media_channel.default_thread_rate_limit_per_user == datetime.timedelta(minutes=0)
        assert media_channel.rate_limit_per_user == datetime.timedelta(minutes=0)
        assert media_channel.default_sort_order == channel_models.ForumSortOrderType.LATEST_ACTIVITY
        assert media_channel.default_layout == channel_models.ForumLayoutType.NOT_SET

    def test_serialize_forum_tag(self, entity_factory_impl):
        tag = channel_models.ForumTag(id=snowflakes.Snowflake(123), name="test", moderated=True, emoji=None)
        unicode_emoji = object()
        emoji_id = object()

        with mock.patch.object(channel_models.ForumTag, "unicode_emoji", new=unicode_emoji):
            with mock.patch.object(channel_models.ForumTag, "emoji_id", new=emoji_id):
                assert entity_factory_impl.serialize_forum_tag(tag) == {
                    "id": 123,
                    "name": "test",
                    "moderated": True,
                    "emoji_id": emoji_id,
                    "emoji_name": unicode_emoji,
                }

    def test_deserialize_thread_member(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, thread_member_payload: dict[str, typing.Any]
    ):
        thread_member = entity_factory_impl.deserialize_thread_member(thread_member_payload)

        assert thread_member.thread_id == 123321
        assert thread_member.user_id == 494949494
        assert thread_member.joined_at == datetime.datetime(2022, 2, 28, 1, 49, 3, 599821, tzinfo=datetime.UTC)
        assert thread_member.flags == 696969

    def test_deserialize_thread_member_with_passed_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, thread_member_payload: dict[str, typing.Any]
    ):
        thread_member = entity_factory_impl.deserialize_thread_member(
            {"join_timestamp": "2022-02-28T01:49:03.599821+00:00", "flags": 494949}, thread_id=123321, user_id=65132123
        )

        assert thread_member.thread_id == 123321
        assert thread_member.user_id == 65132123

    def test_deserialize_guild_thread_returns_right_type(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
    ):
        for payload, expected_type in [
            (guild_news_thread_payload, channel_models.GuildNewsThread),
            (guild_public_thread_payload, channel_models.GuildPublicThread),
            (guild_private_thread_payload, channel_models.GuildPrivateThread),
        ]:
            assert isinstance(entity_factory_impl.deserialize_guild_thread(payload), expected_type)

    def test_deserialize_guild_thread_returns_right_type_with_passed_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
    ):
        mock_member = channel_models.ThreadMember(
            thread_id=snowflakes.Snowflake(1),
            user_id=snowflakes.Snowflake(2),
            joined_at=datetime.datetime(2022, 1, 1, tzinfo=datetime.timezone.utc),
            flags=0,
        )
        for payload in [guild_news_thread_payload, guild_public_thread_payload, guild_private_thread_payload]:
            del payload["member"]
            del payload["guild_id"]
            result = entity_factory_impl.deserialize_guild_thread(
                payload, member=mock_member, guild_id=snowflakes.Snowflake(3412123)
            )

            assert result.member is mock_member
            assert result.guild_id == 3412123

    def test_deserialize_guild_thread_returns_right_type_with_passed_user_id(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
    ):
        for payload in [guild_news_thread_payload, guild_public_thread_payload, guild_private_thread_payload]:
            # These may be sharing the same member payload so we need to copy it first
            payload["member"] = payload["member"].copy()
            del payload["member"]["user_id"]

            result = entity_factory_impl.deserialize_guild_thread(payload, user_id=snowflakes.Snowflake(763423454))

            assert result.member.user_id == 763423454

    @pytest.mark.parametrize(
        "channel_type",
        {*channel_models.ChannelType, -99999}.difference(
            {
                channel_models.ChannelType.GUILD_PRIVATE_THREAD,
                channel_models.ChannelType.GUILD_NEWS_THREAD,
                channel_models.ChannelType.GUILD_PUBLIC_THREAD,
            }
        ),
    )
    def test_deserialize_guild_thread_handles_unknown_channel_type(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, channel_type: int
    ):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_guild_thread({"type": channel_type})

    def test_deserialize_guild_news_thread(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: traits.RESTAware,
        guild_news_thread_payload: dict[str, typing.Any],
        thread_member_payload: dict[str, typing.Any],
    ):
        thread = entity_factory_impl.deserialize_guild_news_thread(guild_news_thread_payload)

        assert thread.id == 946900871160164393
        assert thread.app is mock_app
        assert thread.guild_id == 574921006817476608
        assert thread.parent_id == 881729820747268137
        assert thread.owner_id == 115590097100865541
        assert thread.name == "meow"
        assert thread.type is channel_models.ChannelType.GUILD_NEWS_THREAD
        assert thread.last_message_id == 947692646883803166
        assert thread.is_archived is True
        assert thread.archive_timestamp == datetime.datetime(2022, 2, 28, 3, 15, 4, 379000, tzinfo=datetime.UTC)
        assert thread.auto_archive_duration == datetime.timedelta(minutes=10080)
        assert thread.is_locked is False
        assert thread.thread_created_at == datetime.datetime(2022, 2, 28, 3, 12, 4, 379000, tzinfo=datetime.UTC)
        assert thread.approximate_message_count == 1
        assert thread.approximate_member_count == 3
        assert thread.rate_limit_per_user == datetime.timedelta(seconds=53)
        assert thread.member == entity_factory_impl.deserialize_thread_member(
            thread_member_payload, thread_id=946900871160164393
        )
        assert isinstance(thread, channel_models.GuildNewsThread)

    def test_deserialize_guild_news_thread_when_null_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_news_thread_payload: dict[str, typing.Any]
    ):
        guild_news_thread_payload["last_message_id"] = None

        thread = entity_factory_impl.deserialize_guild_news_thread(guild_news_thread_payload)

        assert thread.last_message_id is None

    def test_deserialize_guild_news_thread_when_unset_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_news_thread_payload: dict[str, typing.Any]
    ):
        del guild_news_thread_payload["last_message_id"]
        del guild_news_thread_payload["guild_id"]
        del guild_news_thread_payload["member"]
        del guild_news_thread_payload["thread_metadata"]["create_timestamp"]

        thread = entity_factory_impl.deserialize_guild_news_thread(
            guild_news_thread_payload, guild_id=snowflakes.Snowflake(4512333123)
        )

        assert thread.member is None
        assert thread.guild_id == 4512333123
        assert thread.last_message_id is None
        assert thread.thread_created_at is None

    def test_deserialize_guild_news_thread_when_passed_through_member(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_news_thread_payload: dict[str, typing.Any]
    ):
        del guild_news_thread_payload["member"]
        mock_member = channel_models.ThreadMember(
            thread_id=snowflakes.Snowflake(1),
            user_id=snowflakes.Snowflake(2),
            joined_at=datetime.datetime(2022, 1, 1, tzinfo=datetime.timezone.utc),
            flags=0,
        )

        thread = entity_factory_impl.deserialize_guild_news_thread(guild_news_thread_payload, member=mock_member)

        assert thread.member is mock_member

    def test_deserialize_guild_news_thread_when_passed_through_user_id(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_news_thread_payload: dict[str, typing.Any]
    ):
        del guild_news_thread_payload["member"]["user_id"]

        thread = entity_factory_impl.deserialize_guild_news_thread(
            guild_news_thread_payload, user_id=snowflakes.Snowflake(763423454)
        )

        assert thread.member.user_id == 763423454

    def test_deserialize_guild_public_thread(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: traits.RESTAware,
        guild_public_thread_payload: dict[str, typing.Any],
        thread_member_payload: dict[str, typing.Any],
    ):
        thread = entity_factory_impl.deserialize_guild_public_thread(guild_public_thread_payload)

        assert thread.id == 947643783913308301
        assert thread.app is mock_app
        assert thread.guild_id == 574921006817476608
        assert thread.parent_id == 744183190998089820
        assert thread.owner_id == 115590097100865541
        assert thread.type is channel_models.ChannelType.GUILD_PUBLIC_THREAD
        assert thread.flags == channel_models.ChannelFlag.PINNED
        assert thread.name == "e"
        assert thread.last_message_id == 947690877000753252
        assert thread.is_archived is False
        assert thread.archive_timestamp == datetime.datetime(2022, 2, 28, 3, 5, 10, 529000, tzinfo=datetime.UTC)
        assert thread.auto_archive_duration == datetime.timedelta(minutes=1440)
        assert thread.is_locked is False
        assert thread.thread_created_at == datetime.datetime(2022, 2, 28, 3, 5, 9, 529000, tzinfo=datetime.UTC)
        assert thread.approximate_message_count == 1
        assert thread.approximate_member_count == 3
        assert thread.rate_limit_per_user == datetime.timedelta(seconds=23)
        assert thread.member == entity_factory_impl.deserialize_thread_member(
            thread_member_payload, thread_id=947643783913308301
        )
        assert thread.applied_tag_ids == [123, 456]

    def test_deserialize_guild_public_thread_when_null_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_public_thread_payload: dict[str, typing.Any]
    ):
        guild_public_thread_payload["last_message_id"] = None

        thread = entity_factory_impl.deserialize_guild_public_thread(guild_public_thread_payload)

        assert thread.last_message_id is None

    def test_deserialize_guild_public_thread_when_unset_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_public_thread_payload: dict[str, typing.Any]
    ):
        del guild_public_thread_payload["last_message_id"]
        del guild_public_thread_payload["guild_id"]
        del guild_public_thread_payload["member"]
        del guild_public_thread_payload["flags"]
        del guild_public_thread_payload["applied_tags"]
        del guild_public_thread_payload["thread_metadata"]["create_timestamp"]

        thread = entity_factory_impl.deserialize_guild_public_thread(
            guild_public_thread_payload, guild_id=snowflakes.Snowflake(54123123123)
        )

        assert thread.last_message_id is None
        assert thread.guild_id == 54123123123
        assert thread.member is None
        assert thread.flags == channel_models.ChannelFlag.NONE
        assert thread.applied_tag_ids == []
        assert thread.thread_created_at is None

    def test_deserialize_guild_public_thread_when_passed_through_member(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_public_thread_payload: dict[str, typing.Any]
    ):
        del guild_public_thread_payload["member"]
        mock_member = channel_models.ThreadMember(
            thread_id=snowflakes.Snowflake(1),
            user_id=snowflakes.Snowflake(2),
            joined_at=datetime.datetime(2022, 1, 1, tzinfo=datetime.timezone.utc),
            flags=0,
        )

        thread = entity_factory_impl.deserialize_guild_public_thread(guild_public_thread_payload, member=mock_member)

        assert thread.member is mock_member

    def test_deserialize_guild_public_thread_when_passed_through_user_id(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_public_thread_payload: dict[str, typing.Any]
    ):
        del guild_public_thread_payload["member"]["user_id"]

        thread = entity_factory_impl.deserialize_guild_public_thread(
            guild_public_thread_payload, user_id=snowflakes.Snowflake(22123)
        )

        assert thread.member.user_id == 22123

    def test_deserialize_guild_private_thread(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: traits.RESTAware,
        guild_private_thread_payload: dict[str, typing.Any],
        thread_member_payload: dict[str, typing.Any],
    ):
        thread = entity_factory_impl.deserialize_guild_private_thread(guild_private_thread_payload)

        assert thread.id == 947690637610844210
        assert thread.app is mock_app
        assert thread.guild_id == 574921006817476608
        assert thread.parent_id == 744183190998089820
        assert thread.owner_id == 115590097100865541
        assert thread.type is channel_models.ChannelType.GUILD_PRIVATE_THREAD
        assert thread.name == "ea"
        assert thread.last_message_id == 947690683144237128
        assert thread.is_archived is False
        assert thread.archive_timestamp == datetime.datetime(2022, 2, 28, 3, 4, 56, 247000, tzinfo=datetime.UTC)
        assert thread.auto_archive_duration == datetime.timedelta(minutes=4320)
        assert thread.is_locked is False
        assert thread.thread_created_at == datetime.datetime(2022, 2, 28, 3, 4, 15, 247000, tzinfo=datetime.UTC)
        assert thread.is_invitable is True
        assert thread.approximate_message_count == 2
        assert thread.approximate_member_count == 3
        assert thread.rate_limit_per_user == datetime.timedelta(seconds=0)
        assert thread.member == entity_factory_impl.deserialize_thread_member(
            thread_member_payload, thread_id=947690637610844210
        )

    def test_deserialize_guild_private_thread_when_null_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_private_thread_payload: dict[str, typing.Any]
    ):
        guild_private_thread_payload["last_message_id"] = None

        thread = entity_factory_impl.deserialize_guild_private_thread(guild_private_thread_payload)

        assert thread.last_message_id is None

    def test_deserialize_guild_private_thread_when_unset_fields(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_private_thread_payload: dict[str, typing.Any]
    ):
        del guild_private_thread_payload["last_message_id"]
        del guild_private_thread_payload["guild_id"]
        del guild_private_thread_payload["member"]
        del guild_private_thread_payload["thread_metadata"]["create_timestamp"]

        thread = entity_factory_impl.deserialize_guild_private_thread(
            guild_private_thread_payload, guild_id=snowflakes.Snowflake(66655544434332)
        )

        assert thread.guild_id == 66655544434332
        assert thread.last_message_id is None
        assert thread.member is None
        assert thread.thread_created_at is None

    def test_deserialize_guild_private_thread_when_passed_through_member(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_private_thread_payload: dict[str, typing.Any]
    ):
        del guild_private_thread_payload["member"]
        mock_member = channel_models.ThreadMember(
            thread_id=snowflakes.Snowflake(1),
            user_id=snowflakes.Snowflake(2),
            joined_at=datetime.datetime(2022, 1, 1, tzinfo=datetime.timezone.utc),
            flags=0,
        )

        thread = entity_factory_impl.deserialize_guild_private_thread(guild_private_thread_payload, member=mock_member)

        assert thread.member is mock_member

    def test_deserialize_guild_private_thread_when_passed_through_user_id(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl, guild_private_thread_payload: dict[str, typing.Any]
    ):
        del guild_private_thread_payload["member"]["user_id"]

        thread = entity_factory_impl.deserialize_guild_private_thread(
            guild_private_thread_payload, user_id=snowflakes.Snowflake(22123)
        )

        assert thread.member.user_id == 22123

    def test_deserialize_channel_returns_right_type(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        dm_channel_payload: dict[str, typing.Any],
        group_dm_channel_payload: dict[str, typing.Any],
        guild_category_payload: dict[str, typing.Any],
        guild_text_channel_payload: dict[str, typing.Any],
        guild_news_channel_payload: dict[str, typing.Any],
        guild_voice_channel_payload: dict[str, typing.Any],
        guild_stage_channel_payload: dict[str, typing.Any],
        guild_forum_channel_payload: dict[str, typing.Any],
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
    ):
        for payload, expected_type in [
            (dm_channel_payload, channel_models.DMChannel),
            (group_dm_channel_payload, channel_models.GroupDMChannel),
            (guild_category_payload, channel_models.GuildCategory),
            (guild_text_channel_payload, channel_models.GuildTextChannel),
            (guild_news_channel_payload, channel_models.GuildNewsChannel),
            (guild_voice_channel_payload, channel_models.GuildVoiceChannel),
            (guild_stage_channel_payload, channel_models.GuildStageChannel),
            (guild_forum_channel_payload, channel_models.GuildForumChannel),
            (guild_news_thread_payload, channel_models.GuildNewsThread),
            (guild_public_thread_payload, channel_models.GuildPublicThread),
            (guild_private_thread_payload, channel_models.GuildPrivateThread),
        ]:
            assert isinstance(entity_factory_impl.deserialize_channel(payload), expected_type)

    def test_deserialize_channel_when_passed_guild_id(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        guild_category_payload: dict[str, typing.Any],
        guild_text_channel_payload: dict[str, typing.Any],
        guild_news_channel_payload: dict[str, typing.Any],
        guild_voice_channel_payload: dict[str, typing.Any],
        guild_stage_channel_payload: dict[str, typing.Any],
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
    ):
        for payload in [
            guild_category_payload,
            guild_text_channel_payload,
            guild_news_channel_payload,
            guild_voice_channel_payload,
            guild_stage_channel_payload,
            guild_news_thread_payload,
            guild_public_thread_payload,
            guild_private_thread_payload,
        ]:
            del payload["guild_id"]
            result = entity_factory_impl.deserialize_channel(payload, guild_id=snowflakes.Snowflake(2394949234123))
            assert isinstance(result, channel_models.GuildChannel)
            assert result.guild_id == 2394949234123

    def test_deserialize_channel_handles_unknown_channel_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_channel({"type": -9999999999})

    @pytest.mark.parametrize(
        ("type_", "fn"),
        [
            (0, "deserialize_guild_text_channel"),
            (2, "deserialize_guild_voice_channel"),
            (4, "deserialize_guild_category"),
            (5, "deserialize_guild_news_channel"),
            (13, "deserialize_guild_stage_channel"),
        ],
    )
    def test_deserialize_channel_when_guild(self, mock_app, type_, fn):
        payload = {"type": type_}

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            assert entity_factory_impl.deserialize_channel(payload, guild_id=123) is expected_fn.return_value

        expected_fn.assert_called_once_with(payload, guild_id=123)

    @pytest.mark.parametrize(("type_", "fn"), [(1, "deserialize_dm"), (3, "deserialize_group_dm")])
    def test_deserialize_channel_when_dm(self, mock_app, type_, fn):
        payload = {"type": type_}

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            assert entity_factory_impl.deserialize_channel(payload, guild_id=123123123) is expected_fn.return_value

        expected_fn.assert_called_once_with(payload)

    def test_deserialize_channel_when_unknown_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_channel({"type": -111})

    ################
    # EMBED MODELS #
    ################

    @pytest.fixture
    def embed_payload(self):
        return {
            "title": "embed title",
            "description": "embed description",
            "url": "https://somewhere.com",
            "timestamp": "2020-03-22T16:40:39.218000+00:00",
            "color": 14014915,
            "footer": {
                "text": "footer text",
                "icon_url": "https://somewhere.com/footer.png",
                "proxy_icon_url": "https://media.somewhere.com/footer.png",
            },
            "image": {
                "url": "https://somewhere.com/image.png",
                "proxy_url": "https://media.somewhere.com/image.png",
                "height": 122,
                "width": 133,
                "placeholder": "image thumbhash",
                "placeholder_version": 1,
                "flags": 32,
            },
            "thumbnail": {
                "url": "https://somewhere.com/thumbnail.png",
                "proxy_url": "https://media.somewhere.com/thumbnail.png",
                "height": 123,
                "width": 456,
                "placeholder": "thumbnail thumbhash",
                "placeholder_version": 1,
                "flags": 32,
            },
            "video": {
                "url": "https://somewhere.com/video.mp4",
                "placeholder": "video thumbhash",
                "placeholder_version": 1,
                "flags": 32,
                "height": 1234,
                "width": 4567,
                "proxy_url": "https://somewhere.com/proxy/video.mp4",
            },
            "provider": {"name": "some name", "url": "https://somewhere.com/provider"},
            "author": {
                "name": "some name",
                "url": "https://somewhere.com/author-url",
                "icon_url": "https://somewhere.com/author.png",
                "proxy_icon_url": "https://media.somewhere.com/author.png",
            },
            "fields": [{"name": "title", "value": "some value", "inline": True}],
            "flags": 48,
        }

    def test_deserialize_embed_with_full_embed(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(embed_payload)
        assert embed.title == "embed title"
        assert (
            embed.flags
            == embed_models.EmbedFlag.CONTAINS_EXPLICIT_CONTENT | embed_models.EmbedFlag.IS_CONTENT_INVENTORY_ENTRY
        )
        assert embed.description == "embed description"
        assert embed.url == "https://somewhere.com"
        assert embed.timestamp == datetime.datetime(2020, 3, 22, 16, 40, 39, 218000, tzinfo=datetime.UTC)
        assert embed.color == color_models.Color(14014915)
        assert isinstance(embed.color, color_models.Color)
        # EmbedFooter
        assert embed.footer.text == "footer text"
        assert embed.footer.icon.resource.url == "https://somewhere.com/footer.png"
        assert embed.footer.icon.proxy_resource.url == "https://media.somewhere.com/footer.png"
        assert isinstance(embed.footer, embed_models.EmbedFooter)
        # EmbedImage
        assert embed.image.resource.url == "https://somewhere.com/image.png"
        assert embed.image.proxy_resource.url == "https://media.somewhere.com/image.png"
        assert embed.image.height == 122
        assert embed.image.width == 133
        assert embed.image.placeholder == "image thumbhash"
        assert embed.image.placeholder_version == 1
        assert embed.image.flags == embed_models.EmbedMediaFlag.IS_ANIMATED
        assert isinstance(embed.image, embed_models.EmbedImage)
        # EmbedThumbnail
        assert embed.thumbnail.resource.url == "https://somewhere.com/thumbnail.png"
        assert embed.thumbnail.proxy_resource.url == "https://media.somewhere.com/thumbnail.png"
        assert embed.thumbnail.height == 123
        assert embed.thumbnail.width == 456
        assert embed.thumbnail.placeholder == "thumbnail thumbhash"
        assert embed.thumbnail.placeholder_version == 1
        assert embed.thumbnail.flags == embed_models.EmbedMediaFlag.IS_ANIMATED
        assert isinstance(embed.thumbnail, embed_models.EmbedImage)
        # EmbedVideo
        assert embed.video.resource.url == "https://somewhere.com/video.mp4"
        assert embed.video.proxy_resource.url == "https://somewhere.com/proxy/video.mp4"
        assert embed.video.height == 1234
        assert embed.video.width == 4567
        assert embed.video.placeholder == "video thumbhash"
        assert embed.video.placeholder_version == 1
        assert embed.video.flags == embed_models.EmbedMediaFlag.IS_ANIMATED
        assert isinstance(embed.video, embed_models.EmbedVideo)
        # EmbedProvider
        assert embed.provider.name == "some name"
        assert embed.provider.url == "https://somewhere.com/provider"
        assert isinstance(embed.provider, embed_models.EmbedProvider)
        # EmbedAuthor
        assert embed.author.name == "some name"
        assert embed.author.url == "https://somewhere.com/author-url"
        assert embed.author.icon.resource.url == "https://somewhere.com/author.png"
        assert embed.author.icon.proxy_resource.url == "https://media.somewhere.com/author.png"
        assert isinstance(embed.author, embed_models.EmbedAuthor)
        # EmbedField
        assert len(embed.fields) == 1
        field = embed.fields[0]
        assert field.name == "title"
        assert field.value == "some value"
        assert field.is_inline is True
        assert isinstance(field, embed_models.EmbedField)

    def test_deserialize_embed_with_partial_sub_fields(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(
            {
                "footer": {"text": "footer text"},
                "image": {"url": "https://blahblah.blahblahblah"},
                "thumbnail": {"url": "https://blahblah2.blahblahblah"},
                "video": {"url": "https://blahblah3.blahblahblah"},
                "provider": {"url": "https://blahbla5h.blahblahblah"},
                "author": {"name": "author name"},
            }
        )
        # EmbedFooter
        assert embed.footer.text == "footer text"
        assert embed.footer.icon is None
        # EmbedImage
        assert embed.image.resource.url == "https://blahblah.blahblahblah"
        assert embed.image.proxy_resource is None
        assert embed.image.width is None
        assert embed.image.height is None
        # EmbedThumbnail
        assert embed.thumbnail.resource.url == "https://blahblah2.blahblahblah"
        assert embed.thumbnail.proxy_resource is None
        assert embed.thumbnail.height is None
        assert embed.thumbnail.width is None
        # EmbedVideo
        assert embed.video.resource.url == "https://blahblah3.blahblahblah"
        assert embed.video.proxy_resource is None
        assert embed.video.height is None
        assert embed.video.width is None
        # EmbedProvider
        assert embed.provider.name is None
        assert embed.provider.url == "https://blahbla5h.blahblahblah"
        # EmbedAuthor
        assert embed.author.name == "author name"
        assert embed.author.url is None
        assert embed.author.icon is None

    def test_deserialize_embed_with_other_null_sub_fields(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(
            {
                "footer": {"text": "footer text"},
                "provider": {"name": "name name"},
                "author": {"url": "urlurlurl"},
                "fields": [{"name": "title", "value": "some value"}],
            }
        )
        # EmbedProvider
        assert embed.provider.name == "name name"
        assert embed.provider.url is None
        # EmbedAuthor
        assert embed.author.name is None
        assert embed.author.url == "urlurlurl"
        assert embed.author.icon is None

    def test_deserialize_embed_with_partial_fields(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(
            {
                "footer": {"text": "footer text"},
                "image": {},
                "thumbnail": {},
                "video": {},
                "provider": {},
                "author": {"name": "author name"},
                "fields": [{"name": "title", "value": "some value"}],
            }
        )
        # EmbedFooter
        assert embed.footer.text == "footer text"
        assert embed.footer.icon is None
        # EmbedImage
        assert embed.image is None
        # EmbedThumbnail
        assert embed.thumbnail is None
        # EmbedVideo
        assert embed.video is None
        # EmbedProvider
        assert embed.provider is None
        # EmbedAuthor
        assert embed.author.name == "author name"
        assert embed.author.url is None
        assert embed.author.icon is None
        # EmbedField
        assert len(embed.fields) == 1
        field = embed.fields[0]
        assert field.name == "title"
        assert field.value == "some value"
        assert field.is_inline is False
        assert isinstance(field, embed_models.EmbedField)

    def test_deserialize_embed_with_empty_embed(self, entity_factory_impl):
        embed = entity_factory_impl.deserialize_embed({})
        assert embed.title is None
        assert embed.description is None
        assert embed.url is None
        assert embed.timestamp is None
        assert embed.color is None
        assert embed.footer is None
        assert embed.image is None
        assert embed.thumbnail is None
        assert embed.video is None
        assert embed.provider is None
        assert embed.author is None
        assert embed.fields == []

    def test_serialize_embed_with_non_url_resources_provides_attachments(self, entity_factory_impl):
        footer_icon = embed_models.EmbedResource(resource=files.File("cat.png"))
        thumbnail = embed_models.EmbedImage(resource=files.File("dog.png"))
        image = embed_models.EmbedImage(resource=files.Bytes(b"potato kung fu", "sushi.pdf"))
        author_icon = embed_models.EmbedResource(resource=files.Bytes(b"potato kung fu^2", "sushi².jpg"))
        video_icon = embed_models.EmbedResource(resource=files.Bytes(b"whatevr", "sushi².mp4"))

        payload, resources = entity_factory_impl.serialize_embed(
            embed_models.Embed(
                title="Title",
                description="Nyaa",
                url="https://some-url",
                timestamp=datetime.datetime(2020, 5, 29, 20, 37, 22, 865139, tzinfo=datetime.UTC),
                color=color_models.Color(321321),
                footer=embed_models.EmbedFooter(text="TEXT", icon=footer_icon),
                image=image,
                thumbnail=thumbnail,
                author=embed_models.EmbedAuthor(name="AUTH ME", url="wss://\\_/-_-\\_/", icon=author_icon),
                fields=[embed_models.EmbedField(value="VALUE", name="NAME", inline=True)],
                provider=None,
                video=embed_models.EmbedVideo(resource=video_icon),
                flags=embed_models.EmbedFlag.NONE,
            )
        )

        # Non URL bois should be returned in the resources container.
        assert len(resources) == 4
        assert footer_icon.resource in resources
        assert thumbnail.resource in resources
        assert image.resource in resources
        assert author_icon.resource in resources

        assert payload == {
            "title": "Title",
            "description": "Nyaa",
            "url": "https://some-url",
            "timestamp": "2020-05-29T20:37:22.865139+00:00",
            "color": 321321,
            "footer": {"text": "TEXT", "icon_url": footer_icon.url},
            "image": {"url": image.url},
            "thumbnail": {"url": thumbnail.url},
            "author": {"name": "AUTH ME", "url": "wss://\\_/-_-\\_/", "icon_url": author_icon.url},
            "fields": [{"value": "VALUE", "name": "NAME", "inline": True}],
        }

    def test_serialize_embed_with_url_resources_does_not_provide_attachments(self, entity_factory_impl):
        class DummyWebResource(files.WebResource):
            @property
            def url(self) -> str:
                return "http://lolbook.com"

            @property
            def filename(self) -> str:
                return "lolbook.png"

        footer_icon = embed_models.EmbedResource(resource=files.URL("http://http.cat"))
        thumbnail = embed_models.EmbedImage(resource=DummyWebResource())
        image = embed_models.EmbedImage(resource=files.URL("http://bazbork.com"))
        author_icon = embed_models.EmbedResource(resource=files.URL("http://foobar.com"))

        payload, resources = entity_factory_impl.serialize_embed(
            embed_models.Embed(
                title="Title",
                description="Nyaa",
                url="https://some-url",
                timestamp=datetime.datetime(2020, 5, 29, 20, 37, 22, 865139, tzinfo=datetime.UTC),
                color=color_models.Color(321321),
                footer=embed_models.EmbedFooter(text="TEXT", icon=footer_icon),
                image=image,
                thumbnail=thumbnail,
                author=embed_models.EmbedAuthor(name="AUTH ME", url="wss://\\_/-_-\\_/", icon=author_icon),
                fields=[embed_models.EmbedField(value="VALUE", name="NAME", inline=True)],
                video=embed_models.EmbedVideo(
                    resource=embed_models.EmbedResource(resource=files.URL("http://foobar.com"))
                ),
                provider=embed_models.EmbedProvider(name="I said nya"),
                flags=embed_models.EmbedFlag.NONE,
            )
        )

        # Non URL bois should be returned in the resources container.
        assert footer_icon.resource not in resources
        assert thumbnail.resource not in resources
        assert image.resource not in resources
        assert author_icon.resource not in resources
        assert not resources

        assert payload == {
            "title": "Title",
            "description": "Nyaa",
            "url": "https://some-url",
            "timestamp": "2020-05-29T20:37:22.865139+00:00",
            "color": 321321,
            "footer": {"text": "TEXT", "icon_url": footer_icon.url},
            "image": {"url": image.url},
            "thumbnail": {"url": thumbnail.url},
            "author": {"name": "AUTH ME", "url": "wss://\\_/-_-\\_/", "icon_url": author_icon.url},
            "fields": [{"value": "VALUE", "name": "NAME", "inline": True}],
        }

    def test_serialize_embed_with_null_sub_fields(self, entity_factory_impl):
        payload, resources = entity_factory_impl.serialize_embed(
            embed_models.Embed(
                title="Title",
                description="Nyaa",
                url="https://some-url",
                timestamp=datetime.datetime(2020, 5, 29, 20, 37, 22, 865139, tzinfo=datetime.UTC),
                color=color_models.Color(321321),
                footer=embed_models.EmbedFooter(),
                author=embed_models.EmbedAuthor(),
                video=None,
                provider=None,
                image=None,
                thumbnail=None,
                flags=embed_models.EmbedFlag.NONE,
            )
        )
        assert payload == {
            "title": "Title",
            "description": "Nyaa",
            "url": "https://some-url",
            "timestamp": "2020-05-29T20:37:22.865139+00:00",
            "color": 321321,
            "author": {},
            "footer": {},
        }
        assert resources == []

    @pytest.mark.parametrize("embed_type", [embed_models.Embed, embed_models.EmbedBuilder])
    def test_serialize_embed_with_null_attributes(self, entity_factory_impl, embed_type):
        assert entity_factory_impl.serialize_embed(embed_type()) == ({}, [])

    def test_serialize_embed_with_received_embed(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(embed_payload)

        payload, resources = entity_factory_impl.serialize_embed(embed)

        assert payload == {
            "title": "embed title",
            "description": "embed description",
            "url": "https://somewhere.com",
            "timestamp": "2020-03-22T16:40:39.218000+00:00",
            "color": 14014915,
            "footer": {"text": "footer text", "icon_url": "https://somewhere.com/footer.png"},
            "image": {"url": "https://somewhere.com/image.png"},
            "thumbnail": {"url": "https://somewhere.com/thumbnail.png"},
            "author": {
                "name": "some name",
                "url": "https://somewhere.com/author-url",
                "icon_url": "https://somewhere.com/author.png",
            },
            "fields": [{"name": "title", "value": "some value", "inline": True}],
        }
        assert resources == []

    def test_serialize_embed_from_embed_round_trip(self, entity_factory_impl, embed_payload):
        embed = entity_factory_impl.deserialize_embed(embed_payload)

        assert entity_factory_impl.serialize_embed(
            embed_models.EmbedBuilder.from_embed(embed)
        ) == entity_factory_impl.serialize_embed(embed)

    @pytest.mark.parametrize(
        "field_kwargs", [{"name": None, "value": "correct value"}, {"name": "correct value", "value": None}]
    )
    def test_serialize_embed_validators(self, entity_factory_impl, field_kwargs):
        embed_obj = embed_models.EmbedBuilder()
        embed_obj._fields = [embed_models.EmbedField(**field_kwargs)]
        with pytest.raises(TypeError):
            entity_factory_impl.serialize_embed(embed_obj)

    ################
    # EMOJI MODELS #
    ################

    def test_deserialize_unicode_emoji(self, entity_factory_impl):
        emoji = entity_factory_impl.deserialize_unicode_emoji({"name": "🤷"})
        assert emoji.name == "🤷"
        assert isinstance(emoji, emoji_models.UnicodeEmoji)

    def test_deserialize_custom_emoji(self, entity_factory_impl, mock_app, custom_emoji_payload):
        emoji = entity_factory_impl.deserialize_custom_emoji(custom_emoji_payload)
        assert emoji.id == snowflakes.Snowflake(691225175349395456)
        assert emoji.name == "test"
        assert emoji.is_animated is True
        assert isinstance(emoji, emoji_models.CustomEmoji)

    def test_deserialize_custom_emoji_with_unset_and_null_fields(
        self, entity_factory_impl, mock_app, custom_emoji_payload
    ):
        emoji = entity_factory_impl.deserialize_custom_emoji({"id": "691225175349395456", "name": None})
        assert emoji.is_animated is False
        assert emoji.name is None

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_known_custom_emojis(self, entity_factory_impl, known_custom_emoji_payload, as_raw):
        guild_id = snowflakes.Snowflake(1235123)
        emojis = entity_factory_impl.deserialize_known_custom_emojis(
            _maybe_raw([known_custom_emoji_payload], as_raw), guild_id=guild_id
        )

        assert emojis == [
            entity_factory_impl.deserialize_known_custom_emoji(known_custom_emoji_payload, guild_id=guild_id)
        ]
        assert emojis[0].guild_id == guild_id

    def test_deserialize_known_custom_emoji(
        self, entity_factory_impl, mock_app, user_payload, known_custom_emoji_payload
    ):
        emoji = entity_factory_impl.deserialize_known_custom_emoji(
            known_custom_emoji_payload, guild_id=snowflakes.Snowflake(1235123)
        )
        assert emoji.app is mock_app
        assert emoji.id == 12345
        assert emoji.guild_id == 1235123
        assert emoji.name == "testing"
        assert emoji.is_animated is False
        assert emoji.role_ids == [123, 456]
        assert emoji.user == entity_factory_impl.deserialize_user(user_payload)
        assert emoji.is_colons_required is True
        assert emoji.is_managed is False
        assert emoji.is_available is True
        assert isinstance(emoji, emoji_models.KnownCustomEmoji)

    def test_deserialize_known_custom_emoji_with_unset_fields(self, entity_factory_impl):
        emoji = entity_factory_impl.deserialize_known_custom_emoji(
            {
                "id": "12345",
                "name": "testing",
                "available": True,
                "roles": ["123", "456"],
                "require_colons": True,
                "managed": False,
            },
            guild_id=snowflakes.Snowflake(642334234),
        )
        assert emoji.user is None
        assert emoji.is_animated is False

    @pytest.mark.parametrize(
        ("payload", "expected_type"),
        [({"name": "🤷"}, emoji_models.UnicodeEmoji), ({"id": "1234", "name": "test"}, emoji_models.CustomEmoji)],
    )
    def test_deserialize_emoji_returns_expected_type(self, entity_factory_impl, payload, expected_type):
        isinstance(entity_factory_impl.deserialize_emoji(payload), expected_type)

    ##################
    # GATEWAY MODELS #
    ##################

    @pytest.fixture
    def gateway_bot_payload(self):
        return {
            "url": "wss://gateway.discord.gg",
            "shards": 1,
            "session_start_limit": {"total": 1000, "remaining": 991, "reset_after": 14170186, "max_concurrency": 5},
        }

    def test_deserialize_gateway_bot(self, entity_factory_impl, gateway_bot_payload):
        gateway_bot = entity_factory_impl.deserialize_gateway_bot_info(gateway_bot_payload)
        assert isinstance(gateway_bot, gateway_models.GatewayBotInfo)
        assert gateway_bot.url == "wss://gateway.discord.gg"
        assert gateway_bot.shard_count == 1
        # SessionStartLimit
        assert isinstance(gateway_bot.session_start_limit, gateway_models.SessionStartLimit)
        assert gateway_bot.session_start_limit.max_concurrency == 5
        assert gateway_bot.session_start_limit.total == 1000
        assert gateway_bot.session_start_limit.remaining == 991
        assert gateway_bot.session_start_limit.reset_after == datetime.timedelta(milliseconds=14170186)

    ################
    # GUILD MODELS #
    ################

    @pytest.fixture
    def guild_embed_payload(self):
        return {"channel_id": "123123123", "enabled": True}

    def test_deserialize_widget_embed(self, entity_factory_impl, mock_app, guild_embed_payload):
        guild_embed = entity_factory_impl.deserialize_guild_widget(guild_embed_payload)
        assert guild_embed.app is mock_app
        assert guild_embed.channel_id == 123123123
        assert guild_embed.is_enabled is True
        assert isinstance(guild_embed, guild_models.GuildWidget)

    def test_deserialize_guild_embed_with_null_fields(self, entity_factory_impl, mock_app):
        assert entity_factory_impl.deserialize_guild_widget({"channel_id": None, "enabled": True}).channel_id is None

    @pytest.fixture
    def guild_welcome_screen_payload(self):
        return {
            "description": "What does the fox say? Nico Nico Nico NIIIIIIIIIIIIIIIIIIIIIII!!!!",
            "welcome_channels": [
                {
                    "channel_id": "87656344532234",
                    "description": "Follow for nothing",
                    "emoji_id": None,
                    "emoji_name": "📡",
                },
                {
                    "channel_id": "89563452341234",
                    "description": "Get help with cats",
                    "emoji_id": 31231351234,
                    "emoji_name": "dogGoesMeow",
                },
                {
                    "channel_id": "89563452341234",
                    "description": "Get help with cats",
                    "emoji_id": None,
                    "emoji_name": None,
                },
                {"channel_id": "92929292929", "description": "hi there", "emoji_id": "49494949", "emoji_name": None},
            ],
        }

    def test_deserialize_welcome_screen(self, entity_factory_impl, mock_app, guild_welcome_screen_payload):
        welcome_screen = entity_factory_impl.deserialize_welcome_screen(guild_welcome_screen_payload)

        assert welcome_screen.description == "What does the fox say? Nico Nico Nico NIIIIIIIIIIIIIIIIIIIIIII!!!!"

        assert welcome_screen.channels[0].channel_id == 87656344532234
        assert welcome_screen.channels[0].description == "Follow for nothing"

        assert isinstance(welcome_screen.channels[0].emoji_name, emoji_models.UnicodeEmoji)
        assert welcome_screen.channels[0].emoji_name == "📡"
        assert welcome_screen.channels[0].emoji_id is None

        assert not isinstance(welcome_screen.channels[1].emoji_name, emoji_models.UnicodeEmoji)
        assert welcome_screen.channels[1].emoji_name == "dogGoesMeow"
        assert welcome_screen.channels[1].emoji_id == 31231351234

        assert welcome_screen.channels[2].emoji_name is None
        assert welcome_screen.channels[2].emoji_id is None

        assert welcome_screen.channels[3].emoji_name is None
        assert welcome_screen.channels[3].emoji_id == 49494949

    def test_serialize_welcome_channel_with_custom_emoji(self, entity_factory_impl, mock_app):
        channel = guild_models.WelcomeChannel(
            channel_id=snowflakes.Snowflake(431231),
            description="meow",
            emoji_id=snowflakes.Snowflake(564123),
            emoji_name="boom",
        )
        result = entity_factory_impl.serialize_welcome_channel(channel)

        assert result == {"channel_id": "431231", "description": "meow", "emoji_id": "564123"}

    def test_serialize_welcome_channel_with_unicode_emoji(self, entity_factory_impl, mock_app):
        channel = guild_models.WelcomeChannel(
            channel_id=snowflakes.Snowflake(4312311),
            description="meow1",
            emoji_name=emoji_models.UnicodeEmoji("a"),
            emoji_id=None,
        )
        result = entity_factory_impl.serialize_welcome_channel(channel)

        assert result == {"channel_id": "4312311", "description": "meow1", "emoji_name": "a"}

    def test_serialize_welcome_channel_with_no_emoji(self, entity_factory_impl, mock_app):
        channel = guild_models.WelcomeChannel(
            channel_id=snowflakes.Snowflake(4312312), description="meow2", emoji_id=None, emoji_name=None
        )
        result = entity_factory_impl.serialize_welcome_channel(channel)

        assert result == {"channel_id": "4312312", "description": "meow2"}

    @pytest.fixture
    def guild_onboarding_prompt_payload(self) -> typing.MutableMapping[str, typing.Any]:
        return {
            "id": "123",
            "type": 0,
            "title": "test",
            "single_select": True,
            "required": True,
            "in_onboarding": True,
            "options": [
                {
                    "id": "456",
                    "channel_ids": ["123"],
                    "role_ids": ["123"],
                    "emoji": {"name": "❤️"},
                    "title": "title",
                    "description": "description",
                }
            ],
        }

    def test_deserialize_guild_onboarding_prompt(
        self, entity_factory_impl, guild_onboarding_prompt_payload: typing.MutableMapping[str, typing.Any]
    ):
        prompt = entity_factory_impl._deserialize_guild_onboarding_prompt(guild_onboarding_prompt_payload)
        assert isinstance(prompt, guild_models.GuildOnboardingPrompt)
        assert prompt.title == "test"
        assert prompt.id == 123
        assert prompt.type == guild_models.GuildOnboardingPromptType.MULTIPLE_CHOICE
        assert prompt.in_onboarding == True
        assert prompt.required == True
        assert prompt.single_select == True
        assert prompt.options == [
            guild_models.GuildOnboardingPromptOption(
                id=snowflakes.Snowflake("456"),
                channel_ids=[snowflakes.Snowflake("123")],
                role_ids=[snowflakes.Snowflake("123")],
                emoji=emoji_models.UnicodeEmoji("❤️"),
                title="title",
                description="description",
            )
        ]

    def test_deserialize_guild_onboarding(
        self, entity_factory_impl, guild_onboarding_prompt_payload: typing.MutableMapping[str, typing.Any]
    ):
        payload = {
            "default_channel_ids": ["123"],
            "prompts": [guild_onboarding_prompt_payload],
            "guild_id": "187",
            "enabled": True,
            "mode": guild_models.GuildOnboardingMode.ONBOARDING_DEFAULT.value,
        }
        onboarding = entity_factory_impl.deserialize_guild_onboarding(payload)
        assert onboarding.guild_id == snowflakes.Snowflake("187")
        assert onboarding.enabled == True
        assert onboarding.default_channel_ids == [snowflakes.Snowflake("123")]
        assert onboarding.mode == guild_models.GuildOnboardingMode.ONBOARDING_DEFAULT
        assert len(onboarding.prompts) == 1
        assert isinstance(onboarding.prompts[0], guild_models.GuildOnboardingPrompt)

    def test_deserialize_member(self, entity_factory_impl, mock_app, member_payload, user_payload):
        member_payload = {**member_payload, "guild_id": "76543325"}
        member = entity_factory_impl.deserialize_member(member_payload)
        assert member.app is mock_app
        assert member.guild_id == 76543325
        assert member.guild_avatar_hash == "estrogen"
        assert member.user == entity_factory_impl.deserialize_user(user_payload)
        assert member.nickname == "foobarbaz"
        assert member.role_ids == [11111, 22222, 33333, 44444, 76543325]
        assert member.joined_at == datetime.datetime(2015, 4, 26, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert member.premium_since == datetime.datetime(2019, 5, 17, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert member.raw_communication_disabled_until == datetime.datetime(
            2021, 10, 18, 6, 26, 56, 936000, tzinfo=datetime.UTC
        )
        assert member.is_deaf is False
        assert member.is_mute is True
        assert member.is_pending is False
        assert member.guild_flags == guild_models.GuildMemberFlags.DID_REJOIN
        assert isinstance(member, guild_models.Member)

    def test_deserialize_member_when_guild_id_already_in_role_array(
        self, entity_factory_impl, mock_app, member_payload, user_payload
    ):
        # While this isn't a legitimate case based on the current behaviour of the API, we still want to cover this
        # to ensure no duplication occurs.
        member_payload = {**member_payload, "guild_id": "76543325"}
        member_payload["roles"] = [11111, 22222, 76543325, 33333, 44444]
        member = entity_factory_impl.deserialize_member(member_payload)
        assert member.app is mock_app
        assert member.guild_id == 76543325
        assert member.user == entity_factory_impl.deserialize_user(user_payload)
        assert member.nickname == "foobarbaz"
        assert member.role_ids == [11111, 22222, 76543325, 33333, 44444]
        assert member.joined_at == datetime.datetime(2015, 4, 26, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert member.premium_since == datetime.datetime(2019, 5, 17, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert member.is_deaf is False
        assert member.is_mute is True
        assert member.guild_flags == guild_models.GuildMemberFlags.DID_REJOIN
        assert isinstance(member, guild_models.Member)

    def test_deserialize_member_with_null_fields(self, entity_factory_impl, user_payload):
        member = entity_factory_impl.deserialize_member(
            {
                "nick": None,
                "roles": ["11111", "22222", "33333", "44444"],
                "joined_at": None,
                "premium_since": None,
                "deaf": False,
                "avatar": None,
                "mute": True,
                "pending": False,
                "user": user_payload,
                "guild_id": "123123453234",
                "communication_disabled_until": None,
            }
        )
        assert member.nickname is None
        assert member.premium_since is None
        assert member.guild_avatar_hash is None
        assert member.joined_at is None
        assert isinstance(member, guild_models.Member)

    def test_deserialize_member_with_undefined_fields(self, entity_factory_impl, user_payload):
        member = entity_factory_impl.deserialize_member(
            {
                "roles": ["11111", "22222", "33333", "44444"],
                "joined_at": "2015-04-26T06:26:56.936000+00:00",
                "user": user_payload,
                "guild_id": "123123123",
            }
        )
        assert member.nickname is None
        assert member.premium_since is None
        assert member.guild_avatar_hash is None
        assert member.is_deaf is undefined.UNDEFINED
        assert member.is_mute is undefined.UNDEFINED
        assert member.is_pending is undefined.UNDEFINED

    def test_deserialize_member_with_passed_through_user_object_and_guild_id(self, entity_factory_impl):
        mock_user = user_models.UserImpl(id=snowflakes.Snowflake(1), discriminator="0", username="u", avatar_hash=None)
        member = entity_factory_impl.deserialize_member(
            {
                "nick": "foobarbaz",
                "roles": ["11111", "22222", "33333", "44444"],
                "joined_at": "2015-04-26T06:26:56.936000+00:00",
                "premium_since": "2019-05-17T06:26:56.936000+00:00",
                "deaf": False,
                "mute": True,
            },
            user=mock_user,
            guild_id=snowflakes.Snowflake(64234),
        )
        assert member.user is mock_user
        assert member.guild_id == 64234

    def test_deserialize_role_from_raw(self, entity_factory_impl, guild_role_payload):
        guild_id = snowflakes.Snowflake(76534453)
        role = entity_factory_impl.deserialize_role(_maybe_raw(guild_role_payload, True), guild_id=guild_id)

        assert role == entity_factory_impl.deserialize_role(guild_role_payload, guild_id=guild_id)
        assert type(role) is guild_models.Role
        assert role.guild_id == guild_id
        assert role.app is entity_factory_impl.app

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_roles(self, entity_factory_impl, guild_role_payload, as_raw):
        guild_id = snowflakes.Snowflake(76534453)
        roles = entity_factory_impl.deserialize_roles(_maybe_raw([guild_role_payload], as_raw), guild_id=guild_id)

        assert roles == [entity_factory_impl.deserialize_role(guild_role_payload, guild_id=guild_id)]
        assert type(roles[0]) is guild_models.Role

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_members(self, entity_factory_impl, member_payload, as_raw):
        guild_id = snowflakes.Snowflake(76534453)
        members = entity_factory_impl.deserialize_members(_maybe_raw([member_payload], as_raw), guild_id=guild_id)

        assert members == [entity_factory_impl.deserialize_member(member_payload, guild_id=guild_id)]
        assert members[0].guild_id == guild_id

    def test_deserialize_role(self, entity_factory_impl, mock_app, guild_role_payload):
        guild_role = entity_factory_impl.deserialize_role(guild_role_payload, guild_id=snowflakes.Snowflake(76534453))
        assert guild_role.app is mock_app
        assert guild_role.id == 41771983423143936
        assert guild_role.guild_id == 76534453
        assert guild_role.name == "WE DEM BOYZZ!!!!!!"
        assert guild_role.icon_hash == "abc123hash"
        assert guild_role.unicode_emoji == emoji_models.UnicodeEmoji("\N{OK HAND SIGN}")
        assert isinstance(guild_role.unicode_emoji, emoji_models.UnicodeEmoji)
        assert guild_role.color == color_models.Color(3_447_003)
        assert guild_role.colors == color_models.ColorGradient(
            primary_color=color_models.Color(3_447_003),
            secondary_color=color_models.Color(16_759_788),
            tertiary_color=color_models.Color(16_761_760),
        )
        assert guild_role.is_hoisted is True
        assert guild_role.position == 0
        assert guild_role.permissions == permission_models.Permissions(66_321_471)
        assert guild_role.is_managed is False
        assert guild_role.is_mentionable is False
        assert guild_role.bot_id == 123
        assert guild_role.integration_id == 456
        assert guild_role.is_premium_subscriber_role is True
        assert guild_role.is_guild_linked_role is True
        assert guild_role.subscription_listing_id == 9876
        assert guild_role.is_available_for_purchase is True
        assert isinstance(guild_role, guild_models.Role)

    def test_deserialize_role_with_missing_or_unset_fields(self, entity_factory_impl, guild_role_payload):
        guild_role_payload["tags"] = {}
        guild_role_payload["unicode_emoji"] = None
        del guild_role_payload["colors"]
        guild_role = entity_factory_impl.deserialize_role(guild_role_payload, guild_id=snowflakes.Snowflake(76534453))
        assert guild_role.bot_id is None
        assert guild_role.integration_id is None
        assert guild_role.is_premium_subscriber_role is False
        assert guild_role.is_guild_linked_role is False
        assert guild_role.subscription_listing_id is None
        assert guild_role.is_available_for_purchase is False
        assert guild_role.unicode_emoji is None
        assert guild_role.colors == color_models.ColorGradient(
            primary_color=color_models.Color(3_447_003), secondary_color=None, tertiary_color=None
        )

    def test_deserialize_role_with_missing_or_unset_color_fields(self, entity_factory_impl, guild_role_payload):
        guild_role_payload["colors"] = {"primary_color": 3_447_003, "secondary_color": None, "tertiary_color": None}
        guild_role = entity_factory_impl.deserialize_role(guild_role_payload, guild_id=snowflakes.Snowflake(76534453))
        assert guild_role.colors == color_models.ColorGradient(
            primary_color=color_models.Color(3_447_003), secondary_color=None, tertiary_color=None
        )

    def test_deserialize_role_with_no_tags(self, entity_factory_impl, guild_role_payload):
        del guild_role_payload["tags"]
        guild_role = entity_factory_impl.deserialize_role(guild_role_payload, guild_id=snowflakes.Snowflake(76534453))
        assert guild_role.bot_id is None
        assert guild_role.integration_id is None
        assert guild_role.is_premium_subscriber_role is False

    def test_deserialize_partial_integration(self, entity_factory_impl, partial_integration_payload):
        partial_integration = entity_factory_impl.deserialize_partial_integration(partial_integration_payload)
        assert partial_integration.id == 4949494949
        assert partial_integration.name == "Blah blah"
        assert partial_integration.type == "twitch"
        assert isinstance(partial_integration, guild_models.PartialIntegration)
        # IntegrationAccount
        assert partial_integration.account.id == "543453"
        assert partial_integration.account.name == "Blam"
        assert isinstance(partial_integration.account, guild_models.IntegrationAccount)

    def test_deserialize_partial_integration_with_null_names(self, entity_factory_impl, partial_integration_payload):
        partial_integration_payload["name"] = None
        partial_integration_payload["account"]["name"] = None

        partial_integration = entity_factory_impl.deserialize_partial_integration(partial_integration_payload)

        assert partial_integration.name is None
        assert partial_integration.account.name is None

    @pytest.fixture
    def integration_payload(self, user_payload):
        return {
            "id": "420",
            "name": "blaze it",
            "type": "youtube",
            "account": {"id": "6969", "name": "Blaze it"},
            "guild_id": "9292929292",
            "enabled": True,
            "syncing": False,
            "revoked": True,
            "role_id": "98494949",
            "enable_emoticons": False,
            "expire_behavior": 1,
            "expire_grace_period": 7,
            "user": user_payload,
            "synced_at": "2015-04-26T06:26:56.936000+00:00",
            "subscriber_count": 69,
            "application": {
                "id": "123",
                "name": "some bot",
                "icon": "123abc",
                "description": "same as desc2",
                "bot": {
                    "id": "456",
                    "username": "some rando bot",
                    "avatar": "123456avc",
                    "discriminator": "6127",
                    "bot": True,
                },
            },
        }

    def test_deserialize_integration_with_null_names(self, entity_factory_impl, integration_payload):
        integration_payload["name"] = None
        integration_payload["account"]["name"] = None

        integration = entity_factory_impl.deserialize_integration(integration_payload)

        assert integration.name is None
        assert integration.account.name is None

    def test_deserialize_integration(self, entity_factory_impl, integration_payload, user_payload):
        integration = entity_factory_impl.deserialize_integration(integration_payload)
        assert integration.id == 420
        assert integration.guild_id == 9292929292
        assert integration.name == "blaze it"
        assert integration.type == guild_models.IntegrationType.YOUTUBE
        # IntegrationAccount
        assert integration.account.id == "6969"
        assert integration.account.name == "Blaze it"
        assert isinstance(integration.account, guild_models.IntegrationAccount)

        assert integration.is_enabled is True
        assert integration.is_syncing is False
        assert integration.is_revoked is True
        assert integration.role_id == 98494949
        assert integration.is_emojis_enabled is False
        assert integration.expire_behavior == guild_models.IntegrationExpireBehaviour.KICK
        assert integration.expire_grace_period == datetime.timedelta(days=7)
        assert integration.user == entity_factory_impl.deserialize_user(user_payload)
        assert integration.last_synced_at == datetime.datetime(2015, 4, 26, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert integration.subscriber_count == 69
        # IntegrationApplication
        assert integration.application.id == 123
        assert integration.application.name == "some bot"
        assert integration.application.icon_hash == "123abc"
        assert integration.application.description == "same as desc2"
        assert integration.application.bot == entity_factory_impl.deserialize_user(
            {"id": "456", "username": "some rando bot", "avatar": "123456avc", "discriminator": "6127", "bot": True}
        )
        assert isinstance(integration, guild_models.Integration)

    def test_deserialize_guild_integration_with_null_and_unset_fields(self, entity_factory_impl):
        integration = entity_factory_impl.deserialize_integration(
            {
                "id": "420",
                "name": "blaze it",
                "type": "youtube",
                "account": {"id": "6969", "name": "Blaze it"},
                "enabled": True,
                "role_id": None,
                "synced_at": None,
            },
            guild_id=snowflakes.Snowflake(383838383883),
        )
        assert integration.guild_id == 383838383883
        assert integration.is_emojis_enabled is None
        assert integration.role_id is None
        assert integration.last_synced_at is None
        assert integration.expire_grace_period is None
        assert integration.expire_behavior is None
        assert integration.user is None
        assert integration.application is None
        assert integration.is_revoked is None
        assert integration.is_syncing is None
        assert integration.subscriber_count is None

    def test_deserialize_guild_integration_with_unset_bot(self, entity_factory_impl):
        integration = entity_factory_impl.deserialize_integration(
            {
                "id": "420",
                "guild_id": "929292929",
                "name": "blaze it",
                "type": "youtube",
                "account": {"id": "6969", "name": "Blaze it"},
                "enabled": True,
                "role_id": None,
                "synced_at": None,
                "application": {
                    "id": 123,
                    "name": "some bot",
                    "icon": "123abc",
                    "description": "same as desc2",
                    "cover_image": "SMKLdiosa89123u",
                },
            }
        )
        assert integration.application.bot is None

    @pytest.fixture
    def guild_member_ban_payload(self, user_payload):
        return {"reason": "Get nyaa'ed", "user": user_payload}

    def test_deserialize_guild_member_ban(self, entity_factory_impl, guild_member_ban_payload, user_payload):
        member_ban = entity_factory_impl.deserialize_guild_member_ban(guild_member_ban_payload)
        assert member_ban.reason == "Get nyaa'ed"
        assert member_ban.user == entity_factory_impl.deserialize_user(user_payload)
        assert isinstance(member_ban, guild_models.GuildBan)

    def test_deserialize_guild_member_ban_with_null_fields(self, entity_factory_impl, user_payload):
        assert entity_factory_impl.deserialize_guild_member_ban({"reason": None, "user": user_payload}).reason is None

    def test_deserialize_bulk_ban_response(self, entity_factory_impl):
        bulk_ban = entity_factory_impl.deserialize_bulk_ban_response(
            {"banned_users": ["123", "456"], "failed_users": ["789"]}
        )

        assert bulk_ban.banned_users == [123, 456]
        assert bulk_ban.failed_users == [789]
        assert all(isinstance(user_id, snowflakes.Snowflake) for user_id in bulk_ban.banned_users)
        assert isinstance(bulk_ban, guild_models.BulkBanResponse)

    def test_deserialize_bulk_ban_response_with_empty_fields(self, entity_factory_impl):
        bulk_ban = entity_factory_impl.deserialize_bulk_ban_response({"banned_users": [], "failed_users": []})

        assert bulk_ban.banned_users == []
        assert bulk_ban.failed_users == []

    @pytest.fixture
    def guild_preview_payload(self, known_custom_emoji_payload):
        return {
            "id": "152559372126519269",
            "name": "Isopropyl",
            "icon": "d4a983885dsaa7691ce8bcaaf945a",
            "splash": "dsa345tfcdg54b",
            "discovery_splash": "lkodwaidi09239uid",
            "emojis": [known_custom_emoji_payload],
            "features": ["DISCOVERABLE", "FORCE_RELAY"],
            "approximate_member_count": 69,
            "approximate_presence_count": 42,
            "description": "A DESCRIPTION.",
        }

    def test_deserialize_guild_preview(
        self, entity_factory_impl, mock_app, guild_preview_payload, known_custom_emoji_payload
    ):
        guild_preview = entity_factory_impl.deserialize_guild_preview(guild_preview_payload)
        assert guild_preview.app is mock_app
        assert guild_preview.id == 152559372126519269
        assert guild_preview.name == "Isopropyl"
        assert guild_preview.icon_hash == "d4a983885dsaa7691ce8bcaaf945a"
        assert guild_preview.features == [guild_models.GuildFeature.DISCOVERABLE, "FORCE_RELAY"]
        assert guild_preview.splash_hash == "dsa345tfcdg54b"
        assert guild_preview.discovery_splash_hash == "lkodwaidi09239uid"
        assert guild_preview.emojis == {
            12345: entity_factory_impl.deserialize_known_custom_emoji(
                known_custom_emoji_payload, guild_id=snowflakes.Snowflake(152559372126519269)
            )
        }
        assert guild_preview.approximate_member_count == 69
        assert guild_preview.approximate_active_member_count == 42
        assert guild_preview.description == "A DESCRIPTION."
        assert isinstance(guild_preview, guild_models.GuildPreview)

    def test_deserialize_guild_preview_with_null_fields(self, entity_factory_impl, mock_app, guild_preview_payload):
        guild_preview = entity_factory_impl.deserialize_guild_preview(
            {
                "id": "152559372126519269",
                "name": "Isopropyl",
                "icon": None,
                "splash": None,
                "discovery_splash": None,
                "emojis": [],
                "features": ["DISCOVERABLE", "FORCE_RELAY"],
                "approximate_member_count": 69,
                "approximate_presence_count": 42,
                "description": None,
            }
        )
        assert guild_preview.icon_hash is None
        assert guild_preview.splash_hash is None
        assert guild_preview.discovery_splash_hash is None
        assert guild_preview.description is None

    @pytest.fixture
    def guild_incidents_payload(self):
        return {
            "invites_disabled_until": "2023-10-01T00:00:00.000000+00:00",
            "dms_disabled_until": None,
            "dm_spam_detected_at": None,
            "raid_detected_at": None,
        }

    def test_deserialize_guild_incidents(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: traits.RESTAware,
        guild_incidents_payload: dict[str, typing.Any],
    ):
        incidents = entity_factory_impl.deserialize_guild_incidents(guild_incidents_payload)
        assert incidents.invites_disabled_until == datetime.datetime(2023, 10, 1, 0, 0, 0, 0, tzinfo=datetime.UTC)
        assert incidents.dms_disabled_until is None
        assert incidents.dm_spam_detected_at is None
        assert incidents.raid_detected_at is None

    def test__deserialize_guild_incidents_with_null_payload(
        self, entity_factory_impl: entity_factory.EntityFactoryImpl
    ):
        incidents = entity_factory_impl.deserialize_guild_incidents(None)
        assert incidents.invites_disabled_until is None
        assert incidents.dms_disabled_until is None
        assert incidents.dm_spam_detected_at is None
        assert incidents.raid_detected_at is None

    @pytest.fixture
    def rest_guild_payload(self, known_custom_emoji_payload, guild_sticker_payload, guild_role_payload):
        return {
            "afk_channel_id": "99998888777766",
            "afk_timeout": 1200,
            "application_id": "39494949",
            "approximate_member_count": 15,
            "approximate_presence_count": 7,
            "banner": "1a2b3c",
            "default_message_notifications": 1,
            "description": "This is a server I guess, its a bit crap though",
            "discovery_splash": "famfamFAMFAMfam",
            "embed_channel_id": "9439394949",
            "embed_enabled": True,
            "emojis": [known_custom_emoji_payload],
            "stickers": [guild_sticker_payload],
            "explicit_content_filter": 2,
            "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
            "incidents_data": {
                "invites_disabled_until": None,
                "dms_disabled_until": None,
                "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                "raid_detected_at": None,
            },
            "icon": "1a2b3c4d",
            "id": "265828729970753537",
            "max_members": 25000,
            "max_presences": 250,
            "max_video_channel_users": 25,
            "mfa_level": 1,
            "name": "L33t guild",
            "owner_id": "6969696",
            "preferred_locale": "en-GB",
            "premium_subscription_count": 1,
            "premium_tier": 2,
            "public_updates_channel_id": "33333333",
            "roles": [guild_role_payload],
            "rules_channel_id": "42042069",
            "splash": "0ff0ff0ff",
            "system_channel_flags": 3,
            "system_channel_id": "19216801",
            "vanity_url_code": "loool",
            "verification_level": 4,
            "widget_channel_id": "9439394949",
            "widget_enabled": True,
            "nsfw_level": 0,
        }

    def test_deserialize_rest_guild_from_raw(self, entity_factory_impl, rest_guild_payload):
        guild = entity_factory_impl.deserialize_rest_guild(_maybe_raw(rest_guild_payload, True))
        from_dict = entity_factory_impl.deserialize_rest_guild(rest_guild_payload)

        assert type(guild) is guild_models.RESTGuild
        assert msgspec.structs.asdict(guild) == msgspec.structs.asdict(from_dict)
        assert all(role.guild_id == guild.id for role in guild.roles.values())
        assert all(emoji.guild_id == guild.id for emoji in guild.emojis.values())

    def test_deserialize_rest_guild(
        self,
        entity_factory_impl,
        mock_app,
        rest_guild_payload,
        known_custom_emoji_payload,
        guild_role_payload,
        guild_sticker_payload,
    ):
        guild = entity_factory_impl.deserialize_rest_guild(rest_guild_payload)
        assert guild.app is mock_app
        assert guild.id == 265828729970753537
        assert guild.name == "L33t guild"
        assert guild.icon_hash == "1a2b3c4d"
        assert guild.features == [
            guild_models.GuildFeature.ANIMATED_ICON,
            guild_models.GuildFeature.MORE_EMOJI,
            guild_models.GuildFeature.NEWS,
            "SOME_UNDOCUMENTED_FEATURE",
        ]
        assert guild.incidents.invites_disabled_until is None
        assert guild.incidents.dms_disabled_until is None
        assert guild.incidents.dm_spam_detected_at == datetime.datetime(2015, 5, 13, 1, 1, 1, 1, tzinfo=datetime.UTC)
        assert guild.incidents.raid_detected_at is None
        assert guild.splash_hash == "0ff0ff0ff"
        assert guild.discovery_splash_hash == "famfamFAMFAMfam"
        assert guild.owner_id == 6969696
        assert guild.afk_channel_id == 99998888777766
        assert guild.afk_timeout == datetime.timedelta(seconds=1200)
        assert guild.verification_level == guild_models.GuildVerificationLevel.VERY_HIGH
        assert guild.default_message_notifications == guild_models.GuildMessageNotificationsLevel.ONLY_MENTIONS
        assert guild.explicit_content_filter == guild_models.GuildExplicitContentFilterLevel.ALL_MEMBERS
        assert guild.roles == {
            41771983423143936: entity_factory_impl.deserialize_role(
                guild_role_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild.emojis == {
            12345: entity_factory_impl.deserialize_known_custom_emoji(
                known_custom_emoji_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild.stickers == {
            749046696482439188: entity_factory_impl.deserialize_guild_sticker(guild_sticker_payload)
        }
        assert guild.mfa_level == guild_models.GuildMFALevel.ELEVATED
        assert guild.application_id == 39494949
        assert guild.widget_channel_id == 9439394949
        assert guild.is_widget_enabled is True
        assert guild.system_channel_id == 19216801
        assert guild.system_channel_flags == guild_models.GuildSystemChannelFlag(3)
        assert guild.rules_channel_id == 42042069
        assert guild.max_presences == 250
        assert guild.max_members == 25000
        assert guild.max_video_channel_users == 25
        assert guild.vanity_url_code == "loool"
        assert guild.description == "This is a server I guess, its a bit crap though"
        assert guild.banner_hash == "1a2b3c"
        assert guild.premium_tier == guild_models.GuildPremiumTier.TIER_2
        assert guild.premium_subscription_count == 1
        assert guild.preferred_locale == "en-GB"
        assert guild.preferred_locale is locales.Locale.EN_GB
        assert guild.public_updates_channel_id == 33333333
        assert guild.approximate_member_count == 15
        assert guild.approximate_active_member_count == 7
        assert guild.nsfw_level == guild_models.GuildNSFWLevel.DEFAULT

    def test_deserialize_rest_guild_with_unset_fields(self, entity_factory_impl):
        guild = entity_factory_impl.deserialize_rest_guild(
            {
                "afk_channel_id": "99998888777766",
                "afk_timeout": 1200,
                "application_id": "39494949",
                "banner": "1a2b3c",
                "default_message_notifications": 1,
                "description": "This is a server I guess, its a bit crap though",
                "discovery_splash": "famfamFAMFAMfam",
                "emojis": [],
                "stickers": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": "1a2b3c4d",
                "id": "265828729970753537",
                "mfa_level": 1,
                "nsfw_level": 0,
                "name": "L33t guild",
                "owner_id": "6969696",
                "preferred_locale": "en-GB",
                "premium_tier": 2,
                "public_updates_channel_id": "33333333",
                "roles": [],
                "rules_channel_id": "42042069",
                "splash": "0ff0ff0ff",
                "system_channel_flags": 3,
                "system_channel_id": "19216801",
                "vanity_url_code": "loool",
                "verification_level": 4,
                "max_presences": 8,
                "max_members": 9,
            }
        )
        assert guild.max_video_channel_users is None
        assert guild.premium_subscription_count is None
        assert guild.widget_channel_id is None
        assert guild.is_widget_enabled is None
        assert guild.approximate_active_member_count is None
        assert guild.approximate_member_count is None

    def test_deserialize_rest_guild_with_null_fields(self, entity_factory_impl):
        guild = entity_factory_impl.deserialize_rest_guild(
            {
                "afk_channel_id": None,
                "afk_timeout": 1200,
                "application_id": None,
                "approximate_member_count": 15,
                "approximate_presence_count": 7,
                "banner": None,
                "default_message_notifications": 1,
                "description": None,
                "discovery_splash": None,
                "embed_channel_id": None,
                "embed_enabled": True,
                "emojis": [],
                "stickers": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": None,
                "id": "265828729970753537",
                "max_members": 25000,
                "max_presences": None,
                "max_video_channel_users": 25,
                "mfa_level": 1,
                "nsfw_level": 0,
                "name": "L33t guild",
                "owner_id": "6969696",
                "preferred_locale": "en-GB",
                "premium_subscription_count": None,
                "premium_tier": 2,
                "public_updates_channel_id": None,
                "roles": [],
                "rules_channel_id": None,
                "splash": None,
                "system_channel_flags": 3,
                "system_channel_id": None,
                "vanity_url_code": None,
                "verification_level": 4,
                "voice_states": [],
                "widget_channel_id": None,
                "widget_enabled": True,
            }
        )
        assert guild.icon_hash is None
        assert guild.splash_hash is None
        assert guild.discovery_splash_hash is None
        assert guild.afk_channel_id is None
        assert guild.application_id is None
        assert guild.widget_channel_id is None
        assert guild.system_channel_id is None
        assert guild.rules_channel_id is None
        assert guild.max_presences is None
        assert guild.vanity_url_code is None
        assert guild.description is None
        assert guild.banner_hash is None
        assert guild.premium_subscription_count is None
        assert guild.public_updates_channel_id is None

    @pytest.fixture
    def gateway_guild_payload(
        self,
        guild_text_channel_payload,
        guild_voice_channel_payload,
        guild_news_channel_payload,
        known_custom_emoji_payload,
        guild_news_thread_payload,
        guild_public_thread_payload,
        guild_private_thread_payload,
        member_payload,
        member_presence_payload,
        guild_role_payload,
        voice_state_payload,
    ):
        return {
            "afk_channel_id": "99998888777766",
            "afk_timeout": 1200,
            "application_id": "39494949",
            "banner": "1a2b3c",
            "channels": [guild_text_channel_payload, guild_voice_channel_payload, guild_news_channel_payload],
            "threads": [guild_news_thread_payload, guild_public_thread_payload, guild_private_thread_payload],
            "default_message_notifications": 1,
            "description": "This is a server I guess, its a bit crap though",
            "discovery_splash": "famfamFAMFAMfam",
            "embed_channel_id": "9439394949",
            "embed_enabled": True,
            "emojis": [known_custom_emoji_payload],
            "explicit_content_filter": 2,
            "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
            "incidents_data": {
                "invites_disabled_until": None,
                "dms_disabled_until": None,
                "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                "raid_detected_at": None,
            },
            "icon": "1a2b3c4d",
            "id": "265828729970753537",
            "joined_at": "2019-05-17T06:26:56.936000+00:00",
            "large": False,
            "max_members": 25000,
            "max_presences": 250,
            "max_video_channel_users": 25,
            "member_count": 14,
            "members": [member_payload],
            "mfa_level": 1,
            "name": "L33t guild",
            "owner_id": "6969696",
            "preferred_locale": "en-GB",
            "premium_subscription_count": 1,
            "premium_tier": 2,
            "presences": [member_presence_payload],
            "public_updates_channel_id": "33333333",
            "roles": [guild_role_payload],
            "rules_channel_id": "42042069",
            "splash": "0ff0ff0ff",
            "system_channel_flags": 3,
            "system_channel_id": "19216801",
            "unavailable": False,
            "vanity_url_code": "loool",
            "verification_level": 4,
            "voice_states": [voice_state_payload],
            "widget_channel_id": "9439394949",
            "widget_enabled": True,
            "nsfw_level": 0,
        }

    def test_deserialize_gateway_guild(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: traits.RESTAware,
        gateway_guild_payload: dict[str, typing.Any],
        guild_text_channel_payload: dict[str, typing.Any],
        guild_voice_channel_payload: dict[str, typing.Any],
        guild_news_channel_payload: dict[str, typing.Any],
        guild_news_thread_payload: dict[str, typing.Any],
        guild_public_thread_payload: dict[str, typing.Any],
        guild_private_thread_payload: dict[str, typing.Any],
        known_custom_emoji_payload: dict[str, typing.Any],
        member_payload: dict[str, typing.Any],
        member_presence_payload: dict[str, typing.Any],
        guild_role_payload: dict[str, typing.Any],
        voice_state_payload: dict[str, typing.Any],
    ):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            gateway_guild_payload, user_id=snowflakes.Snowflake(43123)
        )
        guild = guild_definition.guild()
        assert guild.app is mock_app
        assert guild.id == 265828729970753537
        assert guild.name == "L33t guild"
        assert guild.icon_hash == "1a2b3c4d"
        assert guild.features == [
            guild_models.GuildFeature.ANIMATED_ICON,
            guild_models.GuildFeature.MORE_EMOJI,
            guild_models.GuildFeature.NEWS,
            "SOME_UNDOCUMENTED_FEATURE",
        ]
        assert guild.incidents.invites_disabled_until is None
        assert guild.incidents.dms_disabled_until is None
        assert guild.incidents.dm_spam_detected_at == datetime.datetime(2015, 5, 13, 1, 1, 1, 1, tzinfo=datetime.UTC)
        assert guild.incidents.raid_detected_at is None
        assert guild.splash_hash == "0ff0ff0ff"
        assert guild.discovery_splash_hash == "famfamFAMFAMfam"
        assert guild.owner_id == 6969696
        assert guild.afk_channel_id == 99998888777766
        assert guild.afk_timeout == datetime.timedelta(seconds=1200)
        assert guild.verification_level == guild_models.GuildVerificationLevel.VERY_HIGH
        assert guild.default_message_notifications == guild_models.GuildMessageNotificationsLevel.ONLY_MENTIONS
        assert guild.explicit_content_filter == guild_models.GuildExplicitContentFilterLevel.ALL_MEMBERS
        assert guild.mfa_level == guild_models.GuildMFALevel.ELEVATED
        assert guild.application_id == 39494949
        assert guild.widget_channel_id == 9439394949
        assert guild.is_widget_enabled is True
        assert guild.system_channel_id == 19216801
        assert guild.system_channel_flags == guild_models.GuildSystemChannelFlag(3)
        assert guild.rules_channel_id == 42042069
        assert guild.joined_at == datetime.datetime(2019, 5, 17, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert guild.is_large is False
        assert guild.member_count == 14
        assert guild.max_video_channel_users == 25
        assert guild.vanity_url_code == "loool"
        assert guild.description == "This is a server I guess, its a bit crap though"
        assert guild.banner_hash == "1a2b3c"
        assert guild.premium_tier == guild_models.GuildPremiumTier.TIER_2
        assert guild.premium_subscription_count == 1
        assert guild.preferred_locale == "en-GB"
        assert guild.preferred_locale is locales.Locale.EN_GB
        assert guild.public_updates_channel_id == 33333333
        assert guild.nsfw_level == guild_models.GuildNSFWLevel.DEFAULT

        assert guild_definition.roles() == {
            41771983423143936: entity_factory_impl.deserialize_role(
                guild_role_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild_definition.emojis() == {
            12345: entity_factory_impl.deserialize_known_custom_emoji(
                known_custom_emoji_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild_definition.members() == {
            115590097100865541: entity_factory_impl.deserialize_member(
                member_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild_definition.channels() == {
            123: entity_factory_impl.deserialize_guild_text_channel(
                guild_text_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
            555: entity_factory_impl.deserialize_guild_voice_channel(
                guild_voice_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
            7777: entity_factory_impl.deserialize_guild_news_channel(
                guild_news_channel_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            ),
        }
        assert guild_definition.presences() == {
            115590097100865541: entity_factory_impl.deserialize_member_presence(
                member_presence_payload, guild_id=snowflakes.Snowflake(265828729970753537)
            )
        }
        assert guild_definition.voice_states() == {
            115590097100865541: entity_factory_impl.deserialize_voice_state(
                voice_state_payload,
                guild_id=snowflakes.Snowflake(265828729970753537),
                member=entity_factory_impl.deserialize_member(
                    member_payload, guild_id=snowflakes.Snowflake(265828729970753537)
                ),
            )
        }

    def test_deserialize_gateway_guild_with_unset_fields(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "afk_channel_id": "99998888777766",
                "afk_timeout": 1200,
                "application_id": "39494949",
                "banner": "1a2b3c",
                "default_message_notifications": 1,
                "description": "This is a server I guess, its a bit crap though",
                "discovery_splash": "famfamFAMFAMfam",
                "emojis": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": "1a2b3c4d",
                "id": "265828729970753537",
                "mfa_level": 1,
                "name": "L33t guild",
                "owner_id": "6969696",
                "preferred_locale": "en-GB",
                "premium_tier": 2,
                "public_updates_channel_id": "33333333",
                "roles": [],
                "rules_channel_id": "42042069",
                "splash": "0ff0ff0ff",
                "system_channel_flags": 3,
                "system_channel_id": "19216801",
                "vanity_url_code": "loool",
                "verification_level": 4,
                "nsfw_level": 0,
            },
            user_id=65123,
        )
        guild = guild_definition.guild()
        assert guild.joined_at is None
        assert guild.is_large is None
        assert guild.max_video_channel_users is None
        assert guild.member_count is None
        assert guild.premium_subscription_count is None
        assert guild.widget_channel_id is None
        assert guild.is_widget_enabled is None

        with pytest.raises(LookupError, match=r"'channels' not in payload"):
            guild_definition.channels()
        with pytest.raises(LookupError, match=r"'members' not in payload"):
            guild_definition.members()
        with pytest.raises(LookupError, match=r"'presences' not in payload"):
            guild_definition.presences()
        with pytest.raises(LookupError, match=r"'voice_states' not in payload"):
            guild_definition.voice_states()

    def test_deserialize_gateway_guild_with_null_fields(self, entity_factory_impl):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {
                "afk_channel_id": None,
                "afk_timeout": 1200,
                "application_id": None,
                "banner": None,
                "channels": [],
                "default_message_notifications": 1,
                "description": None,
                "discovery_splash": None,
                "embed_channel_id": None,
                "embed_enabled": True,
                "emojis": [],
                "explicit_content_filter": 2,
                "features": ["ANIMATED_ICON", "MORE_EMOJI", "NEWS", "SOME_UNDOCUMENTED_FEATURE"],
                "incidents_data": {
                    "invites_disabled_until": None,
                    "dms_disabled_until": None,
                    "dm_spam_detected_at": "2015-05-13T01:01:01.000001+00:00",
                    "raid_detected_at": None,
                },
                "icon": None,
                "id": "265828729970753537",
                "joined_at": "2019-05-17T06:26:56.936000+00:00",
                "large": False,
                "max_members": 25000,
                "max_presences": None,
                "max_video_channel_users": 25,
                "member_count": 14,
                "members": [],
                "mfa_level": 1,
                "name": "L33t guild",
                "owner_id": "6969696",
                "permissions": 66_321_471,
                "preferred_locale": "en-GB",
                "premium_subscription_count": None,
                "premium_tier": 2,
                "presences": [],
                "public_updates_channel_id": None,
                "roles": [],
                "rules_channel_id": None,
                "splash": None,
                "system_channel_flags": 3,
                "system_channel_id": None,
                "unavailable": False,
                "vanity_url_code": None,
                "verification_level": 4,
                "voice_states": [],
                "widget_channel_id": None,
                "widget_enabled": True,
                "nsfw_level": 0,
            },
            user_id=1343123,
        )
        guild = guild_definition.guild()
        assert guild.icon_hash is None
        assert guild.splash_hash is None
        assert guild.discovery_splash_hash is None
        assert guild.afk_channel_id is None
        assert guild.application_id is None
        assert guild.widget_channel_id is None
        assert guild.system_channel_id is None
        assert guild.rules_channel_id is None
        assert guild.vanity_url_code is None
        assert guild.description is None
        assert guild.banner_hash is None
        assert guild.premium_subscription_count is None
        assert guild.public_updates_channel_id is None

    ######################
    # INTERACTION MODELS #
    ######################

    @pytest.fixture
    def slash_command_payload(self):
        return {
            "id": "1231231231",
            "application_id": "12354123",
            "guild_id": "49949494",
            "type": 1,
            "name": "good name",
            "description": "very good description",
            "default_member_permissions": 8,
            "dm_permission": False,
            "nsfw": True,
            "options": [
                {
                    "type": 1,
                    "name": "a dumb name",
                    "description": "42",
                    "channel_types": [0, 1, 2],
                    "required": True,
                    "min_value": 0,
                    "max_value": 10,
                    "min_length": 1,
                    "max_length": 44,
                    "autocomplete": True,
                    "options": [
                        {
                            "type": 6,
                            "name": "a name",
                            "description": "84",
                            "choices": [
                                {
                                    "name": "a choice",
                                    "name_localizations": {"en-GB": "scott", "el": "Salvador"},
                                    "value": "4 u",
                                }
                            ],
                        }
                    ],
                }
            ],
            "version": "123321123",
            "integration_types": ["0"],
            "contexts": ["0"],
        }

    def test_deserialize_slash_command(self, entity_factory_impl, mock_app, slash_command_payload):
        command = entity_factory_impl.deserialize_slash_command(payload=slash_command_payload)

        assert command.app is mock_app
        assert command.id == 1231231231
        assert command.application_id == 12354123
        assert command.guild_id == 49949494
        assert command.name == "good name"
        assert command.description == "very good description"
        assert command.default_member_permissions == permission_models.Permissions.ADMINISTRATOR
        assert command.is_nsfw is True
        assert command.version == 123321123
        assert command.integration_types == [application_models.ApplicationIntegrationType.GUILD_INSTALL]
        assert command.context_types == [application_models.ApplicationContextType.GUILD]

        # CommandOption
        assert len(command.options) == 1
        option = command.options[0]
        assert option.type is commands.OptionType.SUB_COMMAND
        assert option.name == "a dumb name"
        assert option.description == "42"
        assert option.is_required is True
        assert option.description == "42"
        assert option.choices is None
        assert option.channel_types == [
            channel_models.ChannelType.GUILD_TEXT,
            channel_models.ChannelType.DM,
            channel_models.ChannelType.GUILD_VOICE,
        ]
        assert option.min_value == 0
        assert option.max_value == 10
        assert option.min_length == 1
        assert option.max_length == 44

        assert len(option.options) == 1
        suboption = option.options[0]
        assert suboption.type is commands.OptionType.USER
        assert suboption.name == "a name"
        assert suboption.description == "84"
        assert suboption.is_required is False
        assert suboption.options is None
        assert suboption.channel_types is None

        # CommandChoice
        assert len(suboption.choices) == 1
        choice = suboption.choices[0]
        assert isinstance(choice, commands.CommandChoice)
        assert choice.name == "a choice"
        assert choice.value == "4 u"
        assert choice.name_localizations == {locales.Locale.EN_GB: "scott", locales.Locale.EL: "Salvador"}

        assert isinstance(suboption, commands.CommandOption)
        assert isinstance(option, commands.CommandOption)
        assert isinstance(command, commands.SlashCommand)

    def test_deserialize_slash_command_with_passed_through_guild_id(self, entity_factory_impl):
        payload = {
            "id": "1231231231",
            "guild_id": "987654321",
            "application_id": "12354123",
            "type": 1,
            "name": "good name",
            "description": "very good description",
            "options": [],
            "default_member_permissions": 0,
            "version": "123312",
        }

        command = entity_factory_impl.deserialize_slash_command(payload, guild_id=123123)

        assert command.guild_id == 123123

    def test_deserialize_slash_command_with_unset_values(self, entity_factory_impl, slash_command_payload):
        del slash_command_payload["options"]
        del slash_command_payload["nsfw"]
        del slash_command_payload["integration_types"]
        del slash_command_payload["contexts"]

        command = entity_factory_impl.deserialize_slash_command(slash_command_payload)

        assert command.options is None
        assert command.is_nsfw is False
        assert command.integration_types == []
        assert command.context_types == []
        assert isinstance(command, commands.SlashCommand)

    def test_deserialize_slash_command_with_null_values(self, entity_factory_impl, slash_command_payload):
        slash_command_payload["contexts"] = None

        command = entity_factory_impl.deserialize_slash_command(payload=slash_command_payload)

        assert command.context_types == []

    def test_deserialize_slash_command_standardizes_default_member_permissions(
        self, entity_factory_impl, slash_command_payload
    ):
        slash_command_payload["default_member_permissions"] = 0

        command = entity_factory_impl.deserialize_slash_command(slash_command_payload)

        assert command.default_member_permissions == permission_models.Permissions.ADMINISTRATOR

    @pytest.mark.parametrize(
        ("type_", "fn"),
        [
            (1, "deserialize_slash_command"),
            (2, "deserialize_context_menu_command"),
            (3, "deserialize_context_menu_command"),
        ],
    )
    def test_deserialize_command(self, mock_app, type_, fn):
        payload = {"type": type_}

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            assert entity_factory_impl.deserialize_command(payload, guild_id=123) is expected_fn.return_value

        expected_fn.assert_called_once_with(payload, guild_id=123)

    def test_deserialize_command_when_unknown_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_command({"type": -111})

    @pytest.fixture
    def guild_command_permissions_payload(self):
        return {
            "id": "123321",
            "application_id": "431321123",
            "guild_id": "323223322332",
            "permissions": [{"id": "22222", "type": 1, "permission": True}],
        }

    def test_deserialize_guild_command_permissions(self, entity_factory_impl, guild_command_permissions_payload):
        command = entity_factory_impl.deserialize_guild_command_permissions(guild_command_permissions_payload)

        assert command.command_id == 123321
        assert command.application_id == 431321123
        assert command.guild_id == 323223322332

        # CommandPermission
        assert len(command.permissions) == 1
        permission = command.permissions[0]
        assert permission.id == 22222
        assert permission.type is commands.CommandPermissionType.ROLE
        assert permission.has_access is True
        assert isinstance(permission, commands.CommandPermission)

    def test_serialize_command_permission(self, entity_factory_impl):
        command = commands.CommandPermission(type=commands.CommandPermissionType.ROLE, has_access=True, id=123321)

        assert entity_factory_impl.serialize_command_permission(command) == {
            "type": 1,
            "id": "123321",
            "permission": True,
        }

    @pytest.fixture
    def partial_interaction_payload(self):
        return {
            "id": "795459528803745843",
            "token": "-- token redacted --",
            "type": 1,
            "version": 1,
            "application_id": "1",
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
        }

    @pytest.fixture
    def interaction_member_payload(self, user_payload):
        return {
            "user": user_payload,
            "is_pending": False,
            "joined_at": "2020-09-27T22:58:10.282000+00:00",
            "nick": "Snab",
            "pending": False,
            "avatar": "oestrogen",
            "permissions": "17179869183",
            "premium_since": "2020-10-01T23:06:10.431000+00:00",
            "communication_disabled_until": "2021-10-18T23:06:10.431000+00:00",
            "roles": ["582345963851743243", "582689893965365248", "734164204679856290", "757331666388910181"],
        }

    def test__deserialize_interaction_member(self, entity_factory_impl, interaction_member_payload, user_payload):
        member = structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=43123123
        )
        assert member.id == 115590097100865541
        assert member.joined_at == datetime.datetime(2020, 9, 27, 22, 58, 10, 282000, tzinfo=datetime.UTC)
        assert member.nickname == "Snab"
        assert member.guild_avatar_hash == "oestrogen"
        assert member.guild_id == 43123123
        assert member.is_deaf is undefined.UNDEFINED
        assert member.is_mute is undefined.UNDEFINED
        assert member.is_pending is False
        assert member.premium_since == datetime.datetime(2020, 10, 1, 23, 6, 10, 431000, tzinfo=datetime.UTC)
        assert member.raw_communication_disabled_until == datetime.datetime(
            2021, 10, 18, 23, 6, 10, 431000, tzinfo=datetime.UTC
        )
        assert member.role_ids == [
            582345963851743243,
            582689893965365248,
            734164204679856290,
            757331666388910181,
            43123123,
        ]
        assert member.user == entity_factory_impl.deserialize_user(user_payload)
        assert member.permissions == permission_models.Permissions(17179869183)
        assert isinstance(member, base_interactions.InteractionMember)

    def test__deserialize_interaction_member_when_guild_id_already_in_roles_doesnt_duplicate(
        self, entity_factory_impl, interaction_member_payload
    ):
        interaction_member_payload["roles"] = [
            582345963851743243,
            582689893965365248,
            734164204679856290,
            757331666388910181,
            43123123,
        ]

        member = structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=43123123
        )
        assert member.role_ids == [
            582345963851743243,
            582689893965365248,
            734164204679856290,
            757331666388910181,
            43123123,
        ]

    def test__deserialize_interaction_member_with_unset_fields(self, entity_factory_impl, interaction_member_payload):
        del interaction_member_payload["premium_since"]
        del interaction_member_payload["avatar"]
        del interaction_member_payload["communication_disabled_until"]

        member = structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=43123123
        )

        assert member.guild_avatar_hash is None
        assert member.premium_since is None
        assert member.raw_communication_disabled_until is None

    def test__deserialize_resolved_option_data(
        self,
        entity_factory_impl,
        interaction_resolved_data_payload,
        attachment_payload,
        user_payload,
        guild_role_payload,
        interaction_member_payload,
        message_payload,
    ):
        resolved = entity_factory_impl._deserialize_resolved_option_data(
            interaction_resolved_data_payload, guild_id=snowflakes.Snowflake(123321)
        )

        assert len(resolved.channels) == 1
        channel = resolved.channels[695382395666300958]
        assert channel.type is channel_models.ChannelType.GUILD_TEXT
        assert channel.id == 695382395666300958
        assert channel.name == "discord-announcements"
        assert channel.permissions == permission_models.Permissions(17179869183)
        assert channel.app_permissions == permission_models.Permissions(442368)
        assert isinstance(channel, base_interactions.InteractionChannel)
        assert len(resolved.members) == 1
        member = resolved.members[115590097100865541]
        assert member == structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=123321
        )

        assert resolved.attachments == {
            690922406474154014: entity_factory_impl._deserialize_message_attachment(attachment_payload)
        }
        assert resolved.roles == {
            41771983423143936: entity_factory_impl.deserialize_role(guild_role_payload, guild_id=123321)
        }
        assert resolved.users == {115590097100865541: entity_factory_impl.deserialize_user(user_payload)}
        assert resolved.messages == {123: entity_factory_impl.deserialize_message(message_payload)}

        assert isinstance(resolved, base_interactions.ResolvedOptionData)

    def test__deserialize_interaction_channel_with_unset_fields(self, entity_factory_impl):
        channel = structs.convert(
            {"id": "695382395666300958", "name": "discord-announcements", "type": 0},
            base_interactions.InteractionChannel,
            entity_factory_impl._app,
        )

        assert channel.permissions == permission_models.Permissions.NONE
        assert channel.app_permissions is None
        assert channel.parent_id is None
        assert channel.thread_metadata is None

    def test__deserialize_resolved_option_data_with_empty_resolved_resources(self, entity_factory_impl):
        resolved = entity_factory_impl._deserialize_resolved_option_data({})

        assert resolved.attachments == {}
        assert resolved.channels == {}
        assert resolved.members == {}
        assert resolved.roles == {}
        assert resolved.users == {}
        assert resolved.messages == {}

    @pytest.fixture
    def interaction_resolved_data_payload(
        self, interaction_member_payload, attachment_payload, guild_role_payload, user_payload, message_payload
    ):
        return {
            "attachments": {"690922406474154014": attachment_payload},
            "channels": {
                "695382395666300958": {
                    "id": "695382395666300958",
                    "name": "discord-announcements",
                    "permissions": "17179869183",
                    "app_permissions": "442368",
                    "type": 0,
                }
            },
            "members": {"115590097100865541": interaction_member_payload},
            "roles": {"41771983423143936": guild_role_payload},
            "users": {"115590097100865541": user_payload},
            "messages": {"123": message_payload},
        }

    @pytest.fixture
    def command_interaction_payload(
        self, interaction_member_payload, interaction_resolved_data_payload, guild_text_channel_payload
    ):
        return {
            "id": "3490190239012093",
            "type": 2,
            "guild_id": "43123123",
            "data": {
                "id": "43123123",
                "name": "okokokok",
                "type": 1,
                "options": [
                    {
                        "name": "an option",
                        "type": 1,
                        "options": [
                            {"name": "go ice", "type": 4, "value": "42"},
                            {"name": "go fire", "type": 6, "value": 123123123},
                        ],
                    }
                ],
                "guild_id": "12345678",
                "resolved": interaction_resolved_data_payload,
            },
            "channel": guild_text_channel_payload,
            "member": interaction_member_payload,
            "token": "moe cat girls",
            "locale": "es-ES",
            "guild_locale": "en-US",
            "version": 69420,
            "application_id": "76234234",
            "app_permissions": "54123",
            "entitlements": [
                {
                    "id": "696969696969696",
                    "sku_id": "420420420420420",
                    "application_id": "123123123123123",
                    "type": 8,
                    "deleted": False,
                    "starts_at": "2022-09-14T17:00:18.704163+00:00",
                    "ends_at": "2022-10-14T17:00:18.704163+00:00",
                    "user_id": "115590097100865541",
                    "guild_id": "1015034326372454400",
                    "subscription_id": "1019653835926409216",
                }
            ],
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
            "attachment_size_limit": 12345,
        }

    def test_deserialize_command_interaction(
        self,
        entity_factory_impl,
        mock_app,
        command_interaction_payload,
        interaction_member_payload,
        interaction_resolved_data_payload,
        guild_text_channel_payload,
    ):
        interaction = entity_factory_impl.deserialize_command_interaction(command_interaction_payload)
        assert interaction.app is mock_app
        assert interaction.application_id == 76234234
        assert interaction.id == 3490190239012093
        assert interaction.type is base_interactions.InteractionType.APPLICATION_COMMAND
        assert interaction.token == "moe cat girls"
        assert interaction.version == 69420
        assert interaction.channel == structs.convert(
            guild_text_channel_payload, base_interactions.InteractionChannel, entity_factory_impl._app
        )
        assert interaction.guild_id == 43123123
        assert interaction.locale == "es-ES"
        assert interaction.locale is locales.Locale.ES_ES
        assert interaction.guild_locale == "en-US"
        assert interaction.guild_locale is locales.Locale.EN_US
        assert interaction.member == structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=43123123
        )
        assert interaction.user is interaction.member.user
        assert interaction.command_id == 43123123
        assert interaction.command_name == "okokokok"
        assert interaction.resolved == entity_factory_impl._deserialize_resolved_option_data(
            interaction_resolved_data_payload, guild_id=snowflakes.Snowflake(43123123)
        )
        assert interaction.app_permissions == 54123
        assert len(interaction.entitlements) == 1
        assert interaction.entitlements[0].id == 696969696969696
        assert interaction.registered_guild_id == 12345678
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert interaction.context == application_models.ApplicationContextType.PRIVATE_CHANNEL
        assert interaction.attachment_size_limit == 12345

        # CommandInteractionOption
        assert len(interaction.options) == 1
        option = interaction.options[0]
        assert option.name == "an option"
        assert option.value is None
        assert option.type is commands.OptionType.SUB_COMMAND
        assert len(option.options) == 2

        sub_option1 = option.options[0]
        assert sub_option1.name == "go ice"
        assert sub_option1.value == "42"
        assert sub_option1.type is commands.OptionType.INTEGER
        assert sub_option1.options is None
        assert isinstance(sub_option1, command_interactions.CommandInteractionOption)

        sub_option2 = option.options[1]
        assert sub_option2.name == "go fire"
        assert sub_option2.value == 123123123
        assert isinstance(sub_option2.value, snowflakes.Snowflake)
        assert sub_option2.type is commands.OptionType.USER
        assert sub_option2.options is None
        assert isinstance(sub_option2, command_interactions.CommandInteractionOption)
        assert isinstance(option, command_interactions.CommandInteractionOption)

        assert isinstance(interaction, command_interactions.CommandInteraction)

    @pytest.fixture
    def context_menu_command_interaction_payload(
        self, interaction_member_payload, user_payload, guild_text_channel_payload
    ):
        return {
            "id": "3490190239012093",
            "type": 4,
            "guild_id": "43123123",
            "data": {
                "id": "43123123",
                "name": "okokokok",
                "type": 2,
                "target_id": "115590097100865541",
                "resolved": {"users": {"115590097100865541": user_payload}},
                "guild_id": 12345678,
            },
            "channel": guild_text_channel_payload,
            "member": interaction_member_payload,
            "token": "moe cat girls",
            "locale": "es-ES",
            "guild_locale": "en-US",
            "version": 69420,
            "application_id": "76234234",
            "app_permissions": "54123123",
            "entitlements": [
                {
                    "id": "696969696969696",
                    "sku_id": "420420420420420",
                    "application_id": "123123123123123",
                    "type": 8,
                    "deleted": False,
                    "starts_at": "2022-09-14T17:00:18.704163+00:00",
                    "ends_at": "2022-10-14T17:00:18.704163+00:00",
                    "user_id": "115590097100865541",
                    "guild_id": "1015034326372454400",
                    "subscription_id": "1019653835926409216",
                }
            ],
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
            "attachment_size_limit": 12345,
        }

    def test_deserialize_command_interaction_with_context_menu_field(
        self, entity_factory_impl, context_menu_command_interaction_payload
    ):
        interaction = entity_factory_impl.deserialize_command_interaction(context_menu_command_interaction_payload)
        assert interaction.target_id == 115590097100865541
        assert isinstance(interaction, command_interactions.CommandInteraction)

        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert interaction.context == application_models.ApplicationContextType.PRIVATE_CHANNEL

    def test_deserialize_command_interaction_with_null_attributes(
        self, entity_factory_impl, command_interaction_payload, user_payload
    ):
        del command_interaction_payload["guild_id"]
        del command_interaction_payload["member"]
        command_interaction_payload["user"] = user_payload
        del command_interaction_payload["data"]["resolved"]
        del command_interaction_payload["data"]["options"]
        del command_interaction_payload["guild_locale"]
        del command_interaction_payload["data"]["guild_id"]

        interaction = entity_factory_impl.deserialize_command_interaction(command_interaction_payload)

        assert interaction.guild_id is None
        assert interaction.member is None
        assert interaction.user == entity_factory_impl.deserialize_user(user_payload)
        assert interaction.options == []
        assert interaction.resolved is None
        assert interaction.guild_locale is None
        assert interaction.registered_guild_id is None

    @pytest.fixture
    def autocomplete_interaction_payload(self, interaction_member_payload, guild_text_channel_payload):
        return {
            "id": "3490190239012093",
            "type": 4,
            "guild_id": "43123123",
            "member": interaction_member_payload,
            "data": {
                "id": "43123123",
                "name": "okokokok",
                "type": 1,
                "options": [
                    {
                        "name": "options",
                        "type": 1,
                        "options": [
                            {"name": "meat", "type": 6, "value": 123312, "focused": True},
                            {"name": "yeet", "type": 3, "value": "ea"},
                        ],
                    }
                ],
                "guild_id": 12345678,
            },
            "app_permissions": "5431234",
            "channel": guild_text_channel_payload,
            "token": "moe cat girls",
            "locale": "es-ES",
            "guild_locale": "en-US",
            "version": 69420,
            "application_id": "76234234",
            "entitlements": [
                {
                    "id": "696969696969696",
                    "sku_id": "420420420420420",
                    "application_id": "123123123123123",
                    "type": 8,
                    "deleted": False,
                    "starts_at": "2022-09-14T17:00:18.704163+00:00",
                    "ends_at": "2022-10-14T17:00:18.704163+00:00",
                    "user_id": "115590097100865541",
                    "guild_id": "1015034326372454400",
                    "subscription_id": "1019653835926409216",
                }
            ],
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
            "attachment_size_limit": 12345,
        }

    def test_deserialize_autocomplete_interaction(
        self,
        entity_factory_impl,
        mock_app,
        interaction_member_payload,
        autocomplete_interaction_payload,
        guild_text_channel_payload,
    ):
        interaction = entity_factory_impl.deserialize_autocomplete_interaction(autocomplete_interaction_payload)

        assert interaction.app is mock_app
        assert interaction.application_id == 76234234
        assert interaction.id == 3490190239012093
        assert interaction.type is base_interactions.InteractionType.AUTOCOMPLETE
        assert interaction.token == "moe cat girls"
        assert interaction.version == 69420
        assert interaction.channel == structs.convert(
            guild_text_channel_payload, base_interactions.InteractionChannel, entity_factory_impl._app
        )
        assert interaction.guild_id == 43123123
        assert interaction.member == structs.convert(
            interaction_member_payload, base_interactions.InteractionMember, entity_factory_impl._app, guild_id=43123123
        )
        assert interaction.user is interaction.member.user
        assert interaction.locale is locales.Locale.ES_ES
        assert interaction.guild_locale is locales.Locale.EN_US
        assert interaction.registered_guild_id == 12345678
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert interaction.context == application_models.ApplicationContextType.PRIVATE_CHANNEL
        assert interaction.attachment_size_limit == 12345

        # AutocompleteInteractionOption
        assert len(interaction.options) == 1
        option = interaction.options[0]
        assert option.name == "options"
        assert option.value is None
        assert option.type is commands.OptionType.SUB_COMMAND
        assert len(option.options) == 2

        sub_option1 = option.options[0]
        assert sub_option1.name == "meat"
        assert sub_option1.value == 123312
        assert isinstance(sub_option1.value, snowflakes.Snowflake)
        assert sub_option1.type is commands.OptionType.USER
        assert sub_option1.options is None
        assert sub_option1.is_focused is True
        assert isinstance(sub_option1, command_interactions.CommandInteractionOption)

        sub_option2 = option.options[1]
        assert sub_option2.name == "yeet"
        assert sub_option2.value == "ea"
        assert sub_option2.type is commands.OptionType.STRING
        assert sub_option2.options is None
        assert sub_option2.is_focused is False
        assert isinstance(sub_option2, command_interactions.AutocompleteInteractionOption)
        assert isinstance(option, command_interactions.AutocompleteInteractionOption)

        assert isinstance(interaction, command_interactions.AutocompleteInteraction)

    def test_deserialize_autocomplete_interaction_with_null_fields(
        self, entity_factory_impl, user_payload, autocomplete_interaction_payload
    ):
        del autocomplete_interaction_payload["guild_locale"]
        del autocomplete_interaction_payload["guild_id"]
        del autocomplete_interaction_payload["member"]
        autocomplete_interaction_payload["user"] = user_payload

        interaction = entity_factory_impl.deserialize_autocomplete_interaction(autocomplete_interaction_payload)

        assert interaction.guild_id is None
        assert interaction.member is None
        assert interaction.guild_locale is None
        assert interaction.user == entity_factory_impl.deserialize_user(user_payload)

    @pytest.mark.parametrize(
        ("type_", "fn"),
        [
            (2, "deserialize_command_interaction"),
            (3, "deserialize_component_interaction"),
            (4, "deserialize_autocomplete_interaction"),
        ],
    )
    def test_deserialize_interaction(self, mock_app, type_, fn):
        payload = {"type": type_}

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            assert entity_factory_impl.deserialize_interaction(payload) is expected_fn.return_value

        expected_fn.assert_called_once_with(payload)

    def test_deserialize_interaction_handles_unknown_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_interaction({"type": -999})

    @pytest.mark.parametrize(
        "fixture",
        [
            "command_interaction_payload",
            "autocomplete_interaction_payload",
            "component_interaction_payload",
            "modal_interaction_payload",
        ],
    )
    def test_deserialize_interaction_from_raw_matches_dict(self, entity_factory_impl, request, fixture):
        payload = request.getfixturevalue(fixture)

        from_dict = entity_factory_impl.deserialize_interaction(payload)
        from_raw = entity_factory_impl.deserialize_interaction(_maybe_raw(payload, True))

        assert _deep_fields(from_raw) == _deep_fields(from_dict)
        assert from_raw.app is from_dict.app

    def test_deserialize_interaction_from_raw_handles_unknown_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_interaction(msgspec.Raw(b'{"id": "123", "type": -999}'))

    def test_deserialize_interaction_from_raw_raises_for_invalid_known_type(self, entity_factory_impl):
        with pytest.raises(msgspec.ValidationError):
            entity_factory_impl.deserialize_interaction(msgspec.Raw(b'{"id": "123", "type": 2}'))

    def test_deserialize_interaction_callback_response(self, entity_factory_impl, message_payload):
        response = entity_factory_impl.deserialize_interaction_callback_response(
            {
                "interaction": {
                    "id": "123",
                    "type": 2,
                    "response_message_id": "456",
                    "response_message_loading": True,
                    "response_message_ephemeral": True,
                },
                "resource": {"type": 4, "message": message_payload},
            }
        )

        assert response.interaction == base_interactions.InteractionCallback(
            id=snowflakes.Snowflake(123),
            type=base_interactions.InteractionType.APPLICATION_COMMAND,
            response_message_id=snowflakes.Snowflake(456),
            response_message_loading=True,
            response_message_ephemeral=True,
        )
        assert response.interaction.activity_instance_id is undefined.UNDEFINED
        assert response.resource is not undefined.UNDEFINED
        assert response.resource.type is base_interactions.ResponseType.MESSAGE_CREATE
        assert response.resource.message == entity_factory_impl.deserialize_message(message_payload)
        assert response.resource.activity_instance is undefined.UNDEFINED

    def test_deserialize_interaction_callback_response_with_activity(self, entity_factory_impl):
        response = entity_factory_impl.deserialize_interaction_callback_response(
            {
                "interaction": {"id": "123", "type": 2, "activity_instance_id": "abc"},
                "resource": {"type": 12, "activity_instance": {"id": "abc"}},
            }
        )

        assert response.interaction.activity_instance_id == "abc"
        assert response.interaction.response_message_id is undefined.UNDEFINED
        assert response.interaction.response_message_loading is False
        assert response.resource is not undefined.UNDEFINED
        assert response.resource.activity_instance == base_interactions.InteractionCallbackActivityInstance(id="abc")
        assert response.resource.message is undefined.UNDEFINED

    def test_serialize_command_option(self, entity_factory_impl):
        option = commands.CommandOption(
            type=commands.OptionType.INTEGER,
            name="a name",
            description="go away",
            is_required=True,
            autocomplete=True,
            min_value=1.2,
            max_value=9.999,
            min_length=3,
            max_length=69,
            channel_types=[channel_models.ChannelType.GUILD_STAGE, channel_models.ChannelType.GUILD_TEXT, 100],
            choices=[
                commands.CommandChoice(
                    name="a",
                    name_localizations={locales.Locale.CS: "computers!", locales.Locale.EL: "sava"},
                    value="choice",
                )
            ],
            name_localizations={locales.Locale.TR: "b"},
            description_localizations={locales.Locale.TR: "c"},
            options=[
                commands.CommandOption(
                    type=commands.OptionType.STRING,
                    name="go home",
                    description="you're drunk",
                    is_required=False,
                    choices=[commands.CommandChoice(name="boo", value="hoo")],
                    options=None,
                    name_localizations={locales.Locale.TR: "b"},
                    description_localizations={locales.Locale.TR: "c"},
                )
            ],
        )

        result = entity_factory_impl.serialize_command_option(option)

        assert result == {
            "type": 4,
            "name": "a name",
            "description": "go away",
            "required": True,
            "channel_types": [13, 0, 100],
            "min_value": 1.2,
            "max_value": 9.999,
            "min_length": 3,
            "max_length": 69,
            "autocomplete": True,
            "choices": [
                {
                    "name": "a",
                    "name_localizations": {locales.Locale.CS: "computers!", locales.Locale.EL: "sava"},
                    "value": "choice",
                }
            ],
            "description_localizations": {"tr": "c"},
            "name_localizations": {"tr": "b"},
            "options": [
                {
                    "type": 3,
                    "description": "you're drunk",
                    "name": "go home",
                    "required": False,
                    "choices": [{"name": "boo", "name_localizations": {}, "value": "hoo"}],
                    "description_localizations": {"tr": "c"},
                    "name_localizations": {"tr": "b"},
                }
            ],
        }

    @pytest.fixture
    def context_menu_command_payload(self):
        return {
            "id": "1231231231",
            "application_id": "12354123",
            "guild_id": "49949494",
            "type": 2,
            "name": "good name",
            "default_member_permissions": 8,
            "dm_permission": False,
            "nsfw": True,
            "version": "123321123",
            "integration_types": ["0"],
            "contexts": ["0"],
        }

    def test_deserialize_context_menu_command(self, entity_factory_impl, context_menu_command_payload):
        command = entity_factory_impl.deserialize_context_menu_command(context_menu_command_payload)
        assert isinstance(command, commands.ContextMenuCommand)

        assert command.id == 1231231231
        assert command.application_id == 12354123
        assert command.guild_id == 49949494
        assert command.type == commands.CommandType.USER
        assert command.name == "good name"
        assert command.default_member_permissions == permission_models.Permissions.ADMINISTRATOR
        assert command.is_nsfw is True
        assert command.version == 123321123
        assert command.integration_types == [application_models.ApplicationIntegrationType.GUILD_INSTALL]
        assert command.context_types == [application_models.ApplicationContextType.GUILD]

    def test_deserialize_context_menu_command_with_guild_id(self, entity_factory_impl, context_menu_command_payload):
        command = entity_factory_impl.deserialize_command(context_menu_command_payload, guild_id=123)
        assert isinstance(command, commands.ContextMenuCommand)

        assert command.id == 1231231231
        assert command.application_id == 12354123
        assert command.guild_id == 123
        assert command.type == commands.CommandType.USER
        assert command.name == "good name"
        assert command.default_member_permissions == permission_models.Permissions.ADMINISTRATOR
        assert command.is_nsfw is True
        assert command.version == 123321123
        assert command.integration_types == [application_models.ApplicationIntegrationType.GUILD_INSTALL]
        assert command.context_types == [application_models.ApplicationContextType.GUILD]

    def test_deserialize_context_menu_command_with_null_values(self, entity_factory_impl, slash_command_payload):
        slash_command_payload["contexts"] = None

        command = entity_factory_impl.deserialize_slash_command(payload=slash_command_payload)

        assert command.context_types == []

    def test_deserialize_context_menu_command_with_with__unset_values(
        self, entity_factory_impl, context_menu_command_payload
    ):
        del context_menu_command_payload["dm_permission"]
        del context_menu_command_payload["nsfw"]
        del context_menu_command_payload["integration_types"]
        del context_menu_command_payload["contexts"]

        command = entity_factory_impl.deserialize_context_menu_command(context_menu_command_payload)
        assert isinstance(command, commands.ContextMenuCommand)

        assert command.is_nsfw is False
        assert command.integration_types == []
        assert command.context_types == []

    def test_deserialize_context_menu_command_default_member_permissions(
        self, entity_factory_impl, context_menu_command_payload
    ):
        context_menu_command_payload["default_member_permissions"] = 0

        command = entity_factory_impl.deserialize_context_menu_command(context_menu_command_payload)

        assert command.default_member_permissions == permission_models.Permissions.ADMINISTRATOR

    @pytest.fixture
    def component_interaction_payload(
        self, interaction_member_payload, message_payload, interaction_resolved_data_payload, guild_text_channel_payload
    ):
        return {
            "version": 1,
            "type": 3,
            "token": "unique_interaction_token",
            "message": message_payload,
            "member": interaction_member_payload,
            "id": "846462639134605312",
            "guild_id": "290926798626357999",
            "data": {
                "custom_id": "click_one",
                "component_type": 2,
                "values": ["1", "2", "67"],
                "resolved": interaction_resolved_data_payload,
            },
            "channel_id": "345626669114982999",
            "application_id": "290926444748734465",
            "locale": "es-ES",
            "guild_locale": "en-US",
            "app_permissions": "5431234",
            "channel": guild_text_channel_payload,
            "entitlements": [
                {
                    "id": "696969696969696",
                    "sku_id": "420420420420420",
                    "application_id": "123123123123123",
                    "type": 8,
                    "deleted": False,
                    "starts_at": "2022-09-14T17:00:18.704163+00:00",
                    "ends_at": "2022-10-14T17:00:18.704163+00:00",
                    "user_id": "115590097100865541",
                    "guild_id": "1015034326372454400",
                    "subscription_id": "1019653835926409216",
                }
            ],
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
            "attachment_size_limit": 12345,
        }

    def test_deserialize_component_interaction(
        self,
        entity_factory_impl,
        component_interaction_payload,
        interaction_member_payload,
        mock_app,
        message_payload,
        interaction_resolved_data_payload,
        guild_text_channel_payload,
    ):
        interaction = entity_factory_impl.deserialize_component_interaction(component_interaction_payload)

        assert interaction.app is mock_app
        assert interaction.id == 846462639134605312
        assert interaction.application_id == 290926444748734465
        assert interaction.type is base_interactions.InteractionType.MESSAGE_COMPONENT
        assert interaction.token == "unique_interaction_token"
        assert interaction.version == 1
        assert interaction.channel == structs.convert(
            guild_text_channel_payload, base_interactions.InteractionChannel, entity_factory_impl._app
        )
        assert interaction.component_type is component_models.ComponentType.BUTTON
        assert interaction.custom_id == "click_one"
        assert interaction.guild_id == 290926798626357999
        assert interaction.message == entity_factory_impl.deserialize_message(message_payload)
        assert interaction.member == structs.convert(
            interaction_member_payload,
            base_interactions.InteractionMember,
            entity_factory_impl._app,
            guild_id=290926798626357999,
        )
        assert interaction.user is interaction.member.user
        assert interaction.values == ["1", "2", "67"]
        assert interaction.locale == "es-ES"
        assert interaction.locale is locales.Locale.ES_ES
        assert interaction.guild_locale == "en-US"
        assert interaction.guild_locale is locales.Locale.EN_US
        assert interaction.app_permissions == 5431234
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert interaction.context == application_models.ApplicationContextType.PRIVATE_CHANNEL
        # ResolvedData
        assert interaction.resolved == entity_factory_impl._deserialize_resolved_option_data(
            interaction_resolved_data_payload, guild_id=snowflakes.Snowflake(290926798626357999)
        )
        assert isinstance(interaction, component_interactions.ComponentInteraction)

        assert len(interaction.entitlements) == 1
        assert interaction.entitlements[0].id == 696969696969696

        assert interaction.attachment_size_limit == 12345

    def test_deserialize_component_interaction_with_undefined_fields(
        self, entity_factory_impl, user_payload, message_payload, guild_text_channel_payload
    ):
        interaction = entity_factory_impl.deserialize_component_interaction(
            {
                "version": 1,
                "type": 3,
                "token": "unique_interaction_token",
                "message": message_payload,
                "user": user_payload,
                "channel": guild_text_channel_payload,
                "id": "846462639134605312",
                "data": {"custom_id": "click_one", "component_type": 2},
                "channel_id": "345626669114982999",
                "application_id": "290926444748734465",
                "locale": "es-ES",
                "app_permissions": "5431234",
                "entitlements": [
                    {
                        "id": "696969696969696",
                        "sku_id": "420420420420420",
                        "application_id": "123123123123123",
                        "type": 8,
                        "deleted": False,
                        "starts_at": "2022-09-14T17:00:18.704163+00:00",
                        "ends_at": "2022-10-14T17:00:18.704163+00:00",
                        "user_id": "115590097100865541",
                        "guild_id": "1015034326372454400",
                        "subscription_id": "1019653835926409216",
                    }
                ],
                "authorizing_integration_owners": {"0": "123", "1": "456"},
                "context": 0,
                "attachment_size_limit": 12345,
            }
        )

        assert interaction.guild_id is None
        assert interaction.member is None
        assert interaction.user == entity_factory_impl.deserialize_user(user_payload)
        assert interaction.values == ()
        assert interaction.guild_locale is None
        assert isinstance(interaction, component_interactions.ComponentInteraction)

    @pytest.fixture
    def modal_interaction_payload(self, interaction_member_payload, message_payload, guild_text_channel_payload):
        return {
            "version": 1,
            "type": 5,
            "token": "unique_interaction_token",
            "message": message_payload,
            "member": interaction_member_payload,
            "id": "846462639134605312",
            "guild_id": "290926798626357999",
            "data": {
                "id": 0,
                "custom_id": "modaltest",
                "components": [
                    {"type": 1, "id": 1, "components": [{"id": 2, "value": "Wumpus", "type": 4, "custom_id": "name"}]},
                    {
                        "type": 1,
                        "id": 3,
                        "components": [{"id": 4, "value": "Longer Text", "type": 4, "custom_id": "about"}],
                    },
                ],
            },
            "channel": guild_text_channel_payload,
            "application_id": "290926444748734465",
            "locale": "en-US",
            "guild_locale": "es-ES",
            "app_permissions": "5431234",
            "entitlements": [
                {
                    "id": "696969696969696",
                    "sku_id": "420420420420420",
                    "application_id": "123123123123123",
                    "type": 8,
                    "deleted": False,
                    "starts_at": "2022-09-14T17:00:18.704163+00:00",
                    "ends_at": "2022-10-14T17:00:18.704163+00:00",
                    "user_id": "115590097100865541",
                    "guild_id": "1015034326372454400",
                    "subscription_id": "1019653835926409216",
                }
            ],
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "context": 2,
            "attachment_size_limit": 12345,
        }

    def test_deserialize_modal_interaction(
        self,
        entity_factory_impl,
        mock_app,
        modal_interaction_payload,
        interaction_member_payload,
        message_payload,
        guild_text_channel_payload,
    ):
        interaction = entity_factory_impl.deserialize_modal_interaction(modal_interaction_payload)
        assert interaction.app is mock_app
        assert interaction.id == 846462639134605312
        assert interaction.application_id == 290926444748734465
        assert interaction.type is base_interactions.InteractionType.MODAL_SUBMIT
        assert interaction.token == "unique_interaction_token"
        assert interaction.version == 1
        assert interaction.channel == structs.convert(
            guild_text_channel_payload, base_interactions.InteractionChannel, entity_factory_impl._app
        )
        assert interaction.guild_id == 290926798626357999
        assert interaction.message == entity_factory_impl.deserialize_message(message_payload)
        assert interaction.member == structs.convert(
            interaction_member_payload,
            base_interactions.InteractionMember,
            entity_factory_impl._app,
            guild_id=290926798626357999,
        )
        assert interaction.user is interaction.member.user
        assert interaction.attachment_size_limit == 12345
        assert isinstance(interaction, modal_interactions.ModalInteraction)

        assert len(interaction.entitlements) == 1
        assert interaction.entitlements[0].id == 696969696969696

        short_action_row = interaction.components[0]
        assert isinstance(short_action_row, component_models.ActionRowComponent)
        short_text_input = short_action_row.components[0]
        assert isinstance(short_text_input, component_models.TextInputComponent)
        assert short_text_input.value == "Wumpus"
        assert short_text_input.type == component_models.ComponentType.TEXT_INPUT
        assert short_text_input.custom_id == "name"

    def test_deserialize_modal_interaction_with_user(
        self, entity_factory_impl, modal_interaction_payload, user_payload
    ):
        modal_interaction_payload["member"] = None
        modal_interaction_payload["user"] = user_payload

        interaction = entity_factory_impl.deserialize_modal_interaction(modal_interaction_payload)
        assert interaction.user.id == 115590097100865541
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert interaction.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert interaction.context == application_models.ApplicationContextType.PRIVATE_CHANNEL

    def test_deserialize_modal_interaction_with_unrecognized_component(
        self, entity_factory_impl, modal_interaction_payload
    ):
        modal_interaction_payload["data"]["components"] = [{"type": 0}]

        interaction = entity_factory_impl.deserialize_modal_interaction(modal_interaction_payload)
        assert len(interaction.components) == 0

    ##################
    # STICKER MODELS #
    ##################

    @pytest.fixture
    def partial_sticker_payload(self):
        return {"id": "749046696482439188", "name": "Thinking", "format_type": 3}

    @pytest.fixture
    def standard_sticker_payload(self):
        return {
            "id": "749046696482439188",
            "name": "Thinking",
            "description": "thonking",
            "format_type": 1,
            "pack_id": "123",
            "sort_value": 96,
            "tags": "thinking,thonkang",
        }

    @pytest.fixture
    def guild_sticker_payload(self, user_payload):
        return {
            "id": "749046696482439188",
            "name": "Thinking",
            "description": "thonking",
            "guild_id": "987654321",
            "format_type": 1,
            "available": True,
            "tags": "tag",
            "user": user_payload,
        }

    @pytest.fixture
    def sticker_pack_payload(self, standard_sticker_payload):
        return {
            "id": "123",
            "name": "My sticker pack",
            "description": "My sticker pack description",
            "cover_sticker_id": "456",
            "stickers": [standard_sticker_payload],
            "sku_id": "789",
            "banner_asset_id": "342123321",
        }

    def test_deserialize_partial_sticker(self, entity_factory_impl, partial_sticker_payload):
        partial_sticker = entity_factory_impl.deserialize_partial_sticker(partial_sticker_payload)

        assert partial_sticker.id == 749046696482439188
        assert partial_sticker.name == "Thinking"
        assert partial_sticker.format_type is sticker_models.StickerFormatType.LOTTIE

    def test_deserialize_standard_sticker(self, entity_factory_impl, standard_sticker_payload):
        standard_sticker = entity_factory_impl.deserialize_standard_sticker(standard_sticker_payload)

        assert standard_sticker.id == 749046696482439188
        assert standard_sticker.name == "Thinking"
        assert standard_sticker.description == "thonking"
        assert standard_sticker.format_type is sticker_models.StickerFormatType.PNG
        assert standard_sticker.pack_id == 123
        assert standard_sticker.sort_value == 96
        assert standard_sticker.tags == ["thinking", "thonkang"]

    def test_deserialize_guild_sticker(self, entity_factory_impl, guild_sticker_payload, user_payload):
        guild_sticker = entity_factory_impl.deserialize_guild_sticker(guild_sticker_payload)

        assert guild_sticker.id == 749046696482439188
        assert guild_sticker.name == "Thinking"
        assert guild_sticker.description == "thonking"
        assert guild_sticker.format_type is sticker_models.StickerFormatType.PNG
        assert guild_sticker.is_available is True
        assert guild_sticker.guild_id == 987654321
        assert guild_sticker.tag == "tag"
        assert guild_sticker.user == entity_factory_impl.deserialize_user(user_payload)

    def test_deserialize_guild_sticker_with_unset_fields(self, entity_factory_impl, guild_sticker_payload):
        del guild_sticker_payload["user"]

        guild_sticker = entity_factory_impl.deserialize_guild_sticker(guild_sticker_payload)

        assert guild_sticker.user is None

    def test_deserialize_guild_sticker_with_null_format_type(self, entity_factory_impl, guild_sticker_payload):
        guild_sticker_payload["format_type"] = None

        assert entity_factory_impl.deserialize_guild_sticker(guild_sticker_payload).format_type is None

    def test_deserialize_standard_sticker_with_null_format_type(self, entity_factory_impl, standard_sticker_payload):
        standard_sticker_payload["format_type"] = None

        assert entity_factory_impl.deserialize_standard_sticker(standard_sticker_payload).format_type is None

    def test_deserialize_sticker_pack(self, entity_factory_impl, sticker_pack_payload):
        pack = entity_factory_impl.deserialize_sticker_pack(sticker_pack_payload)

        assert pack.id == 123
        assert pack.name == "My sticker pack"
        assert pack.description == "My sticker pack description"
        assert pack.cover_sticker_id == 456
        assert pack.sku_id == 789
        assert pack.banner_asset_id == 342123321

        assert len(pack.stickers) == 1
        sticker = pack.stickers[0]
        assert sticker.id == 749046696482439188
        assert sticker.name == "Thinking"
        assert sticker.description == "thonking"
        assert sticker.format_type is sticker_models.StickerFormatType.PNG
        assert sticker.pack_id == 123
        assert sticker.sort_value == 96
        assert sticker.tags == ["thinking", "thonkang"]

    def test_deserialize_sticker_pack_with_optional_fields(self, entity_factory_impl, sticker_pack_payload):
        del sticker_pack_payload["cover_sticker_id"]
        del sticker_pack_payload["banner_asset_id"]

        pack = entity_factory_impl.deserialize_sticker_pack(sticker_pack_payload)

        assert pack.cover_sticker_id is None
        assert pack.banner_asset_id is None

    def test_deserialize_sticker_pack_with_null_description(self, entity_factory_impl, sticker_pack_payload):
        sticker_pack_payload["description"] = None

        assert entity_factory_impl.deserialize_sticker_pack(sticker_pack_payload).description is None

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_stickers(self, entity_factory_impl, guild_sticker_payload, as_raw):
        guild_definition = entity_factory_impl.deserialize_gateway_guild(
            {"id": "265828729970753537", "stickers": _maybe_raw([guild_sticker_payload], as_raw)}, user_id=123321
        )

        assert guild_definition.stickers() == {
            749046696482439188: entity_factory_impl.deserialize_guild_sticker(guild_sticker_payload)
        }

    def test_stickers_returns_cached_values(self, entity_factory_impl):
        with mock.patch.object(
            entity_factory.EntityFactoryImpl, "deserialize_guild_sticker"
        ) as mock_deserialize_guild_sticker:
            guild_definition = entity_factory_impl.deserialize_gateway_guild(
                {"id": "265828729970753537"}, user_id=123321
            )

            mock_sticker = object()
            guild_definition._stickers = {"54545454": mock_sticker}

            assert guild_definition.stickers() == {"54545454": mock_sticker}
            mock_deserialize_guild_sticker.assert_not_called()

    #################
    # INVITE MODELS #
    #################

    @pytest.fixture
    def vanity_url_payload(self):
        return {"code": "iamacode", "uses": 42}

    def test_deserialize_vanity_url(self, entity_factory_impl, mock_app, vanity_url_payload):
        vanity_url = entity_factory_impl.deserialize_vanity_url(vanity_url_payload)
        assert vanity_url.app is mock_app
        assert vanity_url.code == "iamacode"
        assert vanity_url.uses == 42
        assert isinstance(vanity_url, invite_models.VanityURL)

    def test_deserialize_vanity_url_with_null_code(self, entity_factory_impl, vanity_url_payload):
        vanity_url_payload["code"] = None

        assert entity_factory_impl.deserialize_vanity_url(vanity_url_payload).code is None

    @pytest.fixture
    def alternative_user_payload(self):
        return {"id": "1231231", "username": "soad", "discriminator": "3333", "avatar": None}

    @pytest.fixture
    def invite_role_payload(self):
        return {
            "id": "41771983423143936",
            "name": "WE DEM BOYZZ!!!!!!",
            "position": 1,
            "color": 3_447_003,
            "colors": {"primary_color": 3_447_003, "secondary_color": None, "tertiary_color": None},
            "icon": "abc123hash",
            "unicode_emoji": "\N{OK HAND SIGN}",
        }

    @pytest.fixture
    def invite_payload(
        self,
        partial_channel_payload,
        user_payload,
        alternative_user_payload,
        guild_welcome_screen_payload,
        invite_application_payload,
        invite_role_payload,
    ):
        return {
            "code": "aCode",
            "guild": {
                "id": "56188492224814744",
                "name": "Testin' Your Scene",
                "splash": "aSplashForSure",
                "banner": "aBannerForSure",
                "description": "Describe me cute kitty.",
                "icon": "bb71f469c158984e265093a81b3397fb",
                "features": ["FORCE_RELAY"],
                "verification_level": 2,
                "vanity_url_code": "I-am-very-vain",
                "welcome_screen": guild_welcome_screen_payload,
                "nsfw_level": 1,
            },
            "channel": partial_channel_payload,
            "inviter": user_payload,
            "type": 0,
            "target_type": 1,
            "target_user": alternative_user_payload,
            "target_application": invite_application_payload,
            "flags": 1,
            "roles": [invite_role_payload],
            "approximate_presence_count": 42,
            "approximate_member_count": 84,
            "expires_at": "2021-05-08T00:15:24.534000+00:00",
        }

    def test_deserialize_invite(
        self,
        entity_factory_impl,
        mock_app,
        invite_payload,
        partial_channel_payload,
        user_payload,
        guild_welcome_screen_payload,
        alternative_user_payload,
        application_payload,
    ):
        invite = entity_factory_impl.deserialize_invite(invite_payload)
        assert invite.app is mock_app
        assert invite.code == "aCode"
        # InviteGuild
        assert invite.guild.id == 56188492224814744
        assert invite.guild.name == "Testin' Your Scene"
        assert invite.guild.icon_hash == "bb71f469c158984e265093a81b3397fb"
        assert invite.guild.features == ["FORCE_RELAY"]
        assert invite.guild.splash_hash == "aSplashForSure"
        assert invite.guild.banner_hash == "aBannerForSure"
        assert invite.guild.description == "Describe me cute kitty."
        assert invite.guild.verification_level == guild_models.GuildVerificationLevel.MEDIUM
        assert invite.guild.vanity_url_code == "I-am-very-vain"
        assert invite.guild.welcome_screen == entity_factory_impl.deserialize_welcome_screen(
            guild_welcome_screen_payload
        )
        assert invite.guild.nsfw_level == guild_models.GuildNSFWLevel.EXPLICIT

        assert invite.guild_id == 56188492224814744
        assert invite.channel == entity_factory_impl.deserialize_partial_channel(partial_channel_payload)
        assert invite.channel_id == 561884984214814750
        assert invite.inviter == entity_factory_impl.deserialize_user(user_payload)
        assert invite.type is invite_models.InviteType.GUILD
        assert invite.flags == invite_models.InviteFlags.IS_GUEST_INVITE
        assert invite.guild_scheduled_event is None
        assert invite.role_ids == [41771983423143936]
        assert invite.target_type == invite_models.TargetType.STREAM
        assert invite.target_user == entity_factory_impl.deserialize_user(alternative_user_payload)
        assert invite.approximate_member_count == 84
        assert invite.approximate_active_member_count == 42
        assert invite.expires_at == datetime.datetime(2021, 5, 8, 0, 15, 24, 534000, tzinfo=datetime.UTC)
        assert isinstance(invite, invite_models.Invite)

        # InviteApplication
        application = invite.target_application
        assert application.app is mock_app
        assert application.id == 773336526917861400
        assert application.name == "Betrayal.io"
        assert application.description == "Play inside Discord with your friends!"
        assert (
            application.public_key
            == b"\x1b\xf7\x8f\xdb\xfc\xba\xbe.\x12V\xf9\xb13\x81\x89vY\x12\x03\xa2/\xeb\xab\xba_\xf8\x9f\x86\xf2G`\xff"
        )
        assert application.icon_hash == "0227b2e89ea08d666c43003fbadbc72a"
        assert application.cover_image_hash == "0227b2e89ea08d666c43003fbadbc72a (but as cover)"
        assert isinstance(application, application_models.InviteApplication)

        # InviteRole
        assert len(invite.roles) == 1
        role = invite.roles[0]
        assert role.app is mock_app
        assert role.id == 41771983423143936
        assert role.name == "WE DEM BOYZZ!!!!!!"
        assert role.position == 1
        assert role.color == color_models.Color(3_447_003)
        assert role.colors == color_models.ColorGradient(
            primary_color=color_models.Color(3_447_003), secondary_color=None, tertiary_color=None
        )
        assert role.icon_hash == "abc123hash"
        assert role.unicode_emoji == emoji_models.UnicodeEmoji("\N{OK HAND SIGN}")
        assert isinstance(role, invite_models.InviteRole)

    def test_deserialize_invite_when_friend_invite(self, entity_factory_impl, user_payload):
        invite = entity_factory_impl.deserialize_invite(
            {
                "code": "aCode",
                "inviter": user_payload,
                "channel": None,
                "type": 2,
                "uses": 0,
                "max_uses": 5,
                "max_age": 604800,
                "created_at": "2025-03-19T11:40:31.885200+00:00",
                "expires_at": "2025-03-26T11:40:31+00:00",
            }
        )

        assert invite.type is invite_models.InviteType.FRIEND
        assert invite.channel is None
        assert invite.channel_id is None
        assert invite.guild is None
        assert invite.guild_id is None

    def test_deserialize_invite_with_metadata_when_gateway_payload(self, entity_factory_impl, user_payload):
        invite = entity_factory_impl.deserialize_invite_with_metadata(
            {
                "channel_id": "43123123",
                "code": "aCode",
                "created_at": "2015-04-26T06:26:56.936000+00:00",
                "guild_id": "43123123123",
                "inviter": user_payload,
                "max_age": 456,
                "max_uses": 42,
                "role_ids": ["41771983423143936", "41771983423143937"],
                "temporary": True,
                "uses": 0,
            }
        )

        assert invite.type is invite_models.InviteType.GUILD
        assert invite.roles == []
        assert invite.role_ids == [41771983423143936, 41771983423143937]

    def test_deserialize_invite_with_guild_scheduled_event(self, entity_factory_impl, invite_payload):
        mock_scheduled_event_payload = {"id": "494949"}
        invite_payload["guild_scheduled_event"] = mock_scheduled_event_payload

        with mock.patch.object(entity_factory.EntityFactoryImpl, "deserialize_scheduled_event") as patched:
            invite = entity_factory_impl.deserialize_invite(invite_payload)

        patched.assert_called_once_with(mock_scheduled_event_payload)
        assert invite.guild_scheduled_event is patched.return_value

    def test_deserialize_invite_with_null_fields(
        self, entity_factory_impl, partial_channel_payload, invite_application_payload
    ):
        invite = entity_factory_impl.deserialize_invite(
            {
                "code": "aCode",
                "channel_id": "43123123",
                "approximate_member_count": 231,
                "approximate_presence_count": 9,
                "expires_at": None,
                "target_application": {
                    "id": "773336526917861400",
                    "name": "Betrayal.io",
                    "description": "",
                    "verify_key": "1bf78fdbfcbabe2e1256f9b133818976591203a22febabba5ff89f86f24760ff",
                },
            }
        )
        assert invite.expires_at is None
        assert invite.target_application.description is None

    def test_deserialize_invite_with_unset_fields(self, entity_factory_impl, partial_channel_payload):
        invite = entity_factory_impl.deserialize_invite(
            {
                "code": "aCode",
                "channel_id": "43123123",
                "approximate_member_count": 231,
                "approximate_presence_count": 9,
            }
        )
        assert invite.type is invite_models.InviteType.GUILD
        assert invite.flags == invite_models.InviteFlags.NONE
        assert invite.roles == []
        assert invite.role_ids == []
        assert invite.guild_scheduled_event is None
        assert invite.channel is None
        assert invite.channel_id == 43123123
        assert invite.guild is None
        assert invite.inviter is None
        assert invite.target_type is None
        assert invite.target_user is None
        assert invite.target_application is None
        assert invite.expires_at is None

    def test_deserialize_invite_with_unset_sub_fields(self, entity_factory_impl, invite_payload):
        del invite_payload["guild"]["welcome_screen"]
        invite_payload["target_application"] = {
            "id": "773336526917861400",
            "name": "Betrayal.io",
            "description": "Play inside Discord with your friends!",
            "verify_key": "1bf78fdbfcbabe2e1256f9b133818976591203a22febabba5ff89f86f24760ff",
        }

        invite = entity_factory_impl.deserialize_invite(invite_payload)

        assert invite.guild.welcome_screen is None
        assert invite.target_application.icon_hash is None
        assert invite.target_application.cover_image_hash is None

    def test_deserialize_invite_with_guild_and_channel_ids_without_objects(self, entity_factory_impl):
        invite = entity_factory_impl.deserialize_invite({"code": "aCode", "guild_id": "42", "channel_id": "202020"})
        assert invite.channel is None
        assert invite.channel_id == 202020
        assert invite.guild is None
        assert invite.guild_id == 42

    @pytest.fixture
    def invite_with_metadata_payload(
        self,
        partial_channel_payload,
        user_payload,
        alternative_user_payload,
        guild_welcome_screen_payload,
        invite_application_payload,
    ):
        return {
            "code": "aCode",
            "guild": {
                "id": "56188492224814744",
                "name": "Testin' Your Scene",
                "splash": "aSplashForSure",
                "banner": "aBannerForSure",
                "description": "Describe me cute kitty.",
                "icon": "bb71f469c158984e265093a81b3397fb",
                "features": ["FORCE_RELAY"],
                "verification_level": 2,
                "vanity_url_code": "I-am-very-vain",
                "welcome_screen": guild_welcome_screen_payload,
                "nsfw_level": 0,
            },
            "channel": partial_channel_payload,
            "inviter": user_payload,
            "target_type": 1,
            "target_user": alternative_user_payload,
            "target_application": invite_application_payload,
            "approximate_presence_count": 42,
            "approximate_member_count": 84,
            "uses": 3,
            "max_uses": 8,
            "max_age": 239349393,
            "temporary": True,
            "created_at": "2015-04-26T06:26:56.936000+00:00",
        }

    def test_deserialize_invite_with_metadata(
        self,
        entity_factory_impl,
        mock_app,
        invite_with_metadata_payload,
        partial_channel_payload,
        user_payload,
        alternative_user_payload,
        guild_welcome_screen_payload,
        invite_application_payload,
    ):
        invite_with_metadata = entity_factory_impl.deserialize_invite_with_metadata(invite_with_metadata_payload)
        assert invite_with_metadata.app is mock_app
        assert invite_with_metadata.code == "aCode"
        # InviteGuild
        assert invite_with_metadata.guild.id == 56188492224814744
        assert invite_with_metadata.guild.name == "Testin' Your Scene"
        assert invite_with_metadata.guild.icon_hash == "bb71f469c158984e265093a81b3397fb"
        assert invite_with_metadata.guild.features == ["FORCE_RELAY"]
        assert invite_with_metadata.guild.splash_hash == "aSplashForSure"
        assert invite_with_metadata.guild.banner_hash == "aBannerForSure"
        assert invite_with_metadata.guild.description == "Describe me cute kitty."
        assert invite_with_metadata.guild.verification_level == guild_models.GuildVerificationLevel.MEDIUM
        assert invite_with_metadata.guild.vanity_url_code == "I-am-very-vain"
        assert invite_with_metadata.guild.welcome_screen == entity_factory_impl.deserialize_welcome_screen(
            guild_welcome_screen_payload
        )
        assert invite_with_metadata.guild.nsfw_level == guild_models.GuildNSFWLevel.DEFAULT

        assert invite_with_metadata.channel == entity_factory_impl.deserialize_partial_channel(partial_channel_payload)
        assert invite_with_metadata.inviter == entity_factory_impl.deserialize_user(user_payload)
        assert invite_with_metadata.target_type == invite_models.TargetType.STREAM
        assert invite_with_metadata.target_user == entity_factory_impl.deserialize_user(alternative_user_payload)
        assert invite_with_metadata.approximate_member_count == 84
        assert invite_with_metadata.approximate_active_member_count == 42
        assert invite_with_metadata.uses == 3
        assert invite_with_metadata.max_uses == 8
        assert invite_with_metadata.max_age == datetime.timedelta(seconds=239349393)
        assert invite_with_metadata.is_temporary is True
        assert invite_with_metadata.created_at == datetime.datetime(2015, 4, 26, 6, 26, 56, 936000, tzinfo=datetime.UTC)
        assert invite_with_metadata.expires_at == datetime.datetime(
            2022, 11, 25, 12, 23, 29, 936000, tzinfo=datetime.UTC
        )
        assert isinstance(invite_with_metadata, invite_models.InviteWithMetadata)

        # InviteApplication
        application = invite_with_metadata.target_application
        assert application.app is mock_app
        assert application.id == 773336526917861400
        assert application.name == "Betrayal.io"
        assert application.description == "Play inside Discord with your friends!"
        assert (
            application.public_key
            == b"\x1b\xf7\x8f\xdb\xfc\xba\xbe.\x12V\xf9\xb13\x81\x89vY\x12\x03\xa2/\xeb\xab\xba_\xf8\x9f\x86\xf2G`\xff"
        )
        assert application.icon_hash == "0227b2e89ea08d666c43003fbadbc72a"
        assert application.cover_image_hash == "0227b2e89ea08d666c43003fbadbc72a (but as cover)"
        assert isinstance(application, application_models.InviteApplication)

    def test_deserialize_invite_with_metadata_with_unset_and_0_fields(
        self, entity_factory_impl, partial_channel_payload
    ):
        invite_with_metadata = entity_factory_impl.deserialize_invite_with_metadata(
            {
                "code": "aCode",
                "channel": partial_channel_payload,
                "uses": 42,
                "max_uses": 0,
                "max_age": 0,
                "temporary": True,
                "created_at": "2015-04-26T06:26:56.936000+00:00",
                "approximate_presence_count": 4,
                "approximate_member_count": 9,
            }
        )
        assert invite_with_metadata.guild is None
        assert invite_with_metadata.inviter is None
        assert invite_with_metadata.target_type is None
        assert invite_with_metadata.target_user is None
        assert invite_with_metadata.target_application is None
        assert invite_with_metadata.max_age is None
        assert invite_with_metadata.max_uses is None
        assert invite_with_metadata.expires_at is None

    def test_deserialize_invite_with_metadata_with_null_guild_fields(
        self, entity_factory_impl, invite_with_metadata_payload
    ):
        del invite_with_metadata_payload["guild"]["welcome_screen"]

        invite = entity_factory_impl.deserialize_invite_with_metadata(invite_with_metadata_payload)
        assert invite.guild.welcome_screen is None

    def test_deserialize_invite_with_null_guild_levels(self, entity_factory_impl, invite_payload):
        invite_payload["guild"]["verification_level"] = None
        invite_payload["guild"]["nsfw_level"] = None

        invite = entity_factory_impl.deserialize_invite(invite_payload)

        assert invite.guild.verification_level is None
        assert invite.guild.nsfw_level is None

    def test_max_age_when_zero(self, entity_factory_impl, invite_with_metadata_payload):
        invite_with_metadata_payload["max_age"] = 0
        assert entity_factory_impl.deserialize_invite_with_metadata(invite_with_metadata_payload).max_age is None

    ####################
    # COMPONENT MODELS #
    ####################

    @pytest.fixture
    def action_row_payload(self, button_payload):
        return {"type": 1, "id": 8394572, "components": [button_payload]}

    @pytest.fixture
    def button_payload(self, custom_emoji_payload):
        return {
            "type": 2,
            "id": 9173652,
            "label": "Click me!",
            "style": 1,
            "emoji": custom_emoji_payload,
            "custom_id": "click_one",
            "url": "okokok",
            "disabled": True,
        }

    def test__deserialize_button(self, entity_factory_impl, button_payload, custom_emoji_payload):
        button = entity_factory_impl._deserialize_button(button_payload)

        assert button.type is component_models.ComponentType.BUTTON
        assert button.id == 9173652
        assert button.style is component_models.ButtonStyle.PRIMARY
        assert button.label == "Click me!"
        assert button.emoji == entity_factory_impl.deserialize_emoji(custom_emoji_payload)
        assert button.custom_id == "click_one"
        assert button.is_disabled is True
        assert button.url == "okokok"

    def test_deserialize__deserialize_button_with_unset_fields(
        self, entity_factory_impl, button_payload, custom_emoji_payload
    ):
        button = entity_factory_impl._deserialize_button({"id": 0, "type": 2, "style": 5})

        assert button.type is component_models.ComponentType.BUTTON
        assert button.id == 0
        assert button.style is component_models.ButtonStyle.LINK
        assert button.label is None
        assert button.emoji is None
        assert button.custom_id is None
        assert button.url is None
        assert button.is_disabled is False

    @pytest.fixture
    def select_menu_payload(self, custom_emoji_payload):
        return {
            "type": 3,
            "id": 9830741,
            "custom_id": "Not an ID",
            "options": [
                {
                    "label": "Trans",
                    "value": "egg yoke",
                    "description": "queen",
                    "emoji": custom_emoji_payload,
                    "default": True,
                }
            ],
            "placeholder": "Imagine a place",
            "min_values": 69,
            "max_values": 420,
            "disabled": True,
        }

    def test__deserialize_text_select_menu(self, entity_factory_impl, select_menu_payload, custom_emoji_payload):
        menu = entity_factory_impl._deserialize_text_select_menu(select_menu_payload)

        assert menu.type is component_models.ComponentType.TEXT_SELECT_MENU
        assert menu.id == 9830741
        assert menu.custom_id == "Not an ID"

        # SelectMenuOption
        assert len(menu.options) == 1
        option = menu.options[0]
        assert option.label == "Trans"
        assert option.value == "egg yoke"
        assert option.description == "queen"
        assert option.emoji == entity_factory_impl.deserialize_emoji(custom_emoji_payload)
        assert option.is_default is True
        assert isinstance(option, component_models.SelectMenuOption)

        assert menu.placeholder == "Imagine a place"
        assert menu.min_values == 69
        assert menu.max_values == 420
        assert menu.is_disabled is True

    def test__deserialize_text_select_menu_partial(self, entity_factory_impl):
        menu = entity_factory_impl._deserialize_text_select_menu(
            {"type": 3, "id": 0, "custom_id": "Not an ID", "options": [{"label": "Trans", "value": "very trans"}]}
        )

        assert menu.id == 0

        # SelectMenuOption
        assert len(menu.options) == 1
        option = menu.options[0]
        assert option.description is None
        assert option.emoji is None
        assert option.is_default is False

        assert menu.placeholder is None
        assert menu.min_values == 1
        assert menu.max_values == 1
        assert menu.is_disabled is False

    @pytest.fixture
    def text_input_payload(self):
        return {"type": 4, "id": 3904875, "custom_id": "name", "value": "Wumpus"}

    def test__deserialize_text_input(self, entity_factory_impl, text_input_payload):
        text_input = entity_factory_impl._deserialize_text_input(text_input_payload)

        assert text_input.type == component_models.ComponentType.TEXT_INPUT
        assert text_input.id == 3904875
        assert text_input.custom_id == "name"
        assert text_input.value == "Wumpus"

        assert isinstance(text_input, component_models.TextInputComponent)

    @pytest.fixture
    def media_payload(self):
        return {
            "url": "https://com.com.com.com.com.com.com.com.com.com/",
            "proxy_url": "https://example.example.example.example.example.example.example.example.example.example/",
            "width": 9845,
            "height": 1904,
            "content_type": "ooga/booga",
            "loading_state": 2,
            "placeholder": "a thumbhash",
            "placeholder_version": 1,
            "flags": 1,
            "content_scan_metadata": {"flags": 5},
        }

    @pytest.fixture
    def text_display_payload(self):
        return {"type": 10, "id": 9840745, "content": "A text display!"}

    @pytest.fixture
    def thumbnail_payload(self, media_payload):
        return {
            "type": 11,
            "id": 9824133,
            "media": media_payload,
            "description": "A cool description.",
            "spoiler": False,
        }

    @pytest.fixture
    def section_payload(self, button_payload, text_display_payload):
        return {"type": 9, "id": 9478385, "accessory": button_payload, "components": [text_display_payload]}

    @pytest.fixture
    def media_gallery_item_payload(self, media_payload):
        return {"media": media_payload, "description": "Gallery item description?", "spoiler": True}

    @pytest.fixture
    def media_gallery_payload(self, media_gallery_item_payload):
        return {"type": 12, "id": 9267351, "items": [media_gallery_item_payload]}

    @pytest.fixture
    def separator_payload(self):
        return {"type": 14, "id": 4920478, "spacing": 1, "divider": True}

    @pytest.fixture
    def file_payload(self, media_payload):
        return {"type": 13, "id": 2407385, "file": media_payload, "spoiler": False, "name": "file.txt", "size": 1234}

    @pytest.fixture
    def container_payload(self, file_payload):
        return {"type": 17, "id": 5830957, "accent_color": 16757027, "spoiler": True, "components": [file_payload]}

    def test__deserialize_media(self, entity_factory_impl, media_payload):
        media = entity_factory_impl._deserialize_media(media_payload)

        assert media.url == "https://com.com.com.com.com.com.com.com.com.com/"
        assert (
            media.proxy_url
            == "https://example.example.example.example.example.example.example.example.example.example/"
        )
        assert media.width == 9845
        assert media.height == 1904
        assert media.content_type == "ooga/booga"
        assert media.loading_state == component_models.MediaLoadingType.LOADED_SUCCESS
        assert media.placeholder == "a thumbhash"
        assert media.placeholder_version == 1
        assert media.flags == component_models.MediaResourceFlag.IS_ANIMATED
        assert media.content_scan_flags == (
            component_models.ContentScanFlag.IS_EXPLICIT_CONTENT | component_models.ContentScanFlag.IS_SELF_HARM_CONTENT
        )

        assert isinstance(media, component_models.MediaResource)

    def test__deserialize_media_with_unset_fields(self, entity_factory_impl, media_payload):
        del media_payload["proxy_url"]
        del media_payload["placeholder"]
        del media_payload["placeholder_version"]
        del media_payload["flags"]
        del media_payload["content_scan_metadata"]
        del media_payload["width"]
        del media_payload["height"]
        del media_payload["content_type"]
        del media_payload["loading_state"]

        media = entity_factory_impl._deserialize_media(media_payload)

        assert media.proxy_url is None
        assert media.width is undefined.UNDEFINED
        assert media.height is undefined.UNDEFINED
        assert media.content_type is undefined.UNDEFINED
        assert media.loading_state is undefined.UNDEFINED
        assert media.placeholder is undefined.UNDEFINED
        assert media.placeholder_version is undefined.UNDEFINED
        assert media.flags is undefined.UNDEFINED
        assert media.content_scan_flags is undefined.UNDEFINED

        assert isinstance(media, component_models.MediaResource)

    def test__deserialize_media_with_nullable_fields(self, entity_factory_impl, media_payload):
        media_payload["width"] = None
        media_payload["height"] = None
        media_payload["content_type"] = None
        media_payload["loading_state"] = None

        media = entity_factory_impl._deserialize_media(media_payload)

        assert media.width is None
        assert media.height is None
        assert media.content_type is None
        assert media.loading_state is None

        assert isinstance(media, component_models.MediaResource)

    def test__deserialize_action_row_component(self, entity_factory_impl, action_row_payload, button_payload):
        action_row = entity_factory_impl._deserialize_action_row_component(action_row_payload)

        assert action_row.type == component_models.ComponentType.ACTION_ROW

        assert action_row.id == 8394572
        assert action_row.components == [entity_factory_impl._deserialize_button(button_payload)]

        assert isinstance(action_row, component_models.ActionRowComponent)

    def test__deserialize_action_row_component_with_unknown_component_type(
        self, entity_factory_impl, action_row_payload
    ):
        action_row_payload["components"] = [{"type": -9999}, {"type": 9999}]

        action_row = entity_factory_impl._deserialize_action_row_component(action_row_payload)

        assert action_row.components == []

    def test__deserialize_section_component(
        self, entity_factory_impl, section_payload, button_payload, text_display_payload
    ):
        section = entity_factory_impl._deserialize_section_component(section_payload)

        assert isinstance(section, component_models.SectionComponent)
        assert section.type == component_models.ComponentType.SECTION
        assert section.id == 9478385
        assert section.accessory == entity_factory_impl._deserialize_button(button_payload)
        assert section.components == [entity_factory_impl._deserialize_text_display_component(text_display_payload)]

    def test__deserialize_section_component_with_unknown_accessory_type(self, entity_factory_impl, section_payload):
        section_payload["accessory"] = {"type": 9999}
        with pytest.raises(errors.UnrecognisedEntityError, match=r"Unknown section accessory type UNKNOWN_9999"):
            entity_factory_impl._deserialize_section_component(section_payload)

    def test__deserialize_thumbnail_component(self, entity_factory_impl, thumbnail_payload, media_payload):
        thumbnail = entity_factory_impl._deserialize_thumbnail_component(thumbnail_payload)

        assert thumbnail.type == component_models.ComponentType.THUMBNAIL
        assert thumbnail.id == 9824133
        assert thumbnail.media == entity_factory_impl._deserialize_media(media_payload)
        assert thumbnail.description == "A cool description."
        assert thumbnail.is_spoiler is False

        assert isinstance(thumbnail, component_models.ThumbnailComponent)

    def test__deserialize_thumbnail_component_with_unset_fields(self, entity_factory_impl, thumbnail_payload):
        del thumbnail_payload["description"]
        del thumbnail_payload["spoiler"]

        thumbnail = entity_factory_impl._deserialize_thumbnail_component(thumbnail_payload)

        assert thumbnail.description is None
        assert thumbnail.is_spoiler is False

    def test__deserialize_text_display_component(self, entity_factory_impl, text_display_payload):
        text_display = entity_factory_impl._deserialize_text_display_component(text_display_payload)

        assert text_display.type == component_models.ComponentType.TEXT_DISPLAY
        assert text_display.id == 9840745
        assert text_display.content == "A text display!"

        assert isinstance(text_display, component_models.TextDisplayComponent)

    def test__deserialize_media_gallery_component(
        self, entity_factory_impl, media_gallery_payload, media_gallery_item_payload
    ):
        media_gallery = entity_factory_impl._deserialize_media_gallery_component(media_gallery_payload)

        assert media_gallery.type == component_models.ComponentType.MEDIA_GALLERY
        assert media_gallery.id == 9267351
        assert media_gallery.items == [entity_factory_impl._deserialize_media_gallery_item(media_gallery_item_payload)]

        assert isinstance(media_gallery, component_models.MediaGalleryComponent)

    def test__deserialize_media_gallery_item(self, entity_factory_impl, media_gallery_item_payload, media_payload):
        media_gallery_item = entity_factory_impl._deserialize_media_gallery_item(media_gallery_item_payload)

        assert media_gallery_item.media == entity_factory_impl._deserialize_media(media_payload)
        assert media_gallery_item.description == "Gallery item description?"
        assert media_gallery_item.is_spoiler is True

        assert isinstance(media_gallery_item, component_models.MediaGalleryItem)

    def test__deserialize_media_gallery_item_with_unset_fields(self, entity_factory_impl, media_gallery_item_payload):
        del media_gallery_item_payload["description"]
        del media_gallery_item_payload["spoiler"]

        media_gallery_item = entity_factory_impl._deserialize_media_gallery_item(media_gallery_item_payload)

        assert media_gallery_item.description is None
        assert media_gallery_item.is_spoiler is False

    def test__deserialize_separator_component(self, entity_factory_impl, separator_payload):
        separator = entity_factory_impl._deserialize_separator_component(separator_payload)

        assert separator.type == component_models.ComponentType.SEPARATOR
        assert separator.id == 4920478
        assert separator.spacing == component_models.SpacingType.SMALL
        assert separator.divider is True

        assert isinstance(separator, component_models.SeparatorComponent)

    def test__deserialize_separator_component_with_unset_fields(self, entity_factory_impl, separator_payload):
        del separator_payload["divider"]

        separator = entity_factory_impl._deserialize_separator_component(separator_payload)

        assert separator.divider is False

    def test__deserialize_file_component(self, entity_factory_impl, file_payload, media_payload):
        file = entity_factory_impl._deserialize_file_component(file_payload)

        assert file.type == component_models.ComponentType.FILE
        assert file.id == 2407385
        assert file.file == entity_factory_impl._deserialize_media(media_payload)
        assert file.is_spoiler is False
        assert file.name == "file.txt"
        assert file.size == 1234

        assert isinstance(file, component_models.FileComponent)

    def test__deserialize_file_component_with_unset_fields(self, entity_factory_impl, file_payload):
        del file_payload["spoiler"]
        del file_payload["name"]
        del file_payload["size"]

        file = entity_factory_impl._deserialize_file_component(file_payload)

        assert file.is_spoiler is False
        assert file.name is None
        assert file.size is None

    def test__deserialize_container_component(self, entity_factory_impl, container_payload, file_payload):
        container = entity_factory_impl._deserialize_container_component(container_payload)

        assert container.type == component_models.ComponentType.CONTAINER
        assert container.id == 5830957
        assert container.accent_color == color_models.Color.from_hex_code("FFB123")
        assert container.is_spoiler is True
        assert container.components == [entity_factory_impl._deserialize_file_component(file_payload)]

        assert isinstance(container, component_models.ContainerComponent)

    def test__deserialize_container_component_with_unset_fields(self, entity_factory_impl, container_payload):
        del container_payload["accent_color"]
        del container_payload["spoiler"]

        container = entity_factory_impl._deserialize_container_component(container_payload)

        assert container.accent_color is None
        assert container.is_spoiler is False

    def test__deserialize_container_component_with_nullable_fields(self, entity_factory_impl, container_payload):
        container_payload["accent_color"] = None

        container = entity_factory_impl._deserialize_container_component(container_payload)

        assert container.accent_color is None

    def test__deserialize_container_component_with_unknown_component_type(self, entity_factory_impl, container_payload):
        container_payload["components"] = [{"type": 9999}]

        container = entity_factory_impl._deserialize_container_component(container_payload)

        assert container.components == []

    def test__deserialize_message_components(
        self,
        entity_factory_impl,
        action_row_payload,
        text_display_payload,
        section_payload,
        media_gallery_payload,
        separator_payload,
        file_payload,
    ):
        message_components = entity_factory_impl._deserialize_top_level_components(
            [
                action_row_payload,
                text_display_payload,
                section_payload,
                media_gallery_payload,
                separator_payload,
                file_payload,
            ]
        )

        assert len(message_components) == 6

        assert message_components[0] == entity_factory_impl._deserialize_action_row_component(action_row_payload)

        assert message_components[1] == entity_factory_impl._deserialize_text_display_component(text_display_payload)

        assert message_components[2] == entity_factory_impl._deserialize_section_component(section_payload)

        assert message_components[3] == entity_factory_impl._deserialize_media_gallery_component(media_gallery_payload)

        assert message_components[4] == entity_factory_impl._deserialize_separator_component(separator_payload)

        assert message_components[5] == entity_factory_impl._deserialize_file_component(file_payload)

    def test__deserialize_message_components_handles_unknown_top_component_type(self, entity_factory_impl):
        message_components = entity_factory_impl._deserialize_top_level_components([{"type": 9999}, {"type": -9999}])

        assert len(message_components) == 0

    @staticmethod
    def _fields(obj: object) -> object:
        # Every field, unlike the equality of some components (e.g. buttons only compare their IDs).
        if isinstance(obj, msgspec.Struct):
            return (
                type(obj),
                [(name, TestEntityFactoryImpl._fields(getattr(obj, name))) for name in obj.__struct_fields__],
            )
        if isinstance(obj, list):
            return [TestEntityFactoryImpl._fields(item) for item in obj]
        return (type(obj), obj)

    @pytest.fixture
    def every_component_payload(
        self,
        button_payload,
        text_display_payload,
        thumbnail_payload,
        media_gallery_payload,
        separator_payload,
        file_payload,
    ):
        unicode_button = {**button_payload, "emoji": {"name": "🦆"}}
        option = {"label": "a", "value": "b", "emoji": {"name": "🦆"}, "default": True}
        selects = [
            {"type": 3, "id": 3, "custom_id": "text", "options": [option, {"label": "c", "value": "d"}]},
            {"type": 5, "id": 5, "custom_id": "user", "min_values": 0},
            {"type": 6, "id": 6, "custom_id": "role", "disabled": True},
            {"type": 7, "id": 7, "custom_id": "mentionable", "placeholder": "here"},
            {"type": 8, "id": 8, "custom_id": "channel", "channel_types": [0, 5]},
        ]
        rows = [{"type": 1, "id": 1, "components": [button_payload, unicode_button]}] + [
            {"type": 1, "id": 10 + i, "components": [select]} for i, select in enumerate(selects)
        ]
        sections = [
            {"type": 9, "id": 20, "accessory": button_payload, "components": [text_display_payload]},
            {"type": 9, "id": 21, "accessory": thumbnail_payload, "components": [text_display_payload]},
        ]
        bare_media = {"url": "https://example.com/a.png", "loading_state": 0}
        children = [
            *rows,
            *sections,
            text_display_payload,
            media_gallery_payload,
            {"type": 12, "id": 22, "items": [{"media": bare_media}]},
            separator_payload,
            file_payload,
        ]
        return [*children, {"type": 17, "id": 30, "accent_color": 0, "components": children}]

    def test__deserialize_top_level_components_matches_building_one_at_a_time(
        self, entity_factory_impl, every_component_payload
    ):
        # Without the one-at-a-time mapping, so falling back would drop everything.
        with mock.patch.object(entity_factory_impl, "_top_level_components_mapping", {}):
            components = entity_factory_impl._deserialize_top_level_components(every_component_payload)

        expected = [
            entity_factory_impl._top_level_components_mapping[component_models.ComponentType(payload["type"])](payload)
            for payload in every_component_payload
        ]
        assert self._fields(components) == self._fields(expected)
        assert components[-1].accent_color is None
        assert components[-4].items[0].media.loading_state is None

    def test__deserialize_top_level_components_skips_nested_unknown_components(
        self, entity_factory_impl, action_row_payload, text_display_payload
    ):
        unknown = {"type": 9999, "id": 1}
        row = {**action_row_payload, "components": [*action_row_payload["components"], unknown]}
        container = {"type": 17, "id": 2, "components": [unknown, row, text_display_payload]}

        components = entity_factory_impl._deserialize_top_level_components([unknown, row, container])

        expected_row = entity_factory_impl._deserialize_action_row_component(action_row_payload)
        assert self._fields(components) == self._fields(
            [
                expected_row,
                component_models.ContainerComponent(
                    type=component_models.ComponentType.CONTAINER,
                    id=2,
                    accent_color=None,
                    components=[
                        expected_row,
                        entity_factory_impl._deserialize_text_display_component(text_display_payload),
                    ],
                ),
            ]
        )

    def test__deserialize_top_level_components_with_unknown_section_accessory(
        self, entity_factory_impl, section_payload
    ):
        section_payload["accessory"] = {"type": 9999, "id": 1}

        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl._deserialize_top_level_components([section_payload])

    def test__deserialize_modal_components_skips_nested_unknown_components(
        self, entity_factory_impl, text_input_payload
    ):
        payloads = [
            {"type": 1, "id": 1, "components": [text_input_payload, {"type": 2, "id": 2, "style": 1}]},
            {"type": 1, "id": 3, "components": [{"type": 9999, "id": 4}]},
        ]

        modal_components = entity_factory_impl._deserialize_modal_components(payloads)

        assert self._fields(modal_components) == self._fields(
            [
                component_models.ModalActionRowComponent(
                    type=component_models.ComponentType.ACTION_ROW,
                    id=1,
                    components=[entity_factory_impl._deserialize_text_input(text_input_payload)],
                )
            ]
        )

    def test__deserialize_modal_components(self, entity_factory_impl, action_row_payload, text_input_payload):
        action_row_payload["components"] = [text_input_payload]

        modal_components = entity_factory_impl._deserialize_modal_components([action_row_payload])

        assert len(modal_components) == 1

        assert modal_components[0] == component_models.ModalActionRowComponent(
            type=component_models.ComponentType.ACTION_ROW,
            id=8394572,
            components=[entity_factory_impl._deserialize_text_input(text_input_payload)],
        )

    def test__deserialize_modal_components_handles_unknown_top_component_type(self, entity_factory_impl):
        modal_components = entity_factory_impl._deserialize_modal_components([{"type": 9999}])

        assert len(modal_components) == 0

    @pytest.mark.skip("Pending removal.")
    @pytest.mark.parametrize(
        ("type_", "fn", "mapping"),
        [
            (2, "_deserialize_button", "_message_component_type_mapping"),
            (3, "_deserialize_text_select_menu", "_message_component_type_mapping"),
            (5, "_deserialize_select_menu", "_message_component_type_mapping"),
            (6, "_deserialize_select_menu", "_message_component_type_mapping"),
            (7, "_deserialize_select_menu", "_message_component_type_mapping"),
            (8, "_deserialize_channel_select_menu", "_message_component_type_mapping"),
        ],
    )
    def test__deserialize_components(self, mock_app, type_, fn, mapping):
        component_payload = {"type": type_}
        payload = [{"type": 1, "components": [component_payload]}]

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            components = entity_factory_impl._deserialize_components(payload, getattr(entity_factory_impl, mapping))

        expected_fn.assert_called_once_with(component_payload)
        action_row = components[0]
        assert isinstance(action_row, component_models.ActionRowComponent)
        assert action_row.components[0] is expected_fn.return_value

    @pytest.mark.skip("Pending removal.")
    def test__deserialize_components_handles_unknown_top_component_type(self, entity_factory_impl):
        components = entity_factory_impl._deserialize_components(
            [
                # Unknown top-level component
                {"type": -9434994},
                {
                    # Known top-level component
                    "type": 1,
                    "components": [
                        # Unknown components
                        {"type": 1},
                        {"type": 1000000},
                    ],
                },
            ],
            {},
        )

        assert components == []

    ##################
    # MESSAGE MODELS #
    ##################

    @pytest.fixture
    def partial_application_payload(self):
        return {
            "id": "456",
            "name": "hikari",
            "description": "The best application",
            "icon": "2658b3029e775a931ffb49380073fa63",
            "cover_image": "58982a23790c4f22787b05d3be38a026",
        }

    @pytest.fixture
    def referenced_message(self, user_payload):
        return {
            "id": "12312312",
            "channel_id": "949494",
            "author": user_payload,
            "content": "OK",
            "timestamp": "2020-03-21T21:20:16.510000+00:00",
            "edited_timestamp": None,
            "tts": True,
            "mentions_everyone": False,
            "mentions": [],
            "mention_roles": [],
            "attachments": [],
            "embeds": [],
            "type": 1,
            "pinned": True,
            "flags": "222",
        }

    @pytest.fixture
    def attachment_payload(self):
        return {
            "id": "690922406474154014",
            "filename": "IMG.jpg",
            "title": "IMGA",
            "description": "description",
            "content_type": "image/png",
            "size": 660521,
            "url": "https://somewhere.com/attachments/123/456/IMG.jpg",
            "proxy_url": "https://media.somewhere.com/attachments/123/456/IMG.jpg",
            "width": 1844,
            "height": 2638,
            "ephemeral": True,
            "duration_secs": 1000.123,
            "waveform": "some encoded string",
            "placeholder": "a thumbhash",
            "placeholder_version": 1,
            "flags": 40,
        }

    @pytest.fixture
    def partial_interaction_metadata_payload(self, user_payload):
        return {
            "id": "123456",
            "type": 2,
            "user": user_payload,
            "authorizing_integration_owners": {"0": "123", "1": "456"},
            "original_response_message_id": "9564",
        }

    @pytest.fixture
    def message_payload(
        self,
        user_payload,
        member_payload,
        custom_emoji_payload,
        partial_application_payload,
        embed_payload,
        poll_payload,
        referenced_message,
        action_row_payload,
        partial_sticker_payload,
        attachment_payload,
        guild_public_thread_payload,
        partial_interaction_metadata_payload,
    ):
        member_payload = member_payload.copy()
        del member_payload["user"]

        partial_interaction_metadata_payload["target_user"] = user_payload
        partial_interaction_metadata_payload["target_message_id"] = "59332"

        return {
            "id": "123",
            "channel_id": "456",
            "channel_type": 0,
            "guild_id": "678",
            "author": user_payload,
            "actor": {"id": "7890", "username": "actor username", "avatar": "abcdef123456", "discriminator": "0"},
            "member": member_payload,
            "content": "some info",
            "timestamp": "2020-03-21T21:20:16.510000+00:00",
            "edited_timestamp": "2020-04-21T21:20:16.510000+00:00",
            "tts": True,
            "mention_everyone": True,
            "mentions": [
                {"id": "5678", "username": "uncool username", "avatar": "129387dskjafhasf", "discriminator": "4532"}
            ],
            "mention_roles": ["987"],
            "mention_channels": [{"id": "456", "guild_id": "678", "type": 1, "name": "hikari-testing"}],
            "attachments": [attachment_payload],
            "embeds": [embed_payload],
            "poll": poll_payload,
            "reactions": [
                {
                    "emoji": custom_emoji_payload,
                    "count": 100,
                    "count_details": {"burst": 25, "normal": 75},
                    "me": True,
                    "me_burst": False,
                    "burst_colors": ["#1E9AE0"],
                }
            ],
            "pinned": True,
            "webhook_id": "1234",
            "type": 0,
            "activity": {"type": 5, "party_id": "ae488379-351d-4a4f-ad32-2b9b01c91657"},
            "application": partial_application_payload,
            "message_reference": {
                "channel_id": "278325129692446722",
                "guild_id": "278325129692446720",
                "message_id": "306588351130107906",
            },
            "referenced_message": referenced_message,
            "flags": 2,
            "sticker_items": [partial_sticker_payload],
            "nonce": "171000788183678976",
            "application_id": "123123123123",
            "components": [action_row_payload, {"type": 1000000000}],
            "thread": guild_public_thread_payload,
            "interaction_metadata": partial_interaction_metadata_payload,
        }

    def test__deserialize_message_attachment(self, entity_factory_impl, attachment_payload):
        attachment = entity_factory_impl._deserialize_message_attachment(attachment_payload)

        assert attachment.id == 690922406474154014
        assert attachment.filename == "IMG.jpg"
        assert attachment.title == "IMGA"
        assert attachment.description == "description"
        assert attachment.size == 660521
        assert attachment.media_type == "image/png"
        assert attachment.url == "https://somewhere.com/attachments/123/456/IMG.jpg"
        assert attachment.proxy_url == "https://media.somewhere.com/attachments/123/456/IMG.jpg"
        assert attachment.width == 1844
        assert attachment.height == 2638
        assert attachment.is_ephemeral is True
        assert attachment.duration == 1000.123
        assert attachment.waveform == "some encoded string"
        assert attachment.placeholder == "a thumbhash"
        assert attachment.placeholder_version == 1
        assert attachment.flags == message_models.AttachmentFlag.IS_SPOILER | message_models.AttachmentFlag.IS_ANIMATED
        assert isinstance(attachment, message_models.Attachment)

    def test__deserialize_message_attachment_with_null_fields(self, entity_factory_impl, attachment_payload):
        attachment_payload["height"] = None
        attachment_payload["width"] = None

        attachment = entity_factory_impl._deserialize_message_attachment(attachment_payload)

        assert attachment.height is None
        assert attachment.width is None
        assert isinstance(attachment, message_models.Attachment)

    def test__deserialize_message_attachment_with_unset_fields(self, entity_factory_impl, attachment_payload):
        del attachment_payload["title"]
        del attachment_payload["description"]
        del attachment_payload["content_type"]
        del attachment_payload["height"]
        del attachment_payload["width"]
        del attachment_payload["ephemeral"]
        del attachment_payload["duration_secs"]
        del attachment_payload["waveform"]
        del attachment_payload["placeholder"]
        del attachment_payload["placeholder_version"]
        del attachment_payload["flags"]

        attachment = entity_factory_impl._deserialize_message_attachment(attachment_payload)

        assert attachment.title is None
        assert attachment.description is None
        assert attachment.media_type is None
        assert attachment.height is None
        assert attachment.width is None
        assert attachment.is_ephemeral is False
        assert attachment.duration is None
        assert attachment.waveform is None
        assert attachment.placeholder is None
        assert attachment.placeholder_version is None
        assert attachment.flags == message_models.AttachmentFlag.NONE

    def test__deserialize_partial_message_interaction_metadata(
        self, entity_factory_impl, partial_interaction_metadata_payload, user_payload
    ):
        partial_message_interaction_metadata = entity_factory_impl._deserialize_interaction_metadata(
            partial_interaction_metadata_payload
        )

        assert partial_message_interaction_metadata.interaction_id == snowflakes.Snowflake(123456)
        assert partial_message_interaction_metadata.type == base_interactions.InteractionType.APPLICATION_COMMAND
        assert partial_message_interaction_metadata.user == entity_factory_impl.deserialize_user(user_payload)
        assert partial_message_interaction_metadata.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert partial_message_interaction_metadata.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert partial_message_interaction_metadata.original_response_message_id == snowflakes.Snowflake(9564)
        assert isinstance(partial_message_interaction_metadata, base_interactions.PartialInteractionMetadata)

    def test__deserialize_command_interaction_metadata(
        self, entity_factory_impl, partial_interaction_metadata_payload, user_payload
    ):
        partial_interaction_metadata_payload["target_user"] = user_payload
        partial_interaction_metadata_payload["target_message_id"] = "59332"
        partial_interaction_metadata_payload["interacted_message_id"] = "684831"

        command_interaction_metadata = entity_factory_impl._deserialize_interaction_metadata(
            partial_interaction_metadata_payload
        )

        assert isinstance(command_interaction_metadata, command_interactions.CommandInteractionMetadata)
        assert command_interaction_metadata.target_user == entity_factory_impl.deserialize_user(user_payload)
        assert command_interaction_metadata.target_message_id == snowflakes.Snowflake(59332)

    def test__deserialize_message_component_interaction_metadata(
        self, entity_factory_impl, partial_interaction_metadata_payload
    ):
        partial_interaction_metadata_payload["type"] = 3
        partial_interaction_metadata_payload["interacted_message_id"] = "684831"

        message_component_interaction_metadata = entity_factory_impl._deserialize_interaction_metadata(
            partial_interaction_metadata_payload
        )

        assert isinstance(message_component_interaction_metadata, component_interactions.ComponentInteractionMetadata)
        assert message_component_interaction_metadata.interacted_message_id == snowflakes.Snowflake(684831)

    def test__deserialize_modal_interaction_metadata_with_commmand_interaction(
        self, entity_factory_impl, partial_interaction_metadata_payload, user_payload
    ):
        component_interaction_metadata_payload = dict(partial_interaction_metadata_payload)
        component_interaction_metadata_payload["target_user"] = user_payload
        component_interaction_metadata_payload["target_message_id"] = "59332"

        partial_interaction_metadata_payload["type"] = 5
        partial_interaction_metadata_payload["triggering_interaction_metadata"] = component_interaction_metadata_payload

        modal_interaction_metadata = entity_factory_impl._deserialize_interaction_metadata(
            partial_interaction_metadata_payload
        )

        assert isinstance(modal_interaction_metadata, modal_interactions.ModalInteractionMetadata)
        assert isinstance(
            modal_interaction_metadata.triggering_interaction_metadata, command_interactions.CommandInteractionMetadata
        )
        assert (
            modal_interaction_metadata.triggering_interaction_metadata.target_user
            == entity_factory_impl.deserialize_user(user_payload)
        )
        assert modal_interaction_metadata.triggering_interaction_metadata.target_message_id == snowflakes.Snowflake(
            59332
        )

    def test__deserialize_modal_interaction_metadata_with_component_interaction(
        self, entity_factory_impl, partial_interaction_metadata_payload
    ):
        command_interaction_metadata_payload = dict(partial_interaction_metadata_payload)
        command_interaction_metadata_payload["type"] = 3
        command_interaction_metadata_payload["interacted_message_id"] = "684831"
        partial_interaction_metadata_payload["type"] = 5
        partial_interaction_metadata_payload["triggering_interaction_metadata"] = command_interaction_metadata_payload

        modal_interaction_metadata = entity_factory_impl._deserialize_interaction_metadata(
            partial_interaction_metadata_payload
        )

        assert isinstance(
            modal_interaction_metadata.triggering_interaction_metadata,
            component_interactions.ComponentInteractionMetadata,
        )
        assert modal_interaction_metadata.triggering_interaction_metadata.interacted_message_id == snowflakes.Snowflake(
            684831
        )
        assert isinstance(modal_interaction_metadata, modal_interactions.ModalInteractionMetadata)

    def test_deserialize_partial_message(
        self,
        entity_factory_impl,
        mock_app,
        message_payload,
        user_payload,
        member_payload,
        partial_application_payload,
        custom_emoji_payload,
        embed_payload,
        poll_payload,
        referenced_message,
        action_row_payload,
        attachment_payload,
    ):
        partial_message = entity_factory_impl.deserialize_partial_message(message_payload)

        assert partial_message.app is mock_app
        assert partial_message.id == 123
        assert partial_message.channel_id == 456
        assert partial_message.guild_id == 678
        assert partial_message.author == entity_factory_impl.deserialize_user(user_payload)
        assert partial_message.actor == entity_factory_impl.deserialize_user(message_payload["actor"])
        assert partial_message.member == entity_factory_impl.deserialize_member(
            member_payload, user=partial_message.author, guild_id=snowflakes.Snowflake(678)
        )
        assert partial_message.content == "some info"
        assert partial_message.timestamp == datetime.datetime(2020, 3, 21, 21, 20, 16, 510000, tzinfo=datetime.UTC)
        assert partial_message.edited_timestamp == datetime.datetime(
            2020, 4, 21, 21, 20, 16, 510000, tzinfo=datetime.UTC
        )
        assert partial_message.is_tts is True
        assert partial_message.mentions_everyone is True
        assert partial_message.user_mentions_ids == [5678]
        assert partial_message.role_mention_ids == [987]
        assert partial_message.channel_mention_ids == [456]
        assert partial_message.attachments == [entity_factory_impl._deserialize_message_attachment(attachment_payload)]

        expected_embed = entity_factory_impl.deserialize_embed(embed_payload)
        assert partial_message.embeds == [expected_embed]
        # Reaction
        reaction = partial_message.reactions[0]
        assert reaction.count == 100
        assert reaction.count_details == message_models.ReactionCountDetails(burst=25, normal=75)
        assert reaction.is_me is True
        assert reaction.is_me_burst is False
        assert reaction.burst_colors == [color_models.Color(0x1E9AE0)]
        expected_emoji = entity_factory_impl.deserialize_emoji(custom_emoji_payload)
        assert reaction.emoji == expected_emoji
        assert isinstance(reaction, message_models.Reaction)

        assert partial_message.is_pinned is True
        assert partial_message.webhook_id == 1234
        assert partial_message.type == message_models.MessageType.DEFAULT

        # Activity
        assert partial_message.activity.type == message_models.MessageActivityType.JOIN_REQUEST
        assert partial_message.activity.party_id == "ae488379-351d-4a4f-ad32-2b9b01c91657"
        assert isinstance(partial_message.activity, message_models.MessageActivity)

        # Message Activity
        assert partial_message.application.id == 456
        assert partial_message.application.name == "hikari"
        assert partial_message.application.description == "The best application"
        assert partial_message.application.icon_hash == "2658b3029e775a931ffb49380073fa63"
        assert partial_message.application.cover_image_hash == "58982a23790c4f22787b05d3be38a026"
        assert isinstance(partial_message.application, message_models.MessageApplication)
        # MessageReference
        assert partial_message.message_reference.app is mock_app
        assert partial_message.message_reference.id == 306588351130107906
        assert partial_message.message_reference.channel_id == 278325129692446722
        assert partial_message.message_reference.guild_id == 278325129692446720
        assert isinstance(partial_message.message_reference, message_models.MessageReference)

        assert partial_message.referenced_message == entity_factory_impl.deserialize_message(referenced_message)
        assert partial_message.flags == message_models.MessageFlag.IS_CROSSPOST

        # Sticker
        assert len(partial_message.stickers) == 1
        sticker = partial_message.stickers[0]
        assert sticker.id == 749046696482439188
        assert sticker.name == "Thinking"
        assert sticker.format_type is sticker_models.StickerFormatType.LOTTIE
        assert isinstance(sticker, sticker_models.PartialSticker)

        assert partial_message.nonce == "171000788183678976"
        assert partial_message.application_id == 123123123123

        # Component
        assert partial_message.components == entity_factory_impl._deserialize_top_level_components([action_row_payload])

        # InteractionMetadata
        assert partial_message.interaction_metadata.interaction_id == snowflakes.Snowflake(123456)
        assert partial_message.interaction_metadata.type == base_interactions.InteractionType.APPLICATION_COMMAND
        assert partial_message.interaction_metadata.user == entity_factory_impl.deserialize_user(user_payload)
        assert partial_message.interaction_metadata.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.GUILD_INSTALL
        ] == snowflakes.Snowflake(123)
        assert partial_message.interaction_metadata.authorizing_integration_owners[
            application_models.ApplicationIntegrationType.USER_INSTALL
        ] == snowflakes.Snowflake(456)
        assert partial_message.interaction_metadata.original_response_message_id == snowflakes.Snowflake(9564)
        assert partial_message.interaction_metadata.target_user == entity_factory_impl.deserialize_user(user_payload)
        assert partial_message.interaction_metadata.target_message_id == snowflakes.Snowflake(59332)
        assert isinstance(partial_message.interaction_metadata, command_interactions.CommandInteractionMetadata)

        # Poll
        assert partial_message.poll == entity_factory_impl.deserialize_poll(poll_payload)

    def test_deserialize_partial_message_with_snapshot(self, entity_factory_impl, message_payload):
        del message_payload["message_reference"]
        del message_payload["referenced_message"]

        message_payload["message_snapshots"] = [
            {
                "message": {
                    "type": message_models.MessageType.DEFAULT,
                    "content": "let there be light",
                    "flags": message_models.MessageFlag.HAS_THREAD,
                }
            }
        ]

        partial_message = entity_factory_impl.deserialize_partial_message(message_payload)
        assert (snapshot := partial_message.message_snapshots[0]).content == "let there be light"
        assert snapshot.flags == message_models.MessageFlag.HAS_THREAD
        assert snapshot.type == message_models.MessageType.DEFAULT

    def test_deserialize_partial_message_with_partial_fields(self, entity_factory_impl, message_payload):
        message_payload["content"] = ""
        message_payload["actor"] = None
        message_payload["edited_timestamp"] = None
        message_payload["application"]["icon"] = None
        message_payload["referenced_message"] = None
        del message_payload["member"]
        del message_payload["message_reference"]["message_id"]
        del message_payload["message_reference"]["guild_id"]
        del message_payload["application"]["cover_image"]
        del message_payload["interaction_metadata"]

        partial_message = entity_factory_impl.deserialize_partial_message(message_payload)

        assert partial_message.content is None
        assert partial_message.actor is None
        assert partial_message.edited_timestamp is None
        assert partial_message.guild_id is not None
        assert partial_message.member is undefined.UNDEFINED
        assert partial_message.application.icon_hash is None
        assert partial_message.application.cover_image_hash is None
        assert partial_message.message_reference.id is None
        assert partial_message.message_reference.guild_id is None
        assert partial_message.referenced_message is None
        assert partial_message.interaction_metadata is None

    def test_deserialize_partial_message_with_unset_fields(self, entity_factory_impl, mock_app):
        partial_message = entity_factory_impl.deserialize_partial_message({"id": 123, "channel_id": 456})

        assert partial_message.app is mock_app
        assert partial_message.id == 123
        assert partial_message.channel_id == 456
        assert partial_message.guild_id is None
        assert partial_message.author is undefined.UNDEFINED
        assert partial_message.actor is undefined.UNDEFINED
        assert partial_message.member is None
        assert partial_message.content is undefined.UNDEFINED
        assert partial_message.timestamp is undefined.UNDEFINED
        assert partial_message.edited_timestamp is undefined.UNDEFINED
        assert partial_message.is_tts is undefined.UNDEFINED
        assert partial_message.mentions_everyone is undefined.UNDEFINED
        assert partial_message.user_mentions_ids is undefined.UNDEFINED
        assert partial_message.role_mention_ids is undefined.UNDEFINED
        assert partial_message.channel_mention_ids is undefined.UNDEFINED
        assert partial_message.attachments is undefined.UNDEFINED
        assert partial_message.embeds is undefined.UNDEFINED
        assert partial_message.poll is undefined.UNDEFINED
        assert partial_message.reactions is undefined.UNDEFINED
        assert partial_message.is_pinned is undefined.UNDEFINED
        assert partial_message.webhook_id is undefined.UNDEFINED
        assert partial_message.type is undefined.UNDEFINED
        assert partial_message.activity is undefined.UNDEFINED
        assert partial_message.application is undefined.UNDEFINED
        assert partial_message.message_reference is undefined.UNDEFINED
        assert partial_message.referenced_message is undefined.UNDEFINED
        assert partial_message.flags is undefined.UNDEFINED
        assert partial_message.stickers is undefined.UNDEFINED
        assert partial_message.nonce is undefined.UNDEFINED
        assert partial_message.application_id is undefined.UNDEFINED
        assert partial_message.components is undefined.UNDEFINED

    def test_deserialize_partial_message_with_guild_id_but_no_author(self, entity_factory_impl):
        partial_message = entity_factory_impl.deserialize_partial_message(
            {"id": 123, "channel_id": 456, "guild_id": 987}
        )

        assert partial_message.member is None

    def test_deserialize_partial_message_deserializes_old_stickers_field(self, entity_factory_impl, message_payload):
        message_payload["stickers"] = message_payload["sticker_items"]
        del message_payload["sticker_items"]

        partial_message = entity_factory_impl.deserialize_partial_message(message_payload)

        assert len(partial_message.stickers) == 1
        sticker = partial_message.stickers[0]
        assert sticker.id == 749046696482439188
        assert sticker.name == "Thinking"
        assert sticker.format_type is sticker_models.StickerFormatType.LOTTIE
        assert isinstance(sticker, sticker_models.PartialSticker)

    def test_deserialize_message_snapshot(
        self,
        entity_factory_impl,
        embed_payload,
        attachment_payload,
        user_payload,
        custom_emoji_payload,
        action_row_payload,
    ):
        payload = {
            "message": {
                "type": message_models.MessageType.DEFAULT,
                "content": "test content",
                "embeds": [embed_payload],
                "attachments": [attachment_payload],
                "timestamp": "2025-06-03T05:12:59.510000+00:00",
                "edited_timestamp": "2025-06-03T05:14:06.510000+00:00",
                "flags": message_models.MessageFlag.HAS_SNAPSHOT,
                "stickers": [
                    {"id": "469", "name": "Dance_dance", "format_type": sticker_models.StickerFormatType.APNG}
                ],
                "mentions": [user_payload],
                "mention_roles": ["333333"],
                "components": [action_row_payload],
            }
        }
        message_snapshot: message_models.MessageSnapshot = entity_factory_impl.deserialize_message_snapshot(payload)
        assert message_snapshot.type == message_models.MessageType.DEFAULT
        assert message_snapshot.content == "test content"
        assert message_snapshot.embeds == [entity_factory_impl.deserialize_embed(embed_payload)]
        assert message_snapshot.attachments == [entity_factory_impl._deserialize_message_attachment(attachment_payload)]
        assert message_snapshot.flags == message_models.MessageFlag.HAS_SNAPSHOT
        assert message_snapshot.stickers[0].id == 469
        assert list(message_snapshot.user_mentions.keys())[0] == entity_factory_impl.deserialize_user(user_payload).id
        assert message_snapshot.user_mentions_ids == [entity_factory_impl.deserialize_user(user_payload).id]
        assert message_snapshot.role_mention_ids == [snowflakes.Snowflake("333333")]
        assert message_snapshot.components == entity_factory_impl._deserialize_top_level_components(
            [action_row_payload]
        )
        assert message_snapshot.timestamp == datetime.datetime(2025, 6, 3, 5, 12, 59, 510000, tzinfo=datetime.UTC)
        assert message_snapshot.edited_timestamp == datetime.datetime(2025, 6, 3, 5, 14, 6, 510000, tzinfo=datetime.UTC)

    def test_deserialize_message_snapshot_sticker_items_field(
        self,
        entity_factory_impl,
        embed_payload,
        attachment_payload,
        user_payload,
        custom_emoji_payload,
        action_row_payload,
    ):
        payload = {
            "message": {
                "type": message_models.MessageType.DEFAULT,
                "content": "test content",
                "embeds": [embed_payload],
                "attachments": [attachment_payload],
                "timestamp": "2025-06-03T05:12:59.510000+00:00",
                "edited_timestamp": "2025-06-03T05:14:06.510000+00:00",
                "flags": message_models.MessageFlag.HAS_SNAPSHOT,
                "sticker_items": [
                    {"id": "469", "name": "Dance_dance", "format_type": sticker_models.StickerFormatType.APNG}
                ],
                "mentions": [user_payload],
                "mention_roles": ["333333"],
                "components": [action_row_payload],
            }
        }
        message_snapshot: message_models.MessageSnapshot = entity_factory_impl.deserialize_message_snapshot(payload)
        assert message_snapshot.stickers[0].id == 469

    def test_deserialize_message_snapshot_no_edit(
        self,
        entity_factory_impl,
        embed_payload,
        attachment_payload,
        user_payload,
        custom_emoji_payload,
        action_row_payload,
    ):
        payload = {
            "message": {
                "type": message_models.MessageType.DEFAULT,
                "content": "test content",
                "embeds": [embed_payload],
                "attachments": [attachment_payload],
                "timestamp": "2025-06-03T05:12:59.510000+00:00",
                "edited_timestamp": None,
                "flags": message_models.MessageFlag.HAS_SNAPSHOT,
                "stickers": [
                    {"id": "469", "name": "Dance_dance", "format_type": sticker_models.StickerFormatType.APNG}
                ],
                "mentions": [user_payload],
                "mention_roles": ["333333"],
                "components": [action_row_payload],
            }
        }
        message_snapshot: message_models.MessageSnapshot = entity_factory_impl.deserialize_message_snapshot(payload)
        assert message_snapshot.edited_timestamp == None

    def test_deserialize_message_snapshot_all_unset(
        self,
        entity_factory_impl,
        embed_payload,
        attachment_payload,
        user_payload,
        custom_emoji_payload,
        action_row_payload,
    ):
        payload = {"message": {"type": 0}}
        message_snapshot = entity_factory_impl.deserialize_message_snapshot(payload)
        assert undefined.all_undefined(message_snapshot.flags, message_snapshot.timestamp)
        assert message_snapshot.content is None
        assert message_snapshot.embeds == []
        assert message_snapshot.attachments == []
        assert message_snapshot.stickers == []
        assert message_snapshot.user_mentions == {}
        assert message_snapshot.user_mentions_ids == []
        assert message_snapshot.role_mention_ids == []
        assert message_snapshot.components == []
        assert message_snapshot.edited_timestamp is None

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_messages(self, entity_factory_impl, message_payload, as_raw):
        messages = entity_factory_impl.deserialize_messages(_maybe_raw([message_payload, message_payload], as_raw))

        expected = entity_factory_impl.deserialize_message(message_payload)
        assert [msgspec.structs.asdict(message) for message in messages] == [msgspec.structs.asdict(expected)] * 2
        assert all(type(message) is message_models.Message for message in messages)

    def test_deserialize_message(
        self,
        entity_factory_impl,
        mock_app,
        message_payload,
        user_payload,
        member_payload,
        custom_emoji_payload,
        embed_payload,
        referenced_message,
        action_row_payload,
        poll_payload,
    ):
        message = entity_factory_impl.deserialize_message(message_payload)

        assert message.app is mock_app
        assert message.id == 123
        assert message.channel_id == 456
        assert message.channel_type is channel_models.ChannelType.GUILD_TEXT
        assert message.guild_id == 678
        assert message.author == entity_factory_impl.deserialize_user(user_payload)
        assert message.actor == entity_factory_impl.deserialize_user(message_payload["actor"])
        assert message.member == entity_factory_impl.deserialize_member(
            member_payload, user=message.author, guild_id=snowflakes.Snowflake(678)
        )
        assert message.content == "some info"
        assert message.timestamp == datetime.datetime(2020, 3, 21, 21, 20, 16, 510000, tzinfo=datetime.UTC)
        assert message.edited_timestamp == datetime.datetime(2020, 4, 21, 21, 20, 16, 510000, tzinfo=datetime.UTC)
        assert message.is_tts is True
        assert message.mentions_everyone is True
        assert message.user_mentions_ids == [5678]
        assert message.role_mention_ids == [987]
        assert message.channel_mention_ids == [456]

        # Attachment
        assert len(message.attachments) == 1
        attachment = message.attachments[0]
        assert attachment.id == 690922406474154014
        assert attachment.filename == "IMG.jpg"
        assert attachment.title == "IMGA"
        assert attachment.description == "description"
        assert attachment.size == 660521
        assert attachment.url == "https://somewhere.com/attachments/123/456/IMG.jpg"
        assert attachment.proxy_url == "https://media.somewhere.com/attachments/123/456/IMG.jpg"
        assert attachment.width == 1844
        assert attachment.height == 2638
        assert attachment.is_ephemeral is True
        assert isinstance(attachment, message_models.Attachment)

        expected_embed = entity_factory_impl.deserialize_embed(embed_payload)
        assert message.embeds == [expected_embed]

        assert message.poll == entity_factory_impl.deserialize_poll(poll_payload)

        # Reaction
        reaction = message.reactions[0]
        assert reaction.count == 100
        assert reaction.count_details == message_models.ReactionCountDetails(burst=25, normal=75)
        assert reaction.is_me is True
        assert reaction.is_me_burst is False
        assert reaction.burst_colors == [color_models.Color(0x1E9AE0)]
        expected_emoji = entity_factory_impl.deserialize_emoji(custom_emoji_payload)
        assert reaction.emoji == expected_emoji
        assert isinstance(reaction, message_models.Reaction)

        assert message.is_pinned is True
        assert message.webhook_id == 1234
        assert message.type == message_models.MessageType.DEFAULT

        # Activity
        assert message.activity.type == message_models.MessageActivityType.JOIN_REQUEST
        assert message.activity.party_id == "ae488379-351d-4a4f-ad32-2b9b01c91657"
        assert isinstance(message.activity, message_models.MessageActivity)

        # MessageApplication
        assert message.application.id == 456
        assert message.application.name == "hikari"
        assert message.application.description == "The best application"
        assert message.application.icon_hash == "2658b3029e775a931ffb49380073fa63"
        assert message.application.cover_image_hash == "58982a23790c4f22787b05d3be38a026"
        assert isinstance(message.application, message_models.MessageApplication)

        # MessageReference
        assert message.message_reference.app is mock_app
        assert message.message_reference.id == 306588351130107906
        assert message.message_reference.channel_id == 278325129692446722
        assert message.message_reference.guild_id == 278325129692446720
        assert isinstance(message.message_reference, message_models.MessageReference)

        assert message.referenced_message == entity_factory_impl.deserialize_partial_message(referenced_message)
        assert message.flags == message_models.MessageFlag.IS_CROSSPOST

        # Sticker
        assert len(message.stickers) == 1
        sticker = message.stickers[0]
        assert sticker.id == 749046696482439188
        assert sticker.name == "Thinking"
        assert sticker.format_type is sticker_models.StickerFormatType.LOTTIE
        assert isinstance(sticker, sticker_models.PartialSticker)

        assert message.nonce == "171000788183678976"
        assert message.application_id == 123123123123

        # Component
        assert message.components == entity_factory_impl._deserialize_top_level_components([action_row_payload])

        # Thread
        assert isinstance(message.thread, channel_models.GuildPublicThread)
        assert message.thread.id == 947643783913308301
        assert message.thread.guild_id == 574921006817476608
        assert message.thread.parent_id == 744183190998089820
        assert message.thread.owner_id == 115590097100865541
        assert message.thread.type is channel_models.ChannelType.GUILD_PUBLIC_THREAD
        assert message.thread.flags == channel_models.ChannelFlag.PINNED
        assert message.thread.name == "e"

    def test_deserialize_message_with_snapshot(self, entity_factory_impl, message_payload):
        del message_payload["message_reference"]
        del message_payload["referenced_message"]

        message_payload["message_snapshots"] = [
            {
                "message": {
                    "type": message_models.MessageType.DEFAULT,
                    "content": "let there be light",
                    "flags": message_models.MessageFlag.HAS_THREAD,
                }
            }
        ]

        message = entity_factory_impl.deserialize_message(message_payload)
        assert (snapshot := message.message_snapshots[0]).content == "let there be light"
        assert snapshot.flags == message_models.MessageFlag.HAS_THREAD
        assert snapshot.type == message_models.MessageType.DEFAULT

    def test_deserialize_message_with_unset_sub_fields(self, entity_factory_impl, message_payload):
        del message_payload["actor"]
        del message_payload["application"]["cover_image"]
        del message_payload["activity"]["party_id"]
        del message_payload["message_reference"]["message_id"]
        del message_payload["message_reference"]["guild_id"]
        del message_payload["mention_channels"]
        del message_payload["thread"]
        del message_payload["poll"]
        del message_payload["reactions"][0]["count_details"]
        del message_payload["reactions"][0]["me_burst"]
        del message_payload["reactions"][0]["burst_colors"]

        message = entity_factory_impl.deserialize_message(message_payload)

        assert message.actor is None
        assert message.channel_mentions == {}

        # Reaction
        reaction = message.reactions[0]
        assert reaction.count_details == message_models.ReactionCountDetails(burst=0, normal=100)
        assert reaction.is_me_burst is False
        assert reaction.burst_colors == []

        # Activity
        assert message.activity.party_id is None
        assert isinstance(message.activity, message_models.MessageActivity)

        # MessageApplication
        assert message.application.cover_image_hash is None
        assert isinstance(message.application, message_models.MessageApplication)

        # MessageReference
        assert message.message_reference.id is None
        assert message.message_reference.guild_id is None
        assert isinstance(message.message_reference, message_models.MessageReference)

        # Thread
        assert message.thread is None

        # Poll
        message.poll is None

    def test_deserialize_message_with_null_sub_fields(self, entity_factory_impl, message_payload):
        message_payload["actor"] = None
        message_payload["application"]["icon"] = None
        message = entity_factory_impl.deserialize_message(message_payload)

        assert message.actor is None

        # MessageApplication
        assert message.application.icon_hash is None
        assert isinstance(message.application, message_models.MessageApplication)

    def test_deserialize_message_with_null_and_unset_fields(self, entity_factory_impl, mock_app, user_payload):
        message_payload = {
            "id": "123",
            "channel_id": "456",
            "author": user_payload,
            "content": "",
            "timestamp": "2020-03-21T21:20:16.510000+00:00",
            "edited_timestamp": None,
            "tts": True,
            "mention_everyone": True,
            "mentions": [],
            "mention_roles": [],
            "attachments": [],
            "embeds": [],
            "pinned": True,
            "flags": "2222",
            "type": 0,
        }

        message = entity_factory_impl.deserialize_message(message_payload)
        assert message.app is mock_app
        assert message.content is None
        assert message.channel_type is None
        assert message.guild_id is None
        assert message.actor is None
        assert message.member is None
        assert message.edited_timestamp is None
        assert message.mentions_everyone is True
        assert message.user_mentions_ids == []
        assert message.role_mention_ids == []
        assert message.channel_mention_ids == []
        assert message.attachments == []
        assert message.embeds == []
        assert message.poll is None
        assert message.reactions == []
        assert message.webhook_id is None
        assert message.activity is None
        assert message.application is None
        assert message.message_reference is None
        assert message.referenced_message is None
        assert message.stickers == []
        assert message.nonce is None
        assert message.application_id is None
        assert message.components == []

    def test_deserialize_message_with_other_unset_fields(self, entity_factory_impl, message_payload):
        message_payload["application"]["icon"] = None
        message_payload["referenced_message"] = None
        del message_payload["member"]
        del message_payload["application"]["cover_image"]

        message = entity_factory_impl.deserialize_message(message_payload)
        assert message.application.cover_image_hash is None
        assert message.application.icon_hash is None
        assert message.referenced_message is None
        assert message.member is None

    def test_deserialize_message_deserializes_old_stickers_field(self, entity_factory_impl, message_payload):
        message_payload["stickers"] = message_payload["sticker_items"]
        del message_payload["sticker_items"]

        message = entity_factory_impl.deserialize_message(message_payload)

        assert len(message.stickers) == 1
        sticker = message.stickers[0]
        assert sticker.id == 749046696482439188
        assert sticker.name == "Thinking"
        assert sticker.format_type is sticker_models.StickerFormatType.LOTTIE
        assert isinstance(sticker, sticker_models.PartialSticker)

    @pytest.mark.parametrize("legacy_stickers", [False, True])
    def test_deserialize_message_from_raw_matches_dict(self, entity_factory_impl, message_payload, legacy_stickers):
        if legacy_stickers:
            message_payload["stickers"] = message_payload.pop("sticker_items")
        message_payload["message_snapshots"] = [{"message": {"type": 0, "content": "", "stickers": []}}]

        from_dict = entity_factory_impl.deserialize_message(message_payload)
        from_raw = entity_factory_impl.deserialize_message(_maybe_raw(message_payload, True))

        assert _deep_fields(from_raw) == _deep_fields(from_dict)
        assert from_raw.app is from_dict.app

    @pytest.mark.parametrize("legacy_stickers", [False, True])
    def test_deserialize_partial_message_from_raw_matches_dict(
        self, entity_factory_impl, message_payload, legacy_stickers
    ):
        if legacy_stickers:
            message_payload["stickers"] = message_payload.pop("sticker_items")

        from_dict = entity_factory_impl.deserialize_partial_message(message_payload)
        from_raw = entity_factory_impl.deserialize_partial_message(_maybe_raw(message_payload, True))

        assert _deep_fields(from_raw) == _deep_fields(from_dict)

    def test_deserialize_partial_message_from_raw_with_unset_fields(self, entity_factory_impl):
        payload = {
            "id": "123",
            "channel_id": "456",
            "guild_id": "789",
            "author": {"id": "1", "username": "x", "discriminator": "0", "avatar": None},
        }

        from_dict = entity_factory_impl.deserialize_partial_message(payload)
        from_raw = entity_factory_impl.deserialize_partial_message(_maybe_raw(payload, True))

        assert _deep_fields(from_raw) == _deep_fields(from_dict)
        assert from_raw.member is undefined.UNDEFINED
        assert from_raw.stickers is undefined.UNDEFINED
        assert from_raw.user_mentions is undefined.UNDEFINED

    def test_deserialize_message_search_result(
        self, entity_factory_impl, message_payload, guild_public_thread_payload, thread_member_payload
    ):
        payload = {
            "doing_deep_historical_index": True,
            "documents_indexed": 100,
            "total_results": 2,
            "messages": [[message_payload]],
            "threads": [guild_public_thread_payload],
            "members": [thread_member_payload],
        }

        result = entity_factory_impl.deserialize_message_search_result(payload)

        assert result.doing_deep_historical_index is True
        assert result.documents_indexed == 100
        assert result.total_results == 2
        assert result.messages == [entity_factory_impl.deserialize_message(message_payload)]
        assert result.threads == [entity_factory_impl.deserialize_guild_thread(guild_public_thread_payload)]
        assert result.members == [entity_factory_impl.deserialize_thread_member(thread_member_payload)]
        assert isinstance(result, message_models.MessageSearchResult)

    def test_deserialize_message_search_result_skips_unknown_thread_type(
        self, entity_factory_impl, guild_public_thread_payload
    ):
        payload = {
            "doing_deep_historical_index": False,
            "total_results": 0,
            "messages": [],
            "threads": [{"type": -99999}, guild_public_thread_payload],
        }

        result = entity_factory_impl.deserialize_message_search_result(payload)

        assert result.threads == [entity_factory_impl.deserialize_guild_thread(guild_public_thread_payload)]

    def test_deserialize_message_search_result_without_optional_fields(self, entity_factory_impl):
        payload = {"doing_deep_historical_index": False, "total_results": 0, "messages": []}

        result = entity_factory_impl.deserialize_message_search_result(payload)

        assert result.doing_deep_historical_index is False
        assert result.documents_indexed is None
        assert result.messages == []
        assert result.threads == []
        assert result.members == []

    ###################
    # PRESENCE MODELS #
    ###################

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_member_presence(
        self, entity_factory_impl, mock_app, member_presence_payload, custom_emoji_payload, user_payload, as_raw
    ):
        presence = entity_factory_impl.deserialize_member_presence(_maybe_raw(member_presence_payload, as_raw))
        assert presence.app is mock_app
        assert presence.user_id == 115590097100865541
        assert presence.guild_id == 44004040
        assert presence.visible_status == presence_models.Status.DO_NOT_DISTURB
        # PresenceActivity
        assert len(presence.activities) == 1
        activity = presence.activities[0]
        assert activity.name == "an activity"
        assert activity.type == presence_models.ActivityType.STREAMING
        assert activity.url == "https://69.420.owouwunyaa"
        assert activity.created_at == datetime.datetime(2020, 3, 23, 20, 53, 12, 798000, tzinfo=datetime.UTC)
        # ActivityTimestamps
        assert activity.timestamps.start == datetime.datetime(2020, 3, 23, 20, 53, 12, 798000, tzinfo=datetime.UTC)
        assert activity.timestamps.end == datetime.datetime(2033, 5, 18, 3, 29, 52, 798000, tzinfo=datetime.UTC)

        assert activity.application_id == 40404040404040
        assert activity.details == "They are doing stuff"
        assert activity.state == "STATED"
        assert activity.emoji == entity_factory_impl.deserialize_emoji(custom_emoji_payload)
        # ActivityParty
        assert activity.party is not None
        assert activity.party.id == "spotify:3234234234"
        assert activity.party.current_size == 2
        assert activity.party.max_size == 5
        assert isinstance(activity.party, presence_models.ActivityParty)
        # ActivityAssets
        assert activity.assets is not None
        assert activity.assets.application_id == activity.application_id
        assert activity.assets.large_image == "34234234234243"
        assert activity.assets.large_text == "LARGE TEXT"
        assert activity.assets.small_image == "3939393"
        assert activity.assets.small_text == "small text"
        assert isinstance(activity.assets, presence_models.ActivityAssets)
        # ActivitySecrets
        assert activity.secrets is not None
        assert activity.secrets.join == "who's a good secret?"
        assert activity.secrets.spectate == "I'm a good secret"
        assert activity.secrets.match == "No."
        assert isinstance(activity.secrets, presence_models.ActivitySecret)
        assert activity.is_instance is True
        assert activity.flags == presence_models.ActivityFlag(3)
        assert isinstance(activity, presence_models.RichActivity)

        # ClientStatus
        assert presence.client_status.desktop == presence_models.Status.ONLINE
        assert presence.client_status.mobile == presence_models.Status.IDLE
        assert presence.client_status.web == presence_models.Status.DO_NOT_DISTURB
        assert presence.client_status.vr == presence_models.Status.ONLINE
        assert isinstance(presence.client_status, presence_models.ClientStatus)

        assert activity.buttons == ["owo", "no"]
        assert isinstance(presence, presence_models.MemberPresence)

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_member_presence_with_unset_fields(
        self, entity_factory_impl, user_payload, presence_activity_payload, as_raw
    ):
        presence = entity_factory_impl.deserialize_member_presence(
            _maybe_raw(
                {
                    "user": {"id": "42"},
                    "game": presence_activity_payload,
                    "status": "dnd",
                    "activities": [],
                    "client_status": {},
                },
                as_raw,
            ),
            guild_id=snowflakes.Snowflake(9654234123),
        )
        assert presence.guild_id == snowflakes.Snowflake(9654234123)
        # ClientStatus
        assert presence.client_status.desktop is presence_models.Status.OFFLINE
        assert presence.client_status.mobile is presence_models.Status.OFFLINE
        assert presence.client_status.web is presence_models.Status.OFFLINE
        assert presence.client_status.vr is presence_models.Status.OFFLINE

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_member_presence_with_unset_activity_fields(self, entity_factory_impl, user_payload, as_raw):
        presence = entity_factory_impl.deserialize_member_presence(
            _maybe_raw(
                {
                    "user": user_payload,
                    "game": None,
                    "guild_id": "44004040",
                    "status": "dnd",
                    "activities": [{"name": "an activity", "type": 1, "created_at": 1584996792798}],
                    "client_status": {},
                },
                as_raw,
            )
        )
        assert len(presence.activities) == 1
        activity = presence.activities[0]
        assert activity.url is None
        assert activity.timestamps is None
        assert activity.application_id is None
        assert activity.details is None
        assert activity.state is None
        assert activity.emoji is None
        assert activity.party is None
        assert activity.assets is None
        assert activity.secrets is None
        assert activity.is_instance is None
        assert activity.flags is None
        assert activity.buttons == []

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_member_presence_with_null_activity_fields(self, entity_factory_impl, user_payload, as_raw):
        presence = entity_factory_impl.deserialize_member_presence(
            _maybe_raw(
                {
                    "user": user_payload,
                    "game": None,
                    "guild_id": "44004040",
                    "status": "dnd",
                    "activities": [
                        {
                            "name": "an activity",
                            "type": 1,
                            "url": None,
                            "created_at": 1584996792798,
                            "timestamps": {"start": 1584996792798, "end": 1999999792798},
                            "application_id": "40404040404040",
                            "details": None,
                            "state": None,
                            "emoji": None,
                            "party": {"id": "spotify:3234234234", "size": [2, 5]},
                            "assets": {
                                "large_image": "34234234234243",
                                "large_text": "LARGE TEXT",
                                "small_image": "3939393",
                                "small_text": "small text",
                            },
                            "secrets": {
                                "join": "who's a good secret?",
                                "spectate": "I'm a good secret",
                                "match": "No.",
                            },
                            "instance": True,
                            "flags": 3,
                        }
                    ],
                    "client_status": {},
                },
                as_raw,
            )
        )
        assert len(presence.activities) == 1
        activity = presence.activities[0]
        assert activity.url is None
        assert activity.details is None
        assert activity.state is None
        assert activity.emoji is None

    @pytest.mark.parametrize("as_raw", [False, True])
    def test_deserialize_member_presence_with_unset_activity_sub_fields(
        self, entity_factory_impl, user_payload, as_raw
    ):
        presence = entity_factory_impl.deserialize_member_presence(
            _maybe_raw(
                {
                    "user": user_payload,
                    "game": None,
                    "guild_id": "44004040",
                    "status": "dnd",
                    "activities": [
                        {
                            "name": "an activity",
                            "type": 1,
                            "url": "https://69.420.owouwunyaa",
                            "created_at": 1584996792798,
                            "timestamps": {},
                            "application_id": "40404040404040",
                            "details": "They are doing stuff",
                            "state": "STATED",
                            "emoji": None,
                            "party": {},
                            "assets": {},
                            "secrets": {},
                            "instance": True,
                            "flags": 3,
                        }
                    ],
                    "client_status": {},
                },
                as_raw,
            )
        )
        activity = presence.activities[0]
        # ActivityTimestamps
        assert activity.timestamps is not None
        assert activity.timestamps.start is None
        assert activity.timestamps.end is None
        # ActivityParty
        assert activity.party is not None
        assert activity.party.id is None
        assert activity.party.max_size is None
        assert activity.party.current_size is None
        # ActivityAssets
        assert activity.assets is not None
        assert activity.assets.small_text is None
        assert activity.assets.small_image is None
        assert activity.assets.large_text is None
        assert activity.assets.large_image is None
        # ActivitySecrets
        assert activity.secrets is not None
        assert activity.secrets.join is None
        assert activity.secrets.spectate is None
        assert activity.secrets.match is None

    ##########################
    # SCHEDULED EVENT MODELS #
    ##########################

    @pytest.fixture
    def scheduled_external_event_payload(self, user_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
        return {
            "id": "9497609168686982223",
            "guild_id": "1525593721265219296",
            "channel_id": None,
            "creator_id": "1155900971002865541",
            "name": "bleep",
            "description": "bloop",
            "image": "dsaasdasd",
            "scheduled_start_time": "2022-03-05T21:15:00.654000+00:00",
            "scheduled_end_time": "2022-03-05T23:15:00.654000+00:00",
            "privacy_level": 2,
            "status": 3,
            "entity_type": 3,
            "entity_id": None,
            "entity_metadata": {"location": "bleep"},
            "sku_ids": [],
            "creator": user_payload,
            "user_count": 2,
            "recurrence_rule": {
                "start": "2022-03-05T21:15:00.654000+00:00",
                "end": "2023-03-05T21:15:00.654000+00:00",
                "frequency": 2,
                "interval": 2,
                "by_weekday": [2, 4],
                "by_n_weekday": [{"n": 4, "day": 2}],
                "by_month": [7],
                "by_month_day": [24],
                "by_year_day": [180],
                "count": 10,
            },
        }

    def test_deserialize_scheduled_external_event(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_external_event_payload: dict[str, typing.Any],
        user_payload: dict[str, typing.Any],
    ):
        event = entity_factory_impl.deserialize_scheduled_external_event(scheduled_external_event_payload)
        assert event.app is mock_app
        assert event.id == 9497609168686982223
        assert event.guild_id == 1525593721265219296
        assert event.name == "bleep"
        assert event.description == "bloop"
        assert event.start_time == datetime.datetime(2022, 3, 5, 21, 15, 0, 654000, tzinfo=datetime.UTC)
        assert event.end_time == datetime.datetime(2022, 3, 5, 23, 15, 0, 654000, tzinfo=datetime.UTC)
        assert event.privacy_level is scheduled_event_models.EventPrivacyLevel.GUILD_ONLY
        assert event.status is scheduled_event_models.ScheduledEventStatus.COMPLETED
        assert event.entity_type is scheduled_event_models.ScheduledEventType.EXTERNAL
        assert event.location == "bleep"
        assert event.creator == entity_factory_impl.deserialize_user(user_payload)
        assert event.user_count == 2
        assert event.image_hash == "dsaasdasd"
        assert event.recurrence_rule == scheduled_event_models.ScheduledEventRecurrenceRule(
            start=datetime.datetime(2022, 3, 5, 21, 15, 0, 654000, tzinfo=datetime.UTC),
            end=datetime.datetime(2023, 3, 5, 21, 15, 0, 654000, tzinfo=datetime.UTC),
            frequency=scheduled_event_models.ScheduledEventRecurrenceFrequency.WEEKLY,
            interval=2,
            by_weekday=[
                scheduled_event_models.ScheduledEventRecurrenceWeekday.WEDNESDAY,
                scheduled_event_models.ScheduledEventRecurrenceWeekday.FRIDAY,
            ],
            by_n_weekday=[
                scheduled_event_models.ScheduledEventRecurrenceNWeekday(
                    n=4, day=scheduled_event_models.ScheduledEventRecurrenceWeekday.WEDNESDAY
                )
            ],
            by_month=[scheduled_event_models.ScheduledEventRecurrenceMonth.JULY],
            by_month_day=[24],
            by_year_day=[180],
            count=10,
        )
        assert isinstance(event, scheduled_event_models.ScheduledExternalEvent)

    def test_deserialize_scheduled_external_event_with_null_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_external_event_payload: dict[str, typing.Any],
    ):
        scheduled_external_event_payload["description"] = None
        scheduled_external_event_payload["image"] = None

        event = entity_factory_impl.deserialize_scheduled_external_event(scheduled_external_event_payload)

        assert event.description is None
        assert event.image_hash is None

    def test_deserialize_scheduled_external_event_with_undefined_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_external_event_payload: dict[str, typing.Any],
    ):
        del scheduled_external_event_payload["creator"]
        del scheduled_external_event_payload["description"]
        del scheduled_external_event_payload["image"]
        del scheduled_external_event_payload["user_count"]
        del scheduled_external_event_payload["recurrence_rule"]

        event = entity_factory_impl.deserialize_scheduled_external_event(scheduled_external_event_payload)

        assert event.description is None
        assert event.image_hash is None
        assert event.creator is None
        assert event.user_count is None
        assert event.recurrence_rule is None

    def test_deserialize_scheduled_external_event_with_minimal_recurrence_rule(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        scheduled_external_event_payload: dict[str, typing.Any],
    ):
        scheduled_external_event_payload["recurrence_rule"] = {
            "start": "2022-03-05T21:15:00.654000+00:00",
            "end": None,
            "frequency": 3,
            "interval": 1,
            "by_weekday": None,
            "by_n_weekday": None,
            "by_month": None,
            "by_month_day": None,
            "by_year_day": None,
            "count": None,
        }

        event = entity_factory_impl.deserialize_scheduled_external_event(scheduled_external_event_payload)

        assert event.recurrence_rule == scheduled_event_models.ScheduledEventRecurrenceRule(
            start=datetime.datetime(2022, 3, 5, 21, 15, 0, 654000, tzinfo=datetime.UTC),
            frequency=scheduled_event_models.ScheduledEventRecurrenceFrequency.DAILY,
            interval=1,
        )

    @pytest.fixture
    def scheduled_stage_event_payload(self, user_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
        return {
            "id": "9497014470822052443",
            "guild_id": "1525593721265192962",
            "channel_id": "9492384510463386001",
            "creator_id": "1155900971008655414",
            "name": "dasd",
            "description": "weqwe",
            "image": "ooooooooggaaaaa",
            "scheduled_start_time": "2022-03-05T18:15:00.904000+00:00",
            "scheduled_end_time": "2022-06-05T18:15:00.904000+00:00",
            "privacy_level": 2,
            "status": 2,
            "entity_type": 1,
            "entity_id": None,
            "entity_metadata": {"speaker_ids": []},
            "sku_ids": [],
            "creator": user_payload,
            "user_count": 3,
        }

    def test_deserialize_scheduled_stage_event(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_stage_event_payload: dict[str, typing.Any],
        user_payload: dict[str, typing.Any],
    ):
        event = entity_factory_impl.deserialize_scheduled_stage_event(scheduled_stage_event_payload)

        assert event.app is mock_app
        assert event.id == 9497014470822052443
        assert event.guild_id == 1525593721265192962
        assert event.channel_id == 9492384510463386001
        assert event.name == "dasd"
        assert event.description == "weqwe"
        assert event.start_time == datetime.datetime(2022, 3, 5, 18, 15, 0, 904000, tzinfo=datetime.UTC)
        assert event.end_time == datetime.datetime(2022, 6, 5, 18, 15, 0, 904000, tzinfo=datetime.UTC)
        assert event.privacy_level is scheduled_event_models.EventPrivacyLevel.GUILD_ONLY
        assert event.status is scheduled_event_models.ScheduledEventStatus.ACTIVE
        assert event.entity_type is scheduled_event_models.ScheduledEventType.STAGE_INSTANCE
        assert event.creator == entity_factory_impl.deserialize_user(user_payload)
        assert event.user_count == 3
        assert event.image_hash == "ooooooooggaaaaa"
        assert event.recurrence_rule is None
        assert isinstance(event, scheduled_event_models.ScheduledStageEvent)

    def test_deserialize_scheduled_stage_event_with_null_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_stage_event_payload: dict[str, typing.Any],
    ):
        scheduled_stage_event_payload["description"] = None
        scheduled_stage_event_payload["image"] = None
        scheduled_stage_event_payload["scheduled_end_time"] = None

        event = entity_factory_impl.deserialize_scheduled_stage_event(scheduled_stage_event_payload)

        assert event.description is None
        assert event.image_hash is None
        assert event.end_time is None

    def test_deserialize_scheduled_stage_event_with_undefined_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_stage_event_payload: dict[str, typing.Any],
    ):
        del scheduled_stage_event_payload["creator"]
        del scheduled_stage_event_payload["description"]
        del scheduled_stage_event_payload["image"]
        del scheduled_stage_event_payload["user_count"]

        event = entity_factory_impl.deserialize_scheduled_stage_event(scheduled_stage_event_payload)

        assert event.creator is None
        assert event.description is None
        assert event.image_hash is None
        assert event.user_count is None

    @pytest.fixture
    def scheduled_voice_event_payload(self, user_payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
        return {
            "id": "949760834287063133",
            "guild_id": "152559372126519296",
            "channel_id": "152559372126519297",
            "creator_id": "115590097100865541",
            "name": "meep",
            "description": "beeee",
            "image": "eeeeeeeeeeeeeeeeeee",
            "scheduled_start_time": "2022-03-05T21:00:00.662000+00:00",
            "scheduled_end_time": "2023-03-05T21:00:00.662000+00:00",
            "privacy_level": 2,
            "status": 1,
            "entity_type": 2,
            "entity_id": None,
            "entity_metadata": None,
            "sku_ids": [],
            "creator": user_payload,
            "user_count": 1,
        }

    def test_deserialize_scheduled_voice_event(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_voice_event_payload: dict[str, typing.Any],
        user_payload: dict[str, typing.Any],
    ):
        event = entity_factory_impl.deserialize_scheduled_voice_event(scheduled_voice_event_payload)

        assert event.app is mock_app
        assert event.id == 949760834287063133
        assert event.guild_id == 152559372126519296
        assert event.channel_id == 152559372126519297
        assert event.name == "meep"
        assert event.description == "beeee"
        assert event.start_time == datetime.datetime(2022, 3, 5, 21, 0, 0, 662000, tzinfo=datetime.UTC)
        assert event.end_time == datetime.datetime(2023, 3, 5, 21, 0, 0, 662000, tzinfo=datetime.UTC)
        assert event.privacy_level is scheduled_event_models.EventPrivacyLevel.GUILD_ONLY
        assert event.status is scheduled_event_models.ScheduledEventStatus.SCHEDULED
        assert event.entity_type is scheduled_event_models.ScheduledEventType.VOICE
        assert event.creator == entity_factory_impl.deserialize_user(user_payload)
        assert event.user_count == 1
        assert event.image_hash == "eeeeeeeeeeeeeeeeeee"
        assert event.recurrence_rule is None
        assert isinstance(event, scheduled_event_models.ScheduledVoiceEvent)

    def test_deserialize_scheduled_voice_event_with_null_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_voice_event_payload: dict[str, typing.Any],
    ):
        scheduled_voice_event_payload["description"] = None
        scheduled_voice_event_payload["image"] = None
        scheduled_voice_event_payload["scheduled_end_time"] = None

        event = entity_factory_impl.deserialize_scheduled_voice_event(scheduled_voice_event_payload)

        assert event.description is None
        assert event.image_hash is None
        assert event.end_time is None

    def test_deserialize_scheduled_voice_event_with_undefined_fields(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        mock_app: mock.Mock,
        scheduled_voice_event_payload: dict[str, typing.Any],
    ):
        del scheduled_voice_event_payload["creator"]
        del scheduled_voice_event_payload["description"]
        del scheduled_voice_event_payload["image"]
        del scheduled_voice_event_payload["user_count"]

        event = entity_factory_impl.deserialize_scheduled_voice_event(scheduled_voice_event_payload)

        assert event.creator is None
        assert event.description is None
        assert event.image_hash is None
        assert event.user_count is None

    def test_deserialize_scheduled_event_returns_right_type(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        scheduled_external_event_payload: dict[str, typing.Any],
        scheduled_stage_event_payload: dict[str, typing.Any],
        scheduled_voice_event_payload: dict[str, typing.Any],
    ):
        for cls, payload in [
            (scheduled_event_models.ScheduledExternalEvent, scheduled_external_event_payload),
            (scheduled_event_models.ScheduledStageEvent, scheduled_stage_event_payload),
            (scheduled_event_models.ScheduledVoiceEvent, scheduled_voice_event_payload),
        ]:
            result = entity_factory_impl.deserialize_scheduled_event(payload)

            assert isinstance(result, cls)

    def test_deserialize_scheduled_event_when_unknown(self, entity_factory_impl: entity_factory.EntityFactoryImpl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_scheduled_event({"entity_type": -1})

    @pytest.fixture
    def scheduled_event_user_payload(
        self, user_payload: dict[str, typing.Any], member_payload: dict[str, typing.Any]
    ) -> dict[str, typing.Any]:
        member_payload = member_payload.copy()
        del member_payload["user"]
        return {"guild_scheduled_event_id": "49494949499494", "user": user_payload, "member": member_payload}

    def test_deserialize_scheduled_event_user(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        scheduled_event_user_payload: dict[str, typing.Any],
        user_payload: dict[str, typing.Any],
        member_payload: dict[str, typing.Any],
    ):
        del member_payload["user"]
        user = entity_factory_impl.deserialize_scheduled_event_user(scheduled_event_user_payload, guild_id=123321)

        assert user.event_id == 49494949499494
        assert user.user == entity_factory_impl.deserialize_user(user_payload)
        assert user.member == entity_factory_impl.deserialize_member(
            member_payload, user=entity_factory_impl.deserialize_user(user_payload), guild_id=123321
        )
        assert isinstance(user, scheduled_event_models.ScheduledEventUser)

    def test_deserialize_scheduled_event_user_when_no_member(
        self,
        entity_factory_impl: entity_factory.EntityFactoryImpl,
        scheduled_event_user_payload: dict[str, typing.Any],
        user_payload: dict[str, typing.Any],
    ):
        del scheduled_event_user_payload["member"]

        event = entity_factory_impl.deserialize_scheduled_event_user(scheduled_event_user_payload, guild_id=123321)

        assert event.member is None
        assert event.user == entity_factory_impl.deserialize_user(user_payload)

    ###################
    # TEMPLATE MODELS #
    ###################

    @pytest.fixture
    def template_payload(self, guild_text_channel_payload, user_payload):
        return {
            "code": "4rDaewUKeYVj",
            "name": "ttt",
            "description": "eee",
            "usage_count": 42,
            "creator_id": "115590097100865541",
            "creator": user_payload,
            "created_at": "2020-12-15T01:54:35+00:00",
            "updated_at": "2020-12-15T01:57:35+00:00",
            "source_guild_id": "574921006817476608",
            "serialized_source_guild": {
                "name": "hikari",
                "description": "a descript description",
                "icon_hash": "27b75989b5b42aba51346a6b69d8fcfe",
                "verification_level": 2,
                "default_message_notifications": 1,
                "explicit_content_filter": 2,
                "preferred_locale": "en-GB",
                "afk_timeout": 3600,
                "roles": [
                    {
                        "id": "33",
                        "name": "@everyone",
                        "color": 0,
                        "hoist": True,
                        "mentionable": False,
                        "permissions": "104189505",
                    }
                ],
                "channels": [guild_text_channel_payload],
                "afk_channel_id": "321123",
                "system_channel_id": "8",
                "system_channel_flags": 0,
            },
            "is_dirty": True,
        }

    def test_deserialize_template(
        self, entity_factory_impl, mock_app, template_payload, user_payload, guild_text_channel_payload
    ):
        template = entity_factory_impl.deserialize_template(template_payload)
        assert template.app is mock_app
        assert template.code == "4rDaewUKeYVj"
        assert template.name == "ttt"
        assert template.description == "eee"
        assert template.usage_count == 42
        assert template.creator == entity_factory_impl.deserialize_user(user_payload)
        assert template.created_at == datetime.datetime(2020, 12, 15, 1, 54, 35, tzinfo=datetime.UTC)
        assert template.updated_at == datetime.datetime(2020, 12, 15, 1, 57, 35, tzinfo=datetime.UTC)

        # TemplateGuild
        assert template.source_guild.app is mock_app
        assert template.source_guild.id == 574921006817476608
        assert template.source_guild.icon_hash == "27b75989b5b42aba51346a6b69d8fcfe"
        assert template.source_guild.name == "hikari"
        assert template.source_guild.description == "a descript description"
        assert template.source_guild.verification_level is guild_models.GuildVerificationLevel.MEDIUM
        assert (
            template.source_guild.default_message_notifications
            is guild_models.GuildMessageNotificationsLevel.ONLY_MENTIONS
        )
        assert template.source_guild.explicit_content_filter is guild_models.GuildExplicitContentFilterLevel.ALL_MEMBERS
        assert template.source_guild.preferred_locale == "en-GB"
        assert template.source_guild.preferred_locale is locales.Locale.EN_GB
        assert template.source_guild.afk_timeout == datetime.timedelta(seconds=3600)

        # TemplateRole
        assert len(template.source_guild.roles) == 1
        role = template.source_guild.roles[33]
        assert role.app is mock_app
        assert role.id == 33
        assert role.name == "@everyone"
        assert role.permissions == permission_models.Permissions(104189505)
        assert role.color == color_models.Color(0)
        assert role.is_hoisted is True
        assert role.is_mentionable is False

        assert template.source_guild.channels == {
            123: entity_factory_impl.deserialize_channel(guild_text_channel_payload)
        }
        assert template.source_guild.afk_channel_id == 321123
        assert template.source_guild.system_channel_id == 8
        assert template.source_guild.system_channel_flags == guild_models.GuildSystemChannelFlag.NONE

        assert template.is_unsynced is True

    def test_deserialize_template_with_null_fields(self, entity_factory_impl, template_payload, user_payload):
        template = entity_factory_impl.deserialize_template(
            {
                "code": "4rDaewUKeYVj",
                "name": "ttt",
                "description": None,
                "usage_count": 42,
                "creator_id": "115590097100865541",
                "creator": user_payload,
                "created_at": "2020-12-15T01:54:35+00:00",
                "updated_at": "2020-12-15T01:57:35+00:00",
                "source_guild_id": "574921006817476608",
                "serialized_source_guild": {
                    "name": "hikari",
                    "description": "a descript description",
                    "icon_hash": "27b75989b5b42aba51346a6b69d8fcfe",
                    "verification_level": 2,
                    "default_message_notifications": 1,
                    "explicit_content_filter": 2,
                    "preferred_locale": "en-GB",
                    "afk_timeout": 3600,
                    "roles": [
                        {
                            "id": "33",
                            "name": "@everyone",
                            "color": 0,
                            "hoist": True,
                            "mentionable": False,
                            "permissions": "104189505",
                        }
                    ],
                    "channels": [],
                    "afk_channel_id": None,
                    "system_channel_id": None,
                    "system_channel_flags": 0,
                },
                "is_dirty": None,
            }
        )
        assert template.description is None
        assert template.source_guild.afk_channel_id is None
        assert template.source_guild.system_channel_id is None
        assert template.is_unsynced is False

    ###############
    # USER MODELS #
    ###############

    @pytest.fixture
    def avatar_decoration_payload(self) -> dict[str, typing.Any]:
        return {"asset": "ahhhhhhvatardecoration", "sku_id": "789", "expires_at": 1743753661}

    def test_deserialize_avatar_decoration(
        self, entity_factory_impl, mock_app: mock.Mock, avatar_decoration_payload: dict[str, typing.Any]
    ):
        decoration = entity_factory_impl._deserialize_avatar_decoration(avatar_decoration_payload)
        assert decoration.asset_hash == "ahhhhhhvatardecoration"
        assert decoration.sku_id == 789
        assert decoration.expires_at == datetime.datetime(2025, 4, 4, 8, 1, 1, tzinfo=datetime.UTC)

    def test_deserialize_avatar_decoration_with_no_expiry(
        self, entity_factory_impl, mock_app: mock.Mock, avatar_decoration_payload: dict[str, typing.Any]
    ):
        decoration = entity_factory_impl._deserialize_avatar_decoration(
            {**avatar_decoration_payload, "expires_at": None}
        )
        assert decoration.asset_hash == "ahhhhhhvatardecoration"
        assert decoration.sku_id == 789
        assert decoration.expires_at is None

    def test_deserialize_avatar_decoration_with_empty_payload(
        self, entity_factory_impl, mock_app: mock.Mock, avatar_decoration_payload: dict[str, typing.Any]
    ):
        decoration = entity_factory_impl._deserialize_avatar_decoration(None)
        assert decoration is None

    def test_deserialize_user_primary_guild_with_nullable_fields(self, entity_factory_impl, user_payload):
        user = entity_factory_impl.deserialize_user(
            {
                **user_payload,
                "primary_guild": {"identity_guild_id": None, "identity_enabled": None, "tag": None, "badge": None},
            }
        )
        assert user.primary_guild == user_models.PrimaryGuild(
            identity_guild_id=None, identity_enabled=None, tag=None, badge_hash=None
        )

    def test_deserialize_user_primary_guild_null(self, entity_factory_impl, user_payload):
        user = entity_factory_impl.deserialize_user({**user_payload, "primary_guild": None})
        assert user.primary_guild is None

    def test_deserialize_user(self, entity_factory_impl, mock_app, user_payload, primary_guild_payload):
        user = entity_factory_impl.deserialize_user(user_payload)
        assert user.app is mock_app
        assert user.id == 115590097100865541
        assert user.username == "nyaa"
        assert user.avatar_hash == "b3b24c6d7cbcdec129d5d537067061a8"
        assert user.banner_hash == "a_221313e1e2edsncsncsmcndsc"
        assert user.accent_color == 231321
        assert user.discriminator == "6127"
        assert user.is_bot is True
        assert user.is_system is True
        assert user.flags == user_models.UserFlag.EARLY_VERIFIED_DEVELOPER | user_models.UserFlag.ACTIVE_DEVELOPER
        assert isinstance(user, user_models.UserImpl)
        assert user.primary_guild == user_models.PrimaryGuild(
            identity_guild_id=snowflakes.Snowflake(554454), identity_enabled=True, tag="HKRI", badge_hash="abcd1234"
        )

    def test_deserialize_user_with_unset_fields(self, entity_factory_impl, mock_app, user_payload):
        user = entity_factory_impl.deserialize_user(
            {
                "id": "115590097100865541",
                "username": "nyaa",
                "avatar": "b3b24c6d7cbcdec129d5d537067061a8",
                "discriminator": "6127",
            }
        )
        assert user.banner_hash is None
        assert user.accent_color is None
        assert user.is_bot is False
        assert user.is_system is False
        assert user.flags == user_models.UserFlag.NONE
        assert user.primary_guild is None

    @pytest.fixture
    def my_user_payload(self, primary_guild_payload: dict[str, Any]):
        return {
            "id": "379953393319542784",
            "username": "qt pi",
            "global_name": "blahaj",
            "avatar": "820d0e50543216e812ad94e6ab7",
            "banner": "a_221313e1e2edsncsncsmcndsc",
            "accent_color": 231321,
            "discriminator": "2880",
            "bot": True,
            "system": True,
            "email": "blahblah@blah.blah",
            "verified": True,
            "locale": "en-US",
            "mfa_enabled": True,
            "public_flags": int(user_models.UserFlag.EARLY_VERIFIED_DEVELOPER),
            "flags": int(user_models.UserFlag.PARTNERED_SERVER_OWNER | user_models.UserFlag.DISCORD_EMPLOYEE),
            "premium_type": 1,
            "primary_guild": primary_guild_payload,
        }

    def test_deserialize_my_user(self, entity_factory_impl, mock_app, my_user_payload, primary_guild_payload):
        my_user = entity_factory_impl.deserialize_my_user(my_user_payload)
        assert my_user.app is mock_app
        assert my_user.id == 379953393319542784
        assert my_user.username == "qt pi"
        assert my_user.global_name == "blahaj"
        assert my_user.avatar_hash == "820d0e50543216e812ad94e6ab7"
        assert my_user.banner_hash == "a_221313e1e2edsncsncsmcndsc"
        assert my_user.accent_color == 231321
        assert my_user.discriminator == "2880"
        assert my_user.is_bot is True
        assert my_user.is_system is True
        assert my_user.is_mfa_enabled is True
        assert my_user.locale == "en-US"
        assert my_user.locale is locales.Locale.EN_US
        assert my_user.is_verified is True
        assert my_user.email == "blahblah@blah.blah"
        assert my_user.flags == user_models.UserFlag.PARTNERED_SERVER_OWNER | user_models.UserFlag.DISCORD_EMPLOYEE
        assert my_user.premium_type is user_models.PremiumType.NITRO_CLASSIC
        assert my_user.primary_guild == user_models.PrimaryGuild(
            identity_guild_id=snowflakes.Snowflake(554454), identity_enabled=True, tag="HKRI", badge_hash="abcd1234"
        )
        assert isinstance(my_user, user_models.OwnUser)

    def test_deserialize_my_user_with_unset_fields(self, entity_factory_impl, mock_app, my_user_payload):
        my_user = entity_factory_impl.deserialize_my_user(
            {
                "id": "379953393319542784",
                "username": "qt pi",
                "avatar": "820d0e50543216e812ad94e6ab7",
                "discriminator": "2880",
                "mfa_enabled": True,
                "public_flags": int(user_models.UserFlag.EARLY_VERIFIED_DEVELOPER),
                "flags": int(user_models.UserFlag.PARTNERED_SERVER_OWNER | user_models.UserFlag.DISCORD_EMPLOYEE),
                "premium_type": 1,
            }
        )
        assert my_user.global_name is None
        assert my_user.app is mock_app
        assert my_user.banner_hash is None
        assert my_user.accent_color is None
        assert my_user.is_bot is False
        assert my_user.is_system is False
        assert my_user.is_verified is None
        assert my_user.email is None
        assert my_user.locale is None
        assert isinstance(my_user, user_models.OwnUser)

    ################
    # VOICE MODELS #
    ################

    @pytest.mark.parametrize("guild_id", [undefined.UNDEFINED, snowflakes.Snowflake(43123)])
    def test_deserialize_voice_state_from_raw(self, entity_factory_impl, voice_state_payload, guild_id):
        voice_state = entity_factory_impl.deserialize_voice_state(
            _maybe_raw(voice_state_payload, True), guild_id=guild_id
        )

        assert voice_state == entity_factory_impl.deserialize_voice_state(voice_state_payload, guild_id=guild_id)
        assert type(voice_state) is voice_models.VoiceState
        assert type(voice_state.member) is guild_models.Member
        assert voice_state.guild_id == voice_state.member.guild_id == (guild_id or 929292929292992)

    def test_deserialize_voice_state_with_guild_id_in_payload(
        self, entity_factory_impl, mock_app, voice_state_payload, member_payload
    ):
        voice_state = entity_factory_impl.deserialize_voice_state(voice_state_payload)
        assert voice_state.app is mock_app
        assert voice_state.guild_id == 929292929292992
        assert voice_state.channel_id == 157733188964188161
        assert voice_state.user_id == 115590097100865541
        assert voice_state.member == entity_factory_impl.deserialize_member(
            member_payload, guild_id=snowflakes.Snowflake(929292929292992)
        )
        assert voice_state.session_id == "90326bd25d71d39b9ef95b299e3872ff"
        assert voice_state.is_guild_deafened is True
        assert voice_state.is_guild_muted is True
        assert voice_state.is_self_deafened is False
        assert voice_state.is_self_muted is True
        assert voice_state.is_streaming is True
        assert voice_state.is_video_enabled is True
        assert voice_state.is_suppressed is False
        assert voice_state.requested_to_speak_at == datetime.datetime(
            2021, 4, 17, 10, 11, 19, 970105, tzinfo=datetime.UTC
        )
        assert isinstance(voice_state, voice_models.VoiceState)

    def test_deserialize_voice_state_with_injected_guild_id(
        self, entity_factory_impl, voice_state_payload, member_payload
    ):
        voice_state = entity_factory_impl.deserialize_voice_state(
            {
                "guild_id": "929292929292992",
                "channel_id": "157733188964188161",
                "user_id": "80351110224678912",
                "member": member_payload,
                "session_id": "90326bd25d71d39b9ef95b299e3872ff",
                "deaf": True,
                "mute": True,
                "self_deaf": False,
                "self_mute": True,
                "self_stream": True,
                "self_video": True,
                "suppress": False,
                "request_to_speak_timestamp": None,
            },
            guild_id=snowflakes.Snowflake(43123),
        )
        assert voice_state.guild_id == 43123
        assert voice_state.member == entity_factory_impl.deserialize_member(
            member_payload, guild_id=snowflakes.Snowflake(43123)
        )

    def test_deserialize_voice_state_with_null_and_unset_fields(self, entity_factory_impl, member_payload):
        voice_state = entity_factory_impl.deserialize_voice_state(
            {
                "channel_id": None,
                "user_id": "80351110224678912",
                "session_id": "90326bd25d71d39b9ef95b299e3872ff",
                "deaf": True,
                "mute": True,
                "self_deaf": False,
                "self_mute": True,
                "self_video": False,
                "suppress": False,
                "guild_id": "123123123",
                "member": member_payload,
                "request_to_speak_timestamp": None,
            }
        )
        assert voice_state.channel_id is None
        assert voice_state.is_streaming is False
        assert voice_state.requested_to_speak_at is None

    def test_deserialize_voice_state_with_null_self_stream(self, entity_factory_impl, voice_state_payload):
        voice_state_payload["self_stream"] = None

        assert entity_factory_impl.deserialize_voice_state(voice_state_payload).is_streaming is False

    @pytest.fixture
    def voice_region_payload(self):
        return {"id": "london", "name": "LONDON", "optimal": False, "deprecated": True, "custom": False}

    def test_deserialize_voice_region(self, entity_factory_impl, voice_region_payload):
        voice_region = entity_factory_impl.deserialize_voice_region(voice_region_payload)
        assert voice_region.id == "london"
        assert voice_region.name == "LONDON"
        assert voice_region.is_optimal_location is False
        assert voice_region.is_deprecated is True
        assert voice_region.is_custom is False
        assert isinstance(voice_region, voice_models.VoiceRegion)

    ##################
    # WEBHOOK MODELS #
    ##################

    @pytest.fixture
    def incoming_webhook_payload(self, user_payload):
        return {
            "name": "test webhook",
            "type": 1,
            "channel_id": "199737254929760256",
            "token": "3d89bb7572e0fb30d8128367b3b1b44fecd1726de135cbe28a41f8b2f777c372ba2939e72279b94526ff5d1bd4358d65cf11",
            "avatar": "dppdpdpdpdpd",
            "guild_id": "199737254929760256",
            "id": "223704706495545344",
            "application_id": "32123123123",
            "user": user_payload,
        }

    @pytest.fixture
    def follower_webhook_payload(self, user_payload, partial_channel_payload):
        return {
            "type": 2,
            "id": "752831914402115456",
            "name": "Guildy name",
            "avatar": "bb71f469c158984e265093a81b3397fb",
            "channel_id": "561885260615255432",
            "guild_id": "56188498421443265",
            "application_id": "312123123",
            "source_guild": {
                "id": "56188498421476534",
                "name": "Guildy name",
                "icon": "bb71f469c158984e265093a81b3397fb",
            },
            "source_channel": {"id": "5618852344134324", "name": "announcements"},
            "user": user_payload,
        }

    @pytest.fixture
    def application_webhook_payload(self):
        return {
            "type": 3,
            "id": "658822586720976555",
            "name": "Clyde",
            "avatar": "689161dc90ac261d00f1608694ac6bfd",
            "channel_id": None,  # This field is always null
            "guild_id": None,  # This field is always null
            "application_id": "658822586720976555",
        }

    def test_deserialize_incoming_webhook(self, entity_factory_impl, mock_app, incoming_webhook_payload, user_payload):
        webhook = entity_factory_impl.deserialize_incoming_webhook(incoming_webhook_payload)

        assert webhook.app is mock_app
        assert webhook.name == "test webhook"
        assert webhook.type is webhook_models.WebhookType.INCOMING
        assert webhook.channel_id == 199737254929760256
        assert (
            webhook.token
            == "3d89bb7572e0fb30d8128367b3b1b44fecd1726de135cbe28a41f8b2f777c372ba2939e72279b94526ff5d1bd4358d65cf11"
        )
        assert webhook.avatar_hash == "dppdpdpdpdpd"
        assert webhook.guild_id == 199737254929760256
        assert webhook.id == 223704706495545344
        assert webhook.application_id == 32123123123
        assert webhook.author == entity_factory_impl.deserialize_user(user_payload)
        assert isinstance(webhook, webhook_models.IncomingWebhook)

    def test_deserialize_incoming_webhook_with_null_fields(
        self, entity_factory_impl, incoming_webhook_payload, user_payload
    ):
        del incoming_webhook_payload["user"]
        del incoming_webhook_payload["token"]
        del incoming_webhook_payload["application_id"]
        incoming_webhook_payload["avatar"] = None

        webhook = entity_factory_impl.deserialize_incoming_webhook(incoming_webhook_payload)

        assert webhook.name == "test webhook"
        assert webhook.type is webhook_models.WebhookType.INCOMING
        assert webhook.channel_id == 199737254929760256
        assert webhook.token is None
        assert webhook.avatar_hash is None
        assert webhook.application_id is None
        assert webhook.author is None
        assert isinstance(webhook, webhook_models.IncomingWebhook)

    def test_deserialize_channel_follower_webhook(
        self, entity_factory_impl, mock_app, follower_webhook_payload, user_payload
    ):
        webhook = entity_factory_impl.deserialize_channel_follower_webhook(follower_webhook_payload)

        assert webhook.app is mock_app
        assert webhook.type is webhook_models.WebhookType.CHANNEL_FOLLOWER
        assert webhook.id == 752831914402115456
        assert webhook.name == "Guildy name"
        assert webhook.avatar_hash == "bb71f469c158984e265093a81b3397fb"
        assert webhook.channel_id == 561885260615255432
        assert webhook.guild_id == 56188498421443265
        assert webhook.application_id == 312123123

        assert webhook.source_guild.app is mock_app
        assert webhook.source_guild.id == 56188498421476534
        assert webhook.source_guild.name == "Guildy name"
        assert webhook.source_guild.icon_hash == "bb71f469c158984e265093a81b3397fb"
        assert isinstance(webhook.source_guild, guild_models.PartialGuild)

        assert webhook.source_channel.id == 5618852344134324
        assert webhook.source_channel.name == "announcements"
        assert webhook.source_channel.type == channel_models.ChannelType.GUILD_NEWS
        assert isinstance(webhook.source_channel, channel_models.PartialChannel)

        assert webhook.author == entity_factory_impl.deserialize_user(user_payload)
        assert isinstance(webhook, webhook_models.ChannelFollowerWebhook)

    def test_deserialize_channel_follower_webhook_without_optional_fields(
        self, entity_factory_impl, mock_app, follower_webhook_payload
    ):
        follower_webhook_payload["avatar"] = None
        del follower_webhook_payload["user"]
        del follower_webhook_payload["application_id"]
        del follower_webhook_payload["source_guild"]
        del follower_webhook_payload["source_channel"]

        webhook = entity_factory_impl.deserialize_channel_follower_webhook(follower_webhook_payload)

        assert webhook.avatar_hash is None
        assert webhook.application_id is None
        assert webhook.author is None
        assert webhook.source_guild is None
        assert webhook.source_channel is None

    def test_deserialize_channel_follower_webhook_doesnt_set_source_channel_type_if_set(
        self, entity_factory_impl, mock_app, follower_webhook_payload
    ):
        follower_webhook_payload["source_channel"]["type"] = channel_models.ChannelType.GUILD_VOICE

        webhook = entity_factory_impl.deserialize_channel_follower_webhook(follower_webhook_payload)

        assert webhook.source_channel.type == channel_models.ChannelType.GUILD_VOICE

    def test_deserialize_application_webhook(self, entity_factory_impl, mock_app, application_webhook_payload):
        webhook = entity_factory_impl.deserialize_application_webhook(application_webhook_payload)

        assert webhook.app is mock_app
        assert webhook.type is webhook_models.WebhookType.APPLICATION
        assert webhook.id == 658822586720976555
        assert webhook.name == "Clyde"
        assert webhook.avatar_hash == "689161dc90ac261d00f1608694ac6bfd"
        assert webhook.application_id == 658822586720976555
        assert isinstance(webhook, webhook_models.ApplicationWebhook)

    def test_deserialize_application_webhook_without_optional_fields(
        self, entity_factory_impl, mock_app, application_webhook_payload
    ):
        application_webhook_payload["avatar"] = None

        webhook = entity_factory_impl.deserialize_application_webhook(application_webhook_payload)

        assert webhook.avatar_hash is None

    @pytest.mark.parametrize(
        ("type_", "fn"),
        [
            (1, "deserialize_incoming_webhook"),
            (2, "deserialize_channel_follower_webhook"),
            (3, "deserialize_application_webhook"),
        ],
    )
    def test_deserialize_webhook(self, mock_app, type_, fn):
        payload = {"type": type_}

        with mock.patch.object(entity_factory.EntityFactoryImpl, fn) as expected_fn:
            # We need to instantiate it after the mock so that the functions that are stored in the dicts
            # are the ones we mock
            entity_factory_impl = entity_factory.EntityFactoryImpl(app=mock_app)

            assert entity_factory_impl.deserialize_webhook(payload) is expected_fn.return_value

        expected_fn.assert_called_once_with(payload)

    def test_deserialize_webhook_for_unexpected_webhook_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_webhook({"type": -7999})

    ##################
    #  MONETIZATION  #
    ##################

    @pytest.fixture
    def entitlement_payload(self):
        return {
            "id": "696969696969696",
            "sku_id": "420420420420420",
            "application_id": "123123123123123",
            "type": 8,
            "deleted": False,
            "consumed": True,
            "starts_at": "2022-09-14T17:00:18.704163+00:00",
            "ends_at": "2022-10-14T17:00:18.704163+00:00",
            "guild_id": "1015034326372454400",
            "user_id": "115590097100865541",
            "subscription_id": "1019653835926409216",
        }

    @pytest.fixture
    def entitlement_payload_starts_ends_null(self):
        return {
            "id": "696969696969696",
            "sku_id": "420420420420420",
            "application_id": "123123123123123",
            "type": 8,
            "deleted": False,
            "starts_at": None,
            "ends_at": None,
            "guild_id": "1015034326372454400",
            "user_id": "115590097100865541",
            "subscription_id": "1019653835926409216",
        }

    @pytest.fixture
    def sku_payload(self):
        return {
            "id": "420420420420420",
            "type": 5,
            "application_id": "123123123123123",
            "name": "hashire sori yo kaze no you ni tsukimihara wo padoru padoru",
            "slug": "hashire-sori-yo-kaze-no-you-ni-tsukimihara-wo-padoru-padoru",
            "flags": 1 << 2 | 1 << 7,
        }

    def test_deserialize_entitlement(self, entity_factory_impl, entitlement_payload):
        entitlement = entity_factory_impl.deserialize_entitlement(entitlement_payload)

        assert entitlement.id == 696969696969696
        assert entitlement.sku_id == 420420420420420
        assert entitlement.application_id == 123123123123123
        assert entitlement.type is monetization_models.EntitlementType.APPLICATION_SUBSCRIPTION
        assert entitlement.is_deleted is False
        assert entitlement.is_consumed is True
        assert entitlement.starts_at == datetime.datetime(2022, 9, 14, 17, 0, 18, 704163, tzinfo=datetime.UTC)
        assert entitlement.ends_at == datetime.datetime(2022, 10, 14, 17, 0, 18, 704163, tzinfo=datetime.UTC)
        assert entitlement.guild_id == 1015034326372454400
        assert entitlement.user_id == 115590097100865541
        assert entitlement.subscription_id == 1019653835926409216
        assert isinstance(entitlement, monetization_models.Entitlement)

    def test_deserialize_entitlement_starts_ends_null(self, entity_factory_impl, entitlement_payload_starts_ends_null):
        entitlement = entity_factory_impl.deserialize_entitlement(entitlement_payload_starts_ends_null)

        assert entitlement.id == 696969696969696
        assert entitlement.sku_id == 420420420420420
        assert entitlement.application_id == 123123123123123
        assert entitlement.type is monetization_models.EntitlementType.APPLICATION_SUBSCRIPTION
        assert entitlement.is_deleted is False
        assert entitlement.is_consumed is False
        assert entitlement.starts_at is None
        assert entitlement.ends_at is None
        assert entitlement.guild_id == 1015034326372454400
        assert entitlement.user_id == 115590097100865541
        assert entitlement.subscription_id == 1019653835926409216
        assert isinstance(entitlement, monetization_models.Entitlement)

    def test_deserialize_sku(self, entity_factory_impl, sku_payload):
        sku = entity_factory_impl.deserialize_sku(sku_payload)

        assert sku.id == 420420420420420
        assert sku.type is monetization_models.SKUType.SUBSCRIPTION
        assert sku.application_id == 123123123123123
        assert sku.name == "hashire sori yo kaze no you ni tsukimihara wo padoru padoru"
        assert sku.slug == "hashire-sori-yo-kaze-no-you-ni-tsukimihara-wo-padoru-padoru"
        assert sku.flags == (monetization_models.SKUFlags.AVAILABLE | monetization_models.SKUFlags.GUILD_SUBSCRIPTION)
        assert isinstance(sku, monetization_models.SKU)

    #########################
    # Stage instance models #
    #########################

    @pytest.fixture
    def stage_instance_payload(self):
        return {
            "id": "840647391636226060",
            "guild_id": "197038439483310086",
            "channel_id": "733488538393510049",
            "topic": "Testing Testing, 123",
            "privacy_level": 2,
            "guild_scheduled_event_id": "363820363920323120",
            "discoverable_disabled": False,
        }

    def test_deserialize_stage_instance(self, entity_factory_impl, stage_instance_payload, mock_app):
        stage_instance = entity_factory_impl.deserialize_stage_instance(stage_instance_payload)

        assert stage_instance.app is mock_app
        assert stage_instance.id == 840647391636226060
        assert stage_instance.channel_id == 733488538393510049
        assert stage_instance.guild_id == 197038439483310086
        assert stage_instance.topic == "Testing Testing, 123"
        assert stage_instance.privacy_level == stage_instance_models.StageInstancePrivacyLevel.GUILD_ONLY
        assert stage_instance.discoverable_disabled is False

    ###########
    #  POLLS  #
    ###########

    @pytest.fixture
    def poll_payload(self):
        return {
            "question": {"text": "fruit"},
            "answers": [
                {"answer_id": 1, "poll_media": {"text": "apple", "emoji": {"id": None, "name": "🍏"}}},
                {"answer_id": 2, "poll_media": {"text": "banana"}},
                {"answer_id": 3, "poll_media": {"emoji": {"id": 88472, "name": "platy"}}},
            ],
            "expiry": "2021-02-01T18:03:20.888000+00:00",
            "allow_multiselect": True,
            "layout_type": 1,
            "results": {
                "is_finalized": True,
                "answer_counts": [
                    {"id": 1, "count": 45, "me_voted": False},
                    {"id": 2, "count": 28347, "me_voted": True},
                ],
            },
        }

    def test_deserialize_poll(self, entity_factory_impl, poll_payload):
        poll = entity_factory_impl.deserialize_poll(poll_payload)

        assert poll.question.text == "fruit"
        assert poll.question.emoji is None
        assert len(poll.answers) == 3
        assert poll.answers[0].answer_id == 1
        assert poll.answers[0].poll_media.text == "apple"
        assert poll.answers[0].poll_media.emoji == "🍏"
        assert poll.answers[1].answer_id == 2
        assert poll.answers[1].poll_media.text == "banana"
        assert poll.answers[1].poll_media.emoji is None
        assert poll.answers[2].answer_id == 3
        assert poll.answers[2].poll_media.text is None
        answer_2_emoji = poll.answers[2].poll_media.emoji
        assert isinstance(answer_2_emoji, emoji_models.CustomEmoji)
        assert answer_2_emoji.id == 88472
        assert answer_2_emoji.name == "platy"

        assert poll.expiry == datetime.datetime(2021, 2, 1, 18, 3, 20, 888000, tzinfo=datetime.UTC)
        assert poll.allow_multiselect is True
        assert poll.layout_type == poll_models.PollLayoutType.DEFAULT

        assert poll.results is not None
        assert poll.results.is_finalized is True
        results_answer_counts = poll.results.answer_counts
        assert len(results_answer_counts) == 2
        assert results_answer_counts[0].id == 1
        assert results_answer_counts[0].count == 45
        assert results_answer_counts[0].me_voted is False
        assert results_answer_counts[1].id == 2
        assert results_answer_counts[1].count == 28347
        assert results_answer_counts[1].me_voted is True

    def test_deserialize_poll_with_unset_fields(self, entity_factory_impl, poll_payload):
        poll_payload["expiry"] = None

        poll = entity_factory_impl.deserialize_poll(poll_payload)

        assert poll.expiry is None

    def test_deserialize_poll_with_null_fields(self, entity_factory_impl, poll_payload):
        del poll_payload["results"]

        poll = entity_factory_impl.deserialize_poll(poll_payload)

        assert poll.results is None

    def test_deserialize_auto_mod_action_for_block_message(self, entity_factory_impl):
        result = entity_factory_impl.deserialize_auto_mod_action(
            {"type": 1, "metadata": {"custom_message": "Please keep it civil"}}
        )

        assert result.type is auto_mod_models.AutoModActionType.BLOCK_MESSAGE
        assert result.custom_message == "Please keep it civil"
        assert isinstance(result, auto_mod_models.AutoModBlockMessage)

    def test_deserialize_auto_mod_action_for_block_message_with_unset_fields(self, entity_factory_impl):
        result = entity_factory_impl.deserialize_auto_mod_action({"type": 1})

        assert result.custom_message is None

    def test_deserialize_auto_mod_action_for_send_alert_message(self, entity_factory_impl):
        result = entity_factory_impl.deserialize_auto_mod_action({"type": 2, "metadata": {"channel_id": "43123123"}})

        assert result.type is auto_mod_models.AutoModActionType.SEND_ALERT_MESSAGE
        assert isinstance(result, auto_mod_models.AutoModSendAlertMessage)
        assert result.channel_id == 43123123

    def test_deserialize_auto_mod_action_for_timeout(self, entity_factory_impl):
        result = entity_factory_impl.deserialize_auto_mod_action({"type": 3, "metadata": {"duration_seconds": 123321}})

        assert result.type is auto_mod_models.AutoModActionType.TIMEOUT
        assert isinstance(result, auto_mod_models.AutoModTimeout)
        assert result.duration == datetime.timedelta(seconds=123321)

    def test_deserialize_auto_mod_action_for_unknown_type(self, entity_factory_impl):
        with pytest.raises(errors.UnrecognisedEntityError):
            entity_factory_impl.deserialize_auto_mod_action({"type": -696969})

    @pytest.fixture
    def auto_mod_rule_payload(self):
        return {
            "id": "94594949494",
            "guild_id": "9595939234",
            "name": "hihihihi",
            "creator_id": "595684849",
            "event_type": 2,
            "trigger_type": 4,
            "trigger_metadata": {"presets": [1, 2, 3], "allow_list": ["okokok", "No"]},
            "actions": [
                {"type": 1},
                {"type": 2, "metadata": {"channel_id": "43212123"}},
                {"type": 3, "metadata": {"duration_seconds": 321123}},
            ],
            "enabled": True,
            "exempt_roles": ["49493932", "123321"],
            "exempt_channels": ["95959595", "31223"],
        }

    def test_deserialize_auto_mod_rule(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(auto_mod_rule_payload)

        assert result.id == 94594949494
        assert result.guild_id == 9595939234
        assert result.name == "hihihihi"
        assert result.creator_id == 595684849
        assert result.event_type is auto_mod_models.AutoModEventType.MEMBER_UPDATE
        assert isinstance(result.trigger, auto_mod_models.KeywordPresetTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.KEYWORD_PRESET
        assert result.actions == [
            entity_factory_impl.deserialize_auto_mod_action({"type": 1}),
            entity_factory_impl.deserialize_auto_mod_action({"type": 2, "metadata": {"channel_id": "43212123"}}),
            entity_factory_impl.deserialize_auto_mod_action({"type": 3, "metadata": {"duration_seconds": 321123}}),
        ]
        assert result.is_enabled is True
        assert result.exempt_role_ids == [49493932, 123321]
        assert result.exempt_channel_ids == [95959595, 31223]

    def test_deserialize_auto_mod_rule_for_keyword_trigger(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(
            {
                "id": "94594949494",
                "guild_id": "9595939234",
                "name": "hihihihi",
                "creator_id": "595684849",
                "event_type": 1,
                "trigger_type": 1,
                "trigger_metadata": {
                    "keyword_filter": ["ok", "no", "bye"],
                    "regex_patterns": ["some", "regex", "patterns"],
                    "allow_list": ["allowed", "stuff"],
                },
                "actions": [],
                "enabled": True,
                "exempt_roles": [],
                "exempt_channels": [],
            }
        )

        assert isinstance(result.trigger, auto_mod_models.KeywordTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.KEYWORD
        assert result.trigger.keyword_filter == ["ok", "no", "bye"]
        assert result.trigger.regex_patterns == ["some", "regex", "patterns"]
        assert result.trigger.allow_list == ["allowed", "stuff"]

    def test_deserialize_auto_mod_rule_for_spam_trigger(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(
            {
                "id": "94594949494",
                "guild_id": "9595939234",
                "name": "hihihihi",
                "creator_id": "595684849",
                "event_type": 1,
                "trigger_type": 3,
                "actions": [],
                "enabled": True,
                "exempt_roles": [],
                "exempt_channels": [],
            }
        )

        assert isinstance(result.trigger, auto_mod_models.SpamTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.SPAM

    def test_deserialize_auto_mod_rule_for_keyword_preset_trigger(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(
            {
                "id": "94594949494",
                "guild_id": "9595939234",
                "name": "hihihihi",
                "creator_id": "595684849",
                "event_type": 1,
                "trigger_type": 4,
                "trigger_metadata": {"presets": [1, 3], "allow_list": ["allowed", "stuff"]},
                "actions": [],
                "enabled": True,
                "exempt_roles": [],
                "exempt_channels": [],
            }
        )

        assert isinstance(result.trigger, auto_mod_models.KeywordPresetTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.KEYWORD_PRESET
        assert result.trigger.presets == [
            auto_mod_models.AutoModKeywordPresetType.PROFANITY,
            auto_mod_models.AutoModKeywordPresetType.SLURS,
        ]
        assert result.trigger.allow_list == ["allowed", "stuff"]

    def test_deserialize_auto_mod_rule_for_mention_spam_trigger(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(
            {
                "id": "94594949494",
                "guild_id": "9595939234",
                "name": "hihihihi",
                "creator_id": "595684849",
                "event_type": 1,
                "trigger_type": 5,
                "trigger_metadata": {"mention_total_limit": 5, "mention_raid_protection_enabled": False},
                "actions": [],
                "enabled": True,
                "exempt_roles": [],
                "exempt_channels": [],
            }
        )

        assert isinstance(result.trigger, auto_mod_models.MentionSpamTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.MENTION_SPAM
        assert result.trigger.mention_total_limit == 5
        assert result.trigger.mention_raid_protection_enabled is False

    def test_deserialize_auto_mod_rule_for_member_profile_trigger(self, entity_factory_impl, auto_mod_rule_payload):
        result = entity_factory_impl.deserialize_auto_mod_rule(
            {
                "id": "94594949494",
                "guild_id": "9595939234",
                "name": "hihihihi",
                "creator_id": "595684849",
                "event_type": 1,
                "trigger_type": 6,
                "trigger_metadata": {
                    "keyword_filter": ["ok", "no", "bye"],
                    "regex_patterns": ["some", "regex", "patterns"],
                    "allow_list": ["allowed", "stuff"],
                },
                "actions": [],
                "enabled": True,
                "exempt_roles": [],
                "exempt_channels": [],
            }
        )

        assert isinstance(result.trigger, auto_mod_models.MemberProfileTrigger)
        assert result.trigger.type is auto_mod_models.AutoModTriggerType.MEMBER_PROFILE
        assert result.trigger.keyword_filter == ["ok", "no", "bye"]
        assert result.trigger.regex_patterns == ["some", "regex", "patterns"]
        assert result.trigger.allow_list == ["allowed", "stuff"]


class TestEntityFactoryListDefaults:
    """The interface's list methods fall back to the single-item ones, so custom factories needn't implement them."""

    @pytest.fixture
    def factory(self) -> entity_factory.EntityFactoryImpl:
        class Custom(entity_factory.EntityFactoryImpl):
            deserialize_roles = api_entity_factory.EntityFactory.deserialize_roles
            deserialize_members = api_entity_factory.EntityFactory.deserialize_members
            deserialize_messages = api_entity_factory.EntityFactory.deserialize_messages
            deserialize_known_custom_emojis = api_entity_factory.EntityFactory.deserialize_known_custom_emojis

        return Custom(mock.Mock())

    @pytest.mark.parametrize("raw", [False, True])
    def test_deserialize_roles(self, factory: entity_factory.EntityFactoryImpl, raw: bool) -> None:
        payload = [
            {
                "id": "41771983423143936",
                "name": "WE DEM BOYZZ!!!!!!",
                "color": 3_447_003,
                "hoist": True,
                "position": 0,
                "permissions": "66321471",
                "managed": False,
                "mentionable": False,
            }
        ]

        roles = factory.deserialize_roles(
            msgspec.Raw(msgspec.json.encode(payload)) if raw else payload, guild_id=snowflakes.Snowflake(123)
        )

        assert [role.id for role in roles] == [41771983423143936]
        assert roles[0].guild_id == 123
