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

import copy
import datetime

import mock

from hikari import channels
from hikari import messages
from hikari import snowflakes
from hikari import stickers
from hikari import undefined
from hikari import users
from hikari.internal import cache
from hikari.internal import collections


class TestGuildRecord:
    def test_empty_when_only_stickers_cached(self):
        sticker_ids = collections.SnowflakeSet()
        sticker_ids.add(snowflakes.Snowflake(1))

        assert cache.GuildRecord(stickers=sticker_ids).empty() is False

    def test_empty_when_only_threads_cached(self):
        thread_ids = collections.SnowflakeSet()
        thread_ids.add(snowflakes.Snowflake(1))

        assert cache.GuildRecord(threads=thread_ids).empty() is False


class TestStickerData:
    def test_from_entity(self) -> None:
        mock_user = object()
        mock_sticker = stickers.GuildSticker(
            id=snowflakes.Snowflake(69420),
            name="lulzor",
            format_type=123,
            description="Fake sticker",
            guild_id=snowflakes.Snowflake(42069),
            is_available=True,
            tag="some tag",
            user=None,
        )

        data = cache.GuildStickerData.build_from_entity(mock_sticker, user=mock_user)

        assert data.id is mock_sticker.id
        assert data.name is mock_sticker.name
        assert data.format_type is mock_sticker.format_type
        assert data.description is mock_sticker.description
        assert data.guild_id is mock_sticker.guild_id
        assert data.is_available is mock_sticker.is_available
        assert data.tag is mock_sticker.tag
        assert data.user is mock_user

    def test_from_entity_when_user_not_passed(self) -> None:
        mock_user = object()
        mock_sticker = mock_sticker = stickers.GuildSticker(
            id=snowflakes.Snowflake(69420),
            name="lulzor",
            format_type=123,
            description="Fake sticker",
            guild_id=snowflakes.Snowflake(42069),
            is_available=True,
            tag="some tag",
            user=mock_user,
        )

        with mock.patch.object(copy, "copy") as mock_copy:
            with mock.patch.object(cache, "RefCell") as refcell:
                data = cache.GuildStickerData.build_from_entity(mock_sticker)

        assert data.user is refcell.return_value
        mock_copy.assert_called_once_with(mock_user)
        refcell.assert_called_once_with(mock_copy.return_value)


class TestMessageData:
    def test_build_from_entity_when_actor_not_passed(self) -> None:
        mock_author = mock.MagicMock(users.User)
        mock_actor = mock.MagicMock(users.User)
        message = messages.Message(
            app=mock.Mock(),
            id=snowflakes.Snowflake(123),
            channel_id=snowflakes.Snowflake(456),
            guild_id=snowflakes.Snowflake(789),
            channel_type=channels.ChannelType.GUILD_TEXT,
            author=mock_author,
            actor=mock_actor,
            member=None,
            content=None,
            timestamp=datetime.datetime(2020, 7, 30, 7, 10, 9, 550233, tzinfo=datetime.UTC),
            edited_timestamp=None,
            is_tts=False,
            user_mentions=undefined.UNDEFINED,
            role_mention_ids=undefined.UNDEFINED,
            channel_mentions=undefined.UNDEFINED,
            mentions_everyone=undefined.UNDEFINED,
            attachments=(),
            embeds=(),
            poll=None,
            reactions=(),
            is_pinned=False,
            webhook_id=None,
            type=messages.MessageType.GUILD_MEMBER_JOIN,
            activity=None,
            application=None,
            message_reference=None,
            message_snapshots=(),
            flags=messages.MessageFlag.NONE,
            nonce=None,
            referenced_message=None,
            stickers=(),
            application_id=None,
            components=(),
            thread=None,
            interaction_metadata=None,
        )

        data = cache.MessageData.build_from_entity(message)

        assert data.actor is not None
        assert data.actor.object == mock_actor
        assert data.actor.object is not mock_actor
