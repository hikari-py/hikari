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
import operator

import mock
import msgspec
import pytest

from hikari import snowflakes
from hikari.impl import gateway_bot


@pytest.fixture
def raw_id():
    return 537_340_989_808_050_216


@pytest.fixture
def neko_snowflake(raw_id):
    return snowflakes.Snowflake(raw_id)


class TestSnowflake:
    def test_is_a_plain_int_at_runtime(self, neko_snowflake, raw_id):
        assert type(neko_snowflake) is int
        assert type(snowflakes.Snowflake(str(raw_id))) is int

    def test_isinstance(self, raw_id):
        assert isinstance(raw_id, snowflakes.Snowflake)
        assert not isinstance(True, snowflakes.Snowflake)
        assert not isinstance(str(raw_id), snowflakes.Snowflake)

    def test_msgspec_decodes_it_as_int(self, raw_id):
        # msgspec unwraps `__supertype__` like a NewType; undocumented, so pinned here.
        class Model(msgspec.Struct):
            id: snowflakes.Snowflake

        decoded = msgspec.json.decode(f'{{"id": "{raw_id}"}}'.encode(), type=Model, strict=False)

        assert type(decoded.id) is int
        assert decoded.id == raw_id

    def test_created_at(self, neko_snowflake):
        assert snowflakes.created_at(neko_snowflake) == datetime.datetime(
            2019, 1, 22, 18, 41, 15, 283_000, tzinfo=datetime.UTC
        )

    def test_increment(self, neko_snowflake):
        assert snowflakes.increment(neko_snowflake) == 40

    def test_internal_process_id(self, neko_snowflake):
        assert snowflakes.internal_process_id(neko_snowflake) == 0

    def test_internal_worker_id(self, neko_snowflake):
        assert snowflakes.internal_worker_id(neko_snowflake) == 2

    def test_hash(self, neko_snowflake, raw_id):
        assert hash(neko_snowflake) == hash(raw_id)

    def test_index(self, neko_snowflake, raw_id):
        assert operator.index(neko_snowflake) == raw_id

    def test_int_cast(self, neko_snowflake, raw_id):
        assert int(neko_snowflake) == raw_id

    def test_str_cast(self, neko_snowflake, raw_id):
        assert str(neko_snowflake) == str(raw_id)

    def test_repr_cast(self, neko_snowflake, raw_id):
        assert repr(neko_snowflake) == repr(raw_id)

    def test_eq(self, neko_snowflake, raw_id):
        assert neko_snowflake == raw_id
        assert neko_snowflake == snowflakes.Snowflake(raw_id)
        assert str(raw_id) != neko_snowflake

    def test_lt(self, neko_snowflake, raw_id):
        assert neko_snowflake < raw_id + 1

    def test_deserialize(self, neko_snowflake, raw_id):
        assert neko_snowflake == snowflakes.Snowflake(raw_id)

    def test_from_datetime(self):
        result = snowflakes.Snowflake.from_datetime(
            datetime.datetime(2019, 1, 22, 18, 41, 15, 283_000, tzinfo=datetime.UTC)
        )
        assert result == 537340989807788032
        assert isinstance(result, snowflakes.Snowflake)

    def test_min(self):
        assert snowflakes.Snowflake.min() == 0

    def test_max(self):
        assert snowflakes.Snowflake.max() == (1 << 63) - 1


class TestUnique:
    @pytest.fixture
    def neko_unique(self, neko_snowflake):
        class NekoUnique(snowflakes.Unique):
            id = neko_snowflake

        return NekoUnique()

    def test_created_at(self, neko_unique):
        assert neko_unique.created_at == datetime.datetime(2019, 1, 22, 18, 41, 15, 283_000, tzinfo=datetime.UTC)

    def test_index(self, neko_unique, raw_id):
        assert operator.index(neko_unique) == raw_id

    def test__hash__(self, neko_unique, raw_id):
        assert hash(neko_unique) == hash(raw_id)

    def test__eq__(self, neko_snowflake, raw_id):
        class NekoUnique(snowflakes.Unique):
            id = neko_snowflake

        class NekoUnique2(snowflakes.Unique):
            id = neko_snowflake

        unique1 = NekoUnique()
        unique2 = NekoUnique()

        assert unique1 == unique2
        assert unique1 != NekoUnique2()
        assert unique1 != raw_id


@pytest.mark.parametrize(
    ("guild_id", "expected_id"),
    [(140502780547694592, 2), ("655288690192416778", 1), (snowflakes.Snowflake(105785483455418368), 3)],
)
def test_calculate_shard_id_with_shard_count(guild_id, expected_id):
    assert snowflakes.calculate_shard_id(4, guild_id) == expected_id


@pytest.mark.parametrize(
    ("guild_id", "expected_id"),
    [(140502780547694592, 2), ("115590097100865541", 5), (snowflakes.Snowflake(105785483455418368), 7)],
)
def test_calculate_shard_id_with_app(guild_id, expected_id):
    mock_app = mock.Mock(gateway_bot.GatewayBot, shard_count=8)
    assert snowflakes.calculate_shard_id(mock_app, guild_id) == expected_id
