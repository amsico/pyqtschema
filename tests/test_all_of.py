"""`allOf`: the branches are merged into one node for rendering."""
from pyqtschema.schema import Schema

DEFS = {
    "definitions": {
        "Named": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        "Aged": {"type": "object", "properties": {"age": {"type": "integer", "minimum": 0}},
                 "required": ["age"]},
    }
}


def test_merge_refs_and_inline():
    schema = Schema({**DEFS, "type": "object", "properties": {
        "person": {"title": "Person", "allOf": [
            {"$ref": "#/definitions/Named"},
            {"$ref": "#/definitions/Aged"},
            {"properties": {"age": {"maximum": 150}, "email": {"type": "string"}}},
        ]}}})
    merged = schema.resolve_schema(schema.schema["properties"]["person"])
    assert merged["title"] == "Person"
    assert merged["type"] == "object"
    assert list(merged["properties"]) == ["name", "age", "email"]
    assert merged["required"] == ["name", "age"]
    # a property defined by several branches is merged lazily
    assert schema.resolve_schema(merged["properties"]["age"]) == {"type": "integer", "minimum": 0, "maximum": 150}
    assert schema.compute_defaults(schema.schema) == {"person": {"name": None, "age": None, "email": None}}


def test_merge_bounds_types_enum():
    schema = Schema({"allOf": [
        {"type": ["number", "string"], "minimum": 1, "maximum": 10, "enum": [1, 2, 3]},
        {"type": "integer", "minimum": 2, "maximum": 20, "enum": [2, 3, 4]},
    ]})
    assert schema.resolve_schema(schema.schema) == {
        "type": "integer", "minimum": 2, "maximum": 10, "enum": [2, 3]}


def test_own_keys_win_and_single_branch():
    schema = Schema({**DEFS, "allOf": [{"$ref": "#/definitions/Aged"}], "title": "X",
                     "default": {"age": 3}})
    merged = schema.resolve_schema(schema.schema)
    assert merged["title"] == "X"
    assert merged["properties"] == {"age": {"type": "integer", "minimum": 0}}
    assert schema.compute_defaults(schema.schema) == {"age": 3}


def test_nested_all_of():
    schema = Schema({"allOf": [{"allOf": [{"type": "string"}, {"minLength": 2}]}, {"maxLength": 5}]})
    assert schema.resolve_schema(schema.schema) == {"type": "string", "minLength": 2, "maxLength": 5}
