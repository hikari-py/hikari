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

from hikari import scheduled_events
from hikari import snowflakes
from hikari import urls
from hikari.internal import routes


class TestScheduledEvent:
    @pytest.fixture
    def model(self) -> scheduled_events.ScheduledEvent:
        return scheduled_events.ScheduledEvent(
            app=mock.Mock(),
            id=snowflakes.Snowflake(543123),
            guild_id=snowflakes.Snowflake(123),
            name="event",
            start_time=datetime.datetime(2022, 1, 1, tzinfo=datetime.UTC),
            privacy_level=scheduled_events.EventPrivacyLevel.GUILD_ONLY,
            status=scheduled_events.ScheduledEventStatus.SCHEDULED,
            entity_type=scheduled_events.ScheduledEventType.VOICE,
            image_hash="ododododo",
        )

    def test_make_image_url(self, model: scheduled_events.ScheduledEvent):
        with mock.patch.object(routes, "SCHEDULED_EVENT_COVER") as route:
            assert model.make_image_url(file_format="JPEG", size=1) is route.compile_to_file.return_value

        route.compile_to_file.assert_called_once_with(
            urls.CDN_URL, scheduled_event_id=543123, hash="ododododo", size=1, file_format="JPEG", lossless=True
        )

    def test_make_image_url_when_image_hash_is_none(self, model: scheduled_events.ScheduledEvent):
        model = model.replace(image_hash=None)

        with mock.patch.object(routes, "SCHEDULED_EVENT_COVER") as route:
            assert model.make_image_url(file_format="JPEG", size=1) is None

        route.compile_to_file.assert_not_called()
