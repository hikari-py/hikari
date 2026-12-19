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

import importlib.util
import pathlib

import msgspec

from hikari import permissions
from hikari import snowflakes
from hikari import undefined

_SCRIPT = pathlib.Path(__file__).parents[2] / "scripts" / "spec_check.py"
_module_spec = importlib.util.spec_from_file_location("spec_check", _SCRIPT)
assert _module_spec is not None
assert _module_spec.loader is not None
spec_check = importlib.util.module_from_spec(_module_spec)
_module_spec.loader.exec_module(spec_check)


SPEC = {
    "components": {
        "schemas": {
            "SnowflakeType": {"type": "string", "format": "snowflake"},
            "Thing": {
                "type": "object",
                "properties": {
                    "id": {"$ref": "#/components/schemas/SnowflakeType"},
                    "name": {"type": "string"},
                    "topic": {"type": ["string", "null"]},
                    "owner_id": {"oneOf": [{"type": "null"}, {"$ref": "#/components/schemas/SnowflakeType"}]},
                    "new_field": {"type": "boolean"},
                    "permissions": {"type": "string"},
                    "position": {"type": "integer"},
                },
                "required": ["id", "name", "topic"],
            },
        }
    }
}


def _check(model: type) -> list[tuple[str, str]]:
    return [(f.field, f.kind) for f in spec_check.check_model(model, ["Thing"], SPEC)]


class Lenient(msgspec.Struct, kw_only=True):
    id: snowflakes.Snowflake
    display_name: str = msgspec.field(name="name")
    topic: str | None = None
    owner_id: undefined.UndefinedNoneOr[snowflakes.Snowflake] = undefined.UNDEFINED
    new_field: bool = False
    permissions: permissions.Permissions = permissions.Permissions.NONE
    position: snowflakes.Snowflake = snowflakes.Snowflake(0)


class StricterRequired(Lenient, kw_only=True):
    owner_id: snowflakes.Snowflake | None


class RejectsNull(Lenient, kw_only=True):
    topic: str


class IntId(Lenient, kw_only=True):
    id: int


class MissingField(msgspec.Struct, kw_only=True):
    id: snowflakes.Snowflake
    name: str
    topic: str | None
    owner_id: snowflakes.Snowflake | None = None
    permissions: str = ""
    position: int = 0


def test_lenient_model_passes():
    assert _check(Lenient) == []


def test_required_field_optional_in_spec_fails():
    findings = spec_check.check_model(StricterRequired, ["Thing"], SPEC)

    assert [(f.field, f.kind, f.failed) for f in findings] == [("owner_id", "stricter", True)]


def test_nullable_field_rejecting_none_fails():
    assert _check(RejectsNull) == [("topic", "stricter")]


def test_snowflake_type_mismatch_fails():
    assert _check(IntId) == [("id", "type")]


def test_missing_field_is_reported_without_failing():
    findings = spec_check.check_model(MissingField, ["Thing"], SPEC)

    assert [(f.field, f.kind, f.failed) for f in findings] == [("new_field", "missing", False)]
