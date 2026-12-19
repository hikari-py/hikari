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
"""Check hikari's models against Discord's OpenAPI spec.

Usage: python scripts/spec_check.py path/to/openapi_preview.json

Fails when a model is stricter than the spec (requires an optional key, rejects a nullable one) or a field's
type family doesn't match. Reports spec fields and enum values the models don't have yet.
"""

from __future__ import annotations

import collections.abc
import datetime
import json
import pathlib
import sys
import types
import typing

import msgspec

from hikari import guilds
from hikari import permissions
from hikari import snowflakes
from hikari import users
from hikari.internal import enums
from hikari.internal import structs

MODELS: dict[type, list[str]] = {
    users.UserImpl: ["UserResponse"],
    users.OwnUser: ["UserPIIResponse"],
    users.AvatarDecoration: ["UserAvatarDecorationResponse"],
    users.PrimaryGuild: ["UserPrimaryGuildResponse"],
    guilds.Member: ["GuildMemberResponse", "PrivateGuildMemberResponse"],
    # InteractionMember: left out, incoming interactions aren't HTTP responses so the spec has no schema for them
}

ALLOWLIST: dict[tuple[type, str], str] = {}
"""(model, Discord field name) to the reason its findings are ignored."""

FAIL_KINDS = frozenset(("stricter", "type"))
_CHECKED_FAMILIES = frozenset(("snowflake", "permissions", "date-time", "str", "int", "bool"))
_SPEC_TYPE_FAMILIES = {
    "string": "str",
    "integer": "int",
    "boolean": "bool",
    "number": "float",
    "array": "array",
    "object": "object",
}
_MODEL_TYPE_FAMILIES = (
    # Order matters: subclasses before their bases
    (snowflakes.Snowflake, "snowflake"),
    (permissions.Permissions, "permissions"),
    (datetime.datetime, "date-time"),
    (bool, "bool"),
    (int, "int"),
    (str, "str"),
    (float, "float"),
    (msgspec.Struct, "object"),
)
_NULL = {"type": "null"}
_DECODES_FROM = frozenset((("snowflake", "int"), ("permissions", "str"), ("permissions", "int")))
"""(model family, spec family) pairs that `structs.dec_hook` converts."""


class Finding(typing.NamedTuple):
    schema: str
    field: str
    kind: str
    message: str

    @property
    def failed(self) -> bool:
        return self.kind in FAIL_KINDS


def _resolve(schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> dict[str, typing.Any]:
    while "$ref" in schema:
        schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def _split_null(schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> tuple[dict[str, typing.Any], bool]:
    schema = _resolve(schema, spec)
    type_ = schema.get("type")
    if isinstance(type_, list) and "null" in type_:
        rest = [t for t in type_ if t != "null"]
        return {**schema, "type": rest[0] if len(rest) == 1 else rest}, True

    options = schema.get("oneOf", [])
    if _NULL in options:
        rest = [o for o in options if o != _NULL]
        return (_resolve(rest[0], spec) if len(rest) == 1 else {"oneOf": rest}), True

    return schema, False


def _split_none(tp: object) -> tuple[object, bool]:
    if not isinstance(tp, types.UnionType) and typing.get_origin(tp) is not typing.Union:
        return tp, False

    args = typing.get_args(tp)
    rest = [a for a in args if a not in {types.NoneType, msgspec.UnsetType}]
    return (rest[0] if len(rest) == 1 else None), types.NoneType in args


def _spec_family(schema: dict[str, typing.Any]) -> str | None:
    if (fmt := schema.get("format")) in {"snowflake", "date-time"}:
        return fmt
    type_ = schema.get("type")
    return _SPEC_TYPE_FAMILIES.get(type_) if isinstance(type_, str) else None


def _model_family(tp: object) -> str | None:
    origin = typing.get_origin(tp) or tp
    if not isinstance(origin, type):
        return None
    if issubclass(origin, collections.abc.Sequence) and not issubclass(origin, str):
        return "array"
    return next((family for cls, family in _MODEL_TYPE_FAMILIES if issubclass(origin, cls)), None)


def _check_type(tp: object, schema: dict[str, typing.Any], spec: dict[str, typing.Any]) -> tuple[str, str] | None:
    model_family, spec_family = _model_family(tp), _spec_family(schema)
    if model_family == spec_family == "array":
        return _check_type(typing.get_args(tp)[0], _split_null(schema.get("items", {}), spec)[0], spec)
    if model_family is not None and (model_family == spec_family or (model_family, spec_family) in _DECODES_FROM):
        return None

    message = f"spec is {spec_family or '?'}, model is {getattr(tp, '__name__', tp)}"
    if model_family in _CHECKED_FAMILIES and spec_family in _CHECKED_FAMILIES:
        return "type", message
    return "unchecked", message


def check_model(model: type, schemas: list[str], spec: dict[str, typing.Any]) -> list[Finding]:
    """Compare `model`'s fields with each of the named schemas in `spec`."""
    fields = {f.encode_name: f for f in msgspec.structs.fields(model) if f.encode_name != structs.APP_FIELD.name}
    findings: list[Finding] = []

    for schema_name in schemas:
        schema = spec["components"]["schemas"][schema_name]
        properties: dict[str, typing.Any] = schema.get("properties", {})
        required = set(schema.get("required", ()))

        for name, field in fields.items():
            if field.required and name not in required:
                findings.append(Finding(schema_name, name, "stricter", "required by the model, optional in the spec"))
            if name not in properties:
                continue

            prop, nullable = _split_null(properties[name], spec)
            tp, accepts_none = _split_none(field.type)
            if nullable and not accepts_none:
                findings.append(Finding(schema_name, name, "stricter", "nullable in the spec, model rejects None"))
            if problem := _check_type(tp, prop, spec):
                findings.append(Finding(schema_name, name, *problem))
            if isinstance(tp, type) and issubclass(tp, enums.Enum):
                values = {o["const"] for o in prop.get("oneOf", ()) if "const" in o}
                if missing := sorted(values - {member.value for member in tp}, key=str):
                    findings.append(Finding(schema_name, name, "enum", f"{tp.__name__} lacks {missing}"))

        findings.extend(
            Finding(schema_name, name, "missing", "in the spec, not on the model")
            for name in sorted(properties.keys() - fields.keys())
        )

    return [f for f in findings if (model, f.field) not in ALLOWLIST]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    failed = False
    for model, schemas in MODELS.items():
        findings = check_model(model, schemas, spec)
        model_failed = any(f.failed for f in findings)
        print(f"{model.__module__}.{model.__qualname__} ({', '.join(schemas)}): {'FAIL' if model_failed else 'OK'}")
        for finding in findings:
            level = "FAIL" if finding.failed else "note"
            print(f"  {level} {finding.kind:<9} [{finding.schema}] {finding.field}: {finding.message}")
        failed |= model_failed

    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
