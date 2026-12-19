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

import abc
import copy

import msgspec
import pytest

import hikari
from hikari import snowflakes
from hikari import traits
from hikari import undefined
from hikari.internal import enums
from hikari.internal import structs


class _Color(int, enums.Enum):
    RED = 1


class _Thing(structs.Model, kw_only=True):
    __repr_fields__ = ("id", "name")

    id: snowflakes.Snowflake
    name: str = msgspec.field(name="discord_name")
    color: _Color = _Color.RED
    note: undefined.UndefinedOr[str] = undefined.UNDEFINED


class _Holder(structs.Model, kw_only=True):
    thing: _Thing
    things: list[_Thing] = msgspec.field(default_factory=list)


class _Interface(abc.ABC):
    __slots__ = ()

    @property
    @abc.abstractmethod
    def value(self) -> int: ...


class _Abstract(_Interface, structs.Model, kw_only=True):
    other: int = 0


def _all_subclasses(cls: type) -> set[type]:
    found: set[type] = set()
    for sub in cls.__subclasses__():
        found |= {sub, *_all_subclasses(sub)}
    return found


class TestModel:
    def test_is_frozen(self):
        thing = _Thing(id=snowflakes.Snowflake(1), name="a")

        with pytest.raises(AttributeError):
            thing.name = "b"  # type: ignore[misc]

    def test_repr_uses_repr_fields(self):
        assert repr(_Thing(id=snowflakes.Snowflake(1), name="a")) == "_Thing(id=1, name='a')"

    def test_repr_defaults_to_all_fields_except_app(self):
        holder = _Holder(thing=_Thing(id=snowflakes.Snowflake(1), name="a"))

        assert repr(holder) == "_Holder(thing=_Thing(id=1, name='a'), things=[])"

    def test_replace(self):
        thing = _Thing(id=snowflakes.Snowflake(1), name="a")

        replaced = thing.replace(name="b")

        assert replaced.name == "b"
        assert thing.name == "a"

    def test_abstract_members_are_still_enforced(self):
        with pytest.raises(TypeError, match="abstract"):
            _Abstract()  # type: ignore[abstract]

    def test_copy(self):
        thing = _Thing(id=snowflakes.Snowflake(1), name="a")

        copied = copy.copy(thing)

        assert copied == thing

    def test_deepcopy(self):
        holder = _Holder(thing=_Thing(id=snowflakes.Snowflake(1), name="a"), things=[])

        copied = copy.deepcopy(holder)

        assert copied == holder
        assert copied.things is not holder.things
        assert copied.thing is not holder.thing


class TestDecHook:
    def test_snowflake(self):
        value = structs.dec_hook(snowflakes.Snowflake, "123")

        assert type(value) is int
        assert value == 123

    def test_unknown_enum_value_becomes_pseudo_member(self):
        value = structs.dec_hook(_Color, 99)

        assert type(value) is _Color
        assert value == 99

    def test_unsupported_type(self):
        with pytest.raises(TypeError):
            structs.dec_hook(object, 1)


class TestConvert:
    def test_renames_and_types(self):
        thing = structs.convert({"id": "1", "discord_name": "a", "color": 1}, _Thing, app=object())  # type: ignore[arg-type]

        assert thing.id == 1
        assert type(thing.id) is int
        assert thing.name == "a"
        assert thing.color is _Color.RED

    def test_absent_field_is_undefined(self):
        thing = structs.convert({"id": "1", "discord_name": "a"}, _Thing, app=object())  # type: ignore[arg-type]

        assert thing.note is undefined.UNDEFINED

    def test_context_is_reset_afterwards(self):
        structs.convert({"id": "1", "discord_name": "a"}, _Thing, app=object())  # type: ignore[arg-type]

        assert structs.current_context() is None

    def test_context_is_reset_on_error(self):
        with pytest.raises(msgspec.ValidationError):
            structs.convert({"discord_name": "a"}, _Thing, app=object())  # type: ignore[arg-type]

        assert structs.current_context() is None

    def test_raw_bytes_decode_straight_into_model(self):
        app = object()
        payload = msgspec.Raw(b'{"thing": {"id": "1", "discord_name": "a"}, "things": []}')

        holder = structs.convert(payload, _Holder, app=app)  # type: ignore[arg-type]

        assert holder.thing.id == 1
