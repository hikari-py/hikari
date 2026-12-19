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

from hikari import colors
from hikari import emojis
from hikari import guilds
from hikari import messages
from hikari import snowflakes
from hikari import undefined
from hikari import urls
from hikari import users
from hikari.internal import routes


class TestAttachment:
    def test_str_operator(self):
        attachment = messages.Attachment(
            id=123,
            filename="super_cool_file.cool",
            title="other title",
            description="description!",
            media_type="image/png",
            height=222,
            width=555,
            proxy_url="htt",
            size=543,
            url="htttt",
            is_ephemeral=False,
            duration=1,
            waveform="122111",
            placeholder=None,
            placeholder_version=None,
            flags=messages.AttachmentFlag.NONE,
        )
        assert str(attachment) == "super_cool_file.cool"


class TestReaction:
    def test_str_operator(self):
        reaction = messages.Reaction(
            emoji=emojis.UnicodeEmoji("\N{OK HAND SIGN}"),
            count=42,
            count_details=messages.ReactionCountDetails(burst=2, normal=40),
            is_me=True,
            is_me_burst=False,
            burst_colors=[],
        )
        assert str(reaction) == "\N{OK HAND SIGN}"

    def test_burst_colours_property(self):
        reaction = messages.Reaction(
            emoji=emojis.UnicodeEmoji("\N{OK HAND SIGN}"),
            count=42,
            count_details=messages.ReactionCountDetails(burst=2, normal=40),
            is_me=True,
            is_me_burst=False,
            burst_colors=[colors.Color(0x1A2B3C)],
        )
        assert reaction.burst_colours is reaction.burst_colors


class TestMessageApplication:
    @pytest.fixture
    def message_application(self):
        return messages.MessageApplication(
            id=123, name="test app", description="", icon_hash="123abc", cover_image_hash="abc123"
        )

    def test_make_cover_url_format_set_to_deprecated_ext_argument_if_provided(self, message_application):
        with mock.patch.object(
            routes, "CDN_APPLICATION_COVER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert message_application.make_cover_image_url(file_format="JPEG") == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, application_id=123, hash="abc123", size=4096, file_format="JPEG", lossless=True
        )

    def test_make_cover_image_url_when_hash_is_none(self, message_application):
        message_application = message_application.replace(cover_image_hash=None)

        assert message_application.make_cover_image_url() is None

    def test_make_cover_image_url_when_hash_is_not_none(self, message_application):
        with mock.patch.object(
            routes, "CDN_APPLICATION_COVER", new=mock.Mock(compile_to_file=mock.Mock(return_value="file"))
        ) as route:
            assert message_application.make_cover_image_url(file_format="JPEG", size=1000) == "file"

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, application_id=123, hash="abc123", size=1000, file_format="JPEG", lossless=True
        )


@pytest.fixture
def message():
    return messages.Message(
        id=snowflakes.Snowflake(1234),
        channel_id=snowflakes.Snowflake(5678),
        guild_id=snowflakes.Snowflake(910112),
        channel_type=None,
        author=mock.Mock(spec_set=users.User),
        actor=None,
        member=mock.Mock(spec_set=guilds.Member),
        content="blahblahblah",
        timestamp=datetime.datetime.now().astimezone(),
        edited_timestamp=None,
        is_tts=False,
        user_mentions={},
        role_mention_ids=[],
        channel_mentions={},
        mentions_everyone=False,
        attachments=(),
        embeds=(),
        poll=object(),
        reactions=(),
        is_pinned=True,
        webhook_id=None,
        type=messages.MessageType.DEFAULT,
        activity=None,
        application=None,
        message_reference=None,
        message_snapshots=None,
        flags=None,
        nonce=None,
        referenced_message=None,
        stickers=[],
        application_id=123123,
        components=[],
        thread=None,
        interaction_metadata=None,
    )


class TestMessage:
    def test_make_link_when_guild_is_not_none(self, message):
        message = message.replace(id=789, channel_id=456)
        assert message.make_link(123) == "https://discord.com/channels/123/456/789"

    def test_make_link_when_guild_is_none(self, message):
        message = message.replace(id=789, channel_id=456)
        assert message.make_link(None) == "https://discord.com/channels/@me/456/789"


@pytest.fixture
def message_reference():
    return messages.MessageReference(
        guild_id=snowflakes.Snowflake(123),
        channel_id=snowflakes.Snowflake(456),
        id=snowflakes.Snowflake(789),
        type=messages.MessageReferenceType.DEFAULT,
    )


class TestMessageReference:
    def test_make_link_when_guild_is_not_none(self, message_reference):
        assert message_reference.message_link == "https://discord.com/channels/123/456/789"
        assert message_reference.channel_link == "https://discord.com/channels/123/456"

    def test_make_link_when_guild_is_none(self, message_reference):
        message_reference = message_reference.replace(guild_id=None)
        assert message_reference.message_link == "https://discord.com/channels/@me/456/789"
        assert message_reference.channel_link == "https://discord.com/channels/@me/456"

    def test_make_link_when_id_is_none(self, message_reference):
        message_reference = message_reference.replace(id=None)
        assert message_reference.message_link is None
        assert message_reference.channel_link == "https://discord.com/channels/123/456"
