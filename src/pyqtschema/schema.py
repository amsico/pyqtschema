"""JSON-schema handling (Qt-free).

* :class:`Schema` - validation, reference resolution and default values.
* :func:`normalize_schema` - mark nullable fields (``Optional`` in pydantic)
  with ``x-nullable``; they are rendered with a checkbox for ``None``.
* :func:`nullable_inner` - the editable (non-null) part of a nullable field.
* :func:`translate_schema` - apply a translator to ``title``/``description``.
"""
import logging
from copy import deepcopy
from pathlib import Path
from json import load
from typing import Any, Callable, Dict, Optional
from urllib.parse import unquote

from jsonschema.validators import validator_for

logger = logging.getLogger(__name__)

#: A JSON-schema node as plain dict: either the root schema or any
#: sub-schema of it (a property, an ``items`` entry, an ``anyOf`` branch, ...).
#: A node may be a local reference ``{"$ref": "#/<json-pointer>", ...}`` into the
#: root schema - typically ``#/definitions/<name>`` or ``#/$defs/<name>``, but any
#: JSON pointer works (``#/properties/files/items``, ``#/anyOf/0``, ``#``); keys
#: next to ``$ref`` (``title``, ``description``, ``default``, ...) are called siblings.
SchemaNode = Dict[str, Any]

#: schema-keyword marking a node as nullable (set by :func:`normalize_schema`):
#: the node accepts ``null`` and is rendered with a checkbox for ``None``
NULLABLE_KEY = "x-nullable"

#: keywords applying to every type: a branch with one of them cannot be merged
#: into a ``"type": [<type>, "null"]``-list without changing the meaning
_ALL_TYPE_KEYWORDS = ("enum", "const", "$ref", "anyOf", "oneOf", "allOf", "not", "if")

#: lower bounds: the strictest (largest) value wins when merging ``allOf``
_MERGE_MAX = ("minimum", "exclusiveMinimum", "minLength", "minItems", "minProperties")
#: upper bounds: the strictest (smallest) value wins when merging ``allOf``
_MERGE_MIN = ("maximum", "exclusiveMaximum", "maxLength", "maxItems", "maxProperties")


def validate_schema_definition(schema: Dict):
    """ TODO: validate the schema itself """


def schema_from_json(path: Path):
    with open(path, 'r') as _input:
        schema = load(_input)
    validate_schema_definition(schema)
    return schema


def is_ref(schema: dict):
    return '$ref' in schema


class UnresolvableRefError(ValueError):
    """A ``$ref`` that cannot be resolved within the root schema."""


def resolve_pointer(document: Any, ref: str) -> Any:
    """Resolve the local reference ``ref`` (``#`` + JSON pointer, RFC 6901) in ``document``.

    ``#`` is the document itself, ``#/properties/files/items`` walks through
    the keys (list entries by index).  ``~1``/``~0`` (escaped ``/``/``~``) and
    percent-encoding are decoded.  External references (``other.json#/...``)
    and plain-name fragments (``#foo``) are not supported.
    """
    if not isinstance(ref, str) or not ref.startswith('#'):
        raise UnresolvableRefError(f"unsupported $ref {ref!r}: only local references ('#/...') are supported")
    pointer = unquote(ref[1:])
    if pointer == '':
        return document
    if not pointer.startswith('/'):
        raise UnresolvableRefError(f"unsupported $ref {ref!r}: the fragment must be a JSON pointer ('#/...')")

    node = document
    for token in pointer[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        try:
            if isinstance(node, list):
                node = node[int(token)]
            elif isinstance(node, dict):
                node = node[token]
            else:
                raise KeyError(token)
        except (KeyError, IndexError, ValueError):
            raise UnresolvableRefError(f"unresolvable $ref {ref!r}: {token!r} not found") from None
    return node


class Schema:
    """ Combines schema-related functionality

    ``root``: the document ``$ref`` s are resolved against (default: ``schema``
    itself).  Pass it for a sub-schema that still contains references into
    its root schema (e.g. an ``anyOf``-branch).
    """

    def __init__(self, schema: Dict, validator_cls=None, root: Optional[Dict] = None):
        self.schema: Dict = schema
        self.root: Dict = schema if root is None else root

        if validator_cls is None:
            validator_cls = validator_for(self.root)
        self.validator_cls = validator_cls
        self.check_schema()

    def check_schema(self):
        self.validator_cls.check_schema(self.schema)

    def is_valid_data(self, data):
        try:
            return self.validator().is_valid(data)
        except Exception:
            return False

    def validator(self, schema: Dict = None):
        """ a validator for ``schema`` (default: this schema) resolving ``$ref`` s against the root """
        if schema is None:
            schema = self.schema
        validator = self.validator_cls(self.root)
        return validator if schema is self.root else validator.evolve(schema=schema)

    def resolve_schema(self, schema: SchemaNode) -> SchemaNode:
        """ resolve a reference node to the definition it points to

        Siblings of ``$ref`` take precedence over the referenced definition.
        Nested references are followed (cycle-guarded); a node without
        ``$ref`` is returned unchanged.
        """
        seen = set()
        while is_ref(schema):
            ident = schema['$ref']
            if ident in seen:
                break
            seen.add(ident)
            target = resolve_pointer(self.root, ident)
            if not isinstance(target, dict):
                raise UnresolvableRefError(f"$ref {ident!r} does not point to a schema (got {type(target).__name__})")
            siblings = {k: v for k, v in schema.items() if k != '$ref'}
            schema = {**target, **siblings} if siblings else target

        if isinstance(schema, dict) and isinstance(schema.get('allOf'), list):
            schema = self._merge_all_of(schema)

        return schema

    def _merge_all_of(self, schema: SchemaNode) -> SchemaNode:
        """ merge the branches of ``allOf`` into a single node (for rendering)

        Each branch is resolved first (references, nested ``allOf``).  Keys of
        the node itself (``title``, ``default``, ...) take precedence over the
        branches.  ``properties``/``required`` are united, bounds are
        tightened, ``enum``/``type`` are intersected; a property (or
        ``items``) defined by several branches becomes an ``allOf`` of its
        definitions and is merged lazily when its widget is created.  Any
        other conflicting keyword: the first branch wins.

        Validation is not affected - it always uses the original schema.
        """
        merged: SchemaNode = {}
        for branch in schema['allOf']:
            if isinstance(branch, dict):
                _merge_into(merged, self.resolve_schema(branch))
        own = {k: v for k, v in schema.items() if k != 'allOf'}
        _merge_into(merged, own, override=True)
        return merged

    def definitions(self):
        return self.schema.get('definitions', {})

    @staticmethod
    def _enum_defaults(schema):
        try:
            return schema["enum"][0]
        except IndexError:
            return None

    def _object_defaults(self, schema):
        return {k: self.compute_defaults(s) for k, s in schema.get("properties", {}).items()}

    def _any_of_defaults(self, schema, definitions: Dict = None):
        out = [self.compute_defaults(s) for s in schema["anyOf"]]
        return out

    def _array_defaults(self, schema):
        # be robust against a missing 'items' key (arrays without an
        # item-schema): fall back to an empty array-default instead of a KeyError
        items_schema = schema.get('items')
        if not isinstance(items_schema, list):
            return []
        return [self.compute_defaults(s) for s in items_schema]

    def compute_defaults(self, schema):
        schema = self.resolve_schema(schema)

        if "default" in schema:
            return schema["default"]

        if schema.get(NULLABLE_KEY):
            # nullable without default: starts as None (checkbox unchecked)
            return None

        if 'anyOf' in schema:
            return self._any_of_defaults(schema)

        if "enum" in schema:
            return self._enum_defaults(schema)

        schema_type = schema.get("type")

        if schema_type == "object":
            return self._object_defaults(schema)

        elif schema_type == "array":
            return self._array_defaults(schema)

        return None


def _merge_into(merged: SchemaNode, branch: SchemaNode, override: bool = False) -> None:
    """ merge ``branch`` into ``merged`` (in place), see :meth:`Schema._merge_all_of`

    ``override``: plain keywords of ``branch`` replace those of ``merged``
    (used for the keys next to ``allOf``).
    """
    for key, value in branch.items():
        if key not in merged:
            merged[key] = deepcopy(value)
            continue
        current = merged[key]
        if current == value:
            continue

        if key == 'properties' and isinstance(current, dict) and isinstance(value, dict):
            for name, sub in value.items():
                merged[key][name] = {'allOf': [current[name], sub]} if name in current else deepcopy(sub)
        elif key == 'required' and isinstance(current, list) and isinstance(value, list):
            merged[key] = current + [r for r in value if r not in current]
        elif key in ('items', 'additionalProperties') and isinstance(current, dict) and isinstance(value, dict):
            merged[key] = {'allOf': [current, deepcopy(value)]}
        elif key == 'additionalProperties' and False in (current, value):
            merged[key] = False
        elif key in _MERGE_MAX and _is_number(current) and _is_number(value):
            merged[key] = max(current, value)
        elif key in _MERGE_MIN and _is_number(current) and _is_number(value):
            merged[key] = min(current, value)
        elif key == 'enum' and isinstance(current, list) and isinstance(value, list):
            merged[key] = [v for v in current if v in value]
        elif key == 'type':
            merged[key] = _intersect_types(current, value)
        elif override:
            merged[key] = deepcopy(value)
        elif key in ('anyOf', 'oneOf', 'not', 'if', 'pattern', 'const', 'format'):
            logger.warning("allOf: conflicting %r in several branches is not supported for rendering; "
                           "the first one is used (validation still checks all of them)", key)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _intersect_types(current, value):
    first = [current] if isinstance(current, str) else list(current)
    second = [value] if isinstance(value, str) else list(value)
    if 'number' in first and 'integer' in second:
        first.append('integer')
    if 'number' in second and 'integer' in first:
        second.append('integer')
    common = [t for t in first if t in second]
    if not common:
        logger.warning("allOf: the branches have no common type (%r, %r); using %r", current, value, current)
        return current
    return common[0] if len(common) == 1 else common


Translator = Callable[[str], str]


def normalize_schema(schema: SchemaNode) -> SchemaNode:
    """Deep-copy ``schema`` and mark nullable constructs with ``x-nullable``.

    A nullable node keeps accepting ``null`` (validation is unchanged); the
    widget-builder renders it with a checkbox for ``None`` around the widget
    of its editable part (see :func:`nullable_inner`):

    * ``"type": ["string", "null"]`` is marked; a pure ``["null"]`` falls back
      to ``"string"`` (nothing else to edit).
    * ``anyOf``/``oneOf`` with ``{"type": "null"}``-alternatives (pydantic:
      ``int | None``) are marked.  A single remaining alternative with a plain
      ``type`` is merged into a ``type``-list (``{"type": ["integer", "null"],
      "minimum": 0}``) - equivalent, but the validation-errors name the
      violated keyword instead of "not valid under any of the given schemas".
      Keys of the node itself (``title``, ``default``, ...) are kept.
    """
    out = deepcopy(schema)
    _walk(out, _normalize_node)
    return out


def translate_schema(schema: SchemaNode, translator: Optional[Translator]) -> SchemaNode:
    """Deep-copy ``schema`` and translate every ``title``/``description``."""
    out = deepcopy(schema)
    if translator is None:
        return out

    def _translate(node: SchemaNode) -> None:
        for key in ("title", "description"):
            value = node.get(key)
            if isinstance(value, str):
                node[key] = translator(value)

    _walk(out, _translate)
    return out


def _walk(node, visit: Callable[[SchemaNode], None]) -> None:
    if isinstance(node, dict):
        for child in list(node.values()):
            _walk(child, visit)
        visit(node)
    elif isinstance(node, list):
        for child in node:
            _walk(child, visit)


def _is_null(alt) -> bool:
    return isinstance(alt, dict) and alt.get("type") == "null"


def _normalize_node(node: SchemaNode) -> None:
    raw = node.get("type")
    if isinstance(raw, list) and "null" in raw:
        non_null = [t for t in raw if t != "null"]
        if non_null:
            node[NULLABLE_KEY] = True
        else:
            node["type"] = "string"

    for key in ("anyOf", "oneOf"):
        alts = node.get(key)
        if not isinstance(alts, list) or not any(_is_null(alt) for alt in alts):
            continue
        kept = [alt for alt in alts if not _is_null(alt)]
        if not kept or any(alt == {} for alt in kept):
            # nothing left, or an unrestricted branch (`Optional[Any]`): the node
            # accepts any value - including null, no checkbox needed
            node.pop(key)
            continue
        node[NULLABLE_KEY] = True
        branch = kept[0]
        if (len(kept) == 1 and isinstance(branch, dict) and isinstance(branch.get("type"), str)
                and not any(k in branch for k in _ALL_TYPE_KEYWORDS) and "type" not in node):
            node.pop(key)
            for k, v in branch.items():
                node.setdefault(k, v)
            node["type"] = [branch["type"], "null"]


def is_nullable(node: SchemaNode) -> bool:
    """Whether ``node`` was marked nullable by :func:`normalize_schema`."""
    return isinstance(node, dict) and node.get(NULLABLE_KEY) is True


def nullable_inner(node: SchemaNode) -> SchemaNode:
    """The editable part of a nullable node: ``null`` removed.

    ``{"type": ["integer", "null"], "minimum": 0}`` -> ``{"type": "integer", "minimum": 0}``;
    ``{"anyOf": [{"$ref": ...}, {"type": "null"}], "title": "X"}`` -> ``{"$ref": ..., "title": "X"}``.
    A ``default`` of ``None`` is dropped (the inner widget starts with its own default).
    """
    inner = {k: v for k, v in node.items() if k != NULLABLE_KEY}
    if "default" in inner and inner["default"] is None:
        inner.pop("default")

    raw = inner.get("type")
    if isinstance(raw, list):
        non_null = [t for t in raw if t != "null"]
        inner["type"] = non_null[0] if len(non_null) == 1 else non_null

    for key in ("anyOf", "oneOf"):
        alts = inner.get(key)
        if not isinstance(alts, list):
            continue
        kept = [alt for alt in alts if not _is_null(alt)]
        if len(kept) == 1 and isinstance(kept[0], dict):
            inner.pop(key)
            for k, v in kept[0].items():
                inner.setdefault(k, v)
        else:
            inner[key] = kept
    return inner
