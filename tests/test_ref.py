"""``$ref``: local references are JSON pointers into the root schema (issue: deep references)."""
import pytest

from pyqtschema.schema import Schema, UnresolvableRefError, resolve_pointer

FILE = {"type": "object", "properties": {"name": {"type": "string"}, "size": {"type": "integer"}}}

ROOT = {
    "type": "object",
    "properties": {
        "files": {"type": "array", "items": FILE},
        "backup": {"$ref": "#/properties/files/items"},
        "choice": {"anyOf": [{"type": "string"}, {"type": "integer", "minimum": 1}]},
    },
    "$defs": {
        "a/b": {"type": "string", "title": "slash"},
        "c~d": {"type": "string", "title": "tilde"},
        "e f": {"type": "string", "title": "space"},
        "Alias": {"$ref": "#/properties/files/items"},
    },
    "definitions": {"Unit": {"type": "string", "enum": ["m", "s"]}},
}


@pytest.mark.parametrize("ref, expected", [
    ("#", ROOT),
    ("#/definitions/Unit", ROOT["definitions"]["Unit"]),
    ("#/$defs/a~1b", ROOT["$defs"]["a/b"]),
    ("#/$defs/c~0d", ROOT["$defs"]["c~d"]),
    ("#/$defs/e%20f", ROOT["$defs"]["e f"]),
    ("#/properties/files/items", FILE),
    ("#/properties/files/items/properties/size", {"type": "integer"}),
    ("#/properties/choice/anyOf/1", {"type": "integer", "minimum": 1}),
])
def test_resolve_pointer(ref, expected):
    assert resolve_pointer(ROOT, ref) == expected


@pytest.mark.parametrize("ref", [
    "#/properties/missing",
    "#/properties/choice/anyOf/5",
    "#/properties/choice/anyOf/x",
    "#/properties/files/type/deeper",
    "other.json#/definitions/Unit",
    "#plain-name",
])
def test_resolve_pointer_invalid(ref):
    with pytest.raises(UnresolvableRefError):
        resolve_pointer(ROOT, ref)


def test_unresolvable_ref_is_value_error():
    assert issubclass(UnresolvableRefError, ValueError)


def test_resolve_schema_deep_ref():
    schema = Schema(ROOT)
    assert schema.resolve_schema({"$ref": "#/properties/files/items"}) == FILE


def test_resolve_schema_deep_ref_siblings_win():
    schema = Schema(ROOT)
    resolved = schema.resolve_schema({"$ref": "#/properties/files/items", "title": "Backup"})
    assert resolved == {**FILE, "title": "Backup"}


def test_resolve_schema_chained_refs():
    """``$defs/Alias`` is itself a deep reference."""
    schema = Schema(ROOT)
    assert schema.resolve_schema({"$ref": "#/$defs/Alias"}) == FILE


def test_resolve_schema_cycle_does_not_hang():
    schema = Schema({"$defs": {"A": {"$ref": "#/$defs/B"}, "B": {"$ref": "#/$defs/A"}}})
    assert "$ref" in schema.resolve_schema({"$ref": "#/$defs/A"})


def test_resolve_schema_ref_to_non_schema():
    schema = Schema(ROOT)
    with pytest.raises(UnresolvableRefError):
        schema.resolve_schema({"$ref": "#/properties/files/type"})


def test_compute_defaults_deep_ref():
    root = {"type": "object", "properties": {
        "main": {"type": "object", "properties": {"n": {"type": "integer", "default": 3}}},
        "copy": {"$ref": "#/properties/main"},
    }}
    assert Schema(root).compute_defaults(root) == {"main": {"n": 3}, "copy": {"n": 3}}


def test_sub_schema_validates_against_root():
    """A sub-schema with references into its root is validated with the root's references."""
    root = Schema(ROOT)
    sub = Schema({"type": "object", "properties": {"x": {"$ref": "#/properties/files/items"}}}, root=ROOT)
    assert sub.is_valid_data({"x": {"name": "a", "size": 1}})
    assert not sub.is_valid_data({"x": {"name": "a", "size": "big"}})
    assert root.is_valid_data({"backup": {"size": 2}})
    assert not root.is_valid_data({"backup": {"size": "2"}})
