from pyqtschema import build_example

PATH = {"type": "string", "format": "path"}

schema = {
    "title": "Inputs",
    "type": "object",
    "properties": {
        "single": {"title": "Single", **PATH},
        # default: one row (and one dialog) per file
        "few": {"title": "Few", "type": "array", "items": PATH, "default": []},
        # one multi-selection dialog for any number of files (ui:widget "filepaths")
        "many": {"title": "Many", "type": "array", "items": PATH, "default": []},
    },
    "required": ["single"],
}

if __name__ == '__main__':
    build_example(schema, ui_schema={"many": {"ui:widget": "filepaths"}})
