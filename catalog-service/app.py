"""Lab 1 starter: reads work; students implement the three mutation routes.

Use one Waitress application thread. This intentionally process-local model is
not a concurrent or persistent storage implementation.
"""

from flask import Flask, jsonify, request
from werkzeug.exceptions import BadRequest

from stories import STORY, STORY_KEY

app = Flask(__name__)
items = {}
next_id = 1
WRITABLE_FIELDS = {"name", "status", "category"}


class InputError(Exception):
    """An HTTP error caused by a request, not by application state."""

    def __init__(self, code, message, status=400):
        self.code = code
        self.message = message
        self.status = status


def error(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(InputError)
def input_error(exc):
    return error(exc.code, exc.message, exc.status)


def parse_object():
    """Parse JSON and distinguish unsupported media from invalid JSON.

    Call this before validating fields. No state is modified here.
    """
    if not request.is_json:
        raise InputError("unsupported_media_type", "Send a JSON request body.", 415)
    try:
        data = request.get_json()
    except BadRequest:
        raise InputError("invalid_json", "The request body is not valid JSON.")
    if not isinstance(data, dict):
        raise InputError("invalid_object", "The JSON body must be an object.")
    return data


def validate_item(data):
    """Return the three validated, trimmed writable fields.

    Raises InputError on rejection. Does not change items or next_id.
    """
    if "id" in data:
        raise InputError("id_not_allowed", "Do not send an id; the service generates it.")
    missing = WRITABLE_FIELDS - data.keys()
    if missing:
        raise InputError("missing_field", "Missing field(s): " + ", ".join(sorted(missing)))
    extra = data.keys() - WRITABLE_FIELDS
    if extra:
        raise InputError("unknown_field", "Unknown field(s): " + ", ".join(sorted(extra)))
    for field in WRITABLE_FIELDS:
        if not isinstance(data[field], str):
            raise InputError("invalid_type", field + " must be a string.")

    name = data["name"].strip()
    status = data["status"].strip()
    category = data["category"].strip()

    if not name:
        raise InputError("invalid_name", "name must not be empty.")
    if not category:
        raise InputError("invalid_category", "category must not be empty.")
    if status not in STORY["statuses"]:
        raise InputError(
            "invalid_status",
            "status must be one of: " + ", ".join(STORY["statuses"]),
        )

    return {"name": name, "status": status, "category": category}


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "catalog-service", "story": STORY_KEY})


@app.get("/items")
def list_items():
    return jsonify([items[item_id] for item_id in sorted(items)])


@app.get("/items/<int:item_id>")
def get_item(item_id):
    if item_id not in items:
        return error("not_found", "No item has this ID.", 404)
    return jsonify(items[item_id])


@app.post("/items")
def create_item():
    global next_id
    data = validate_item(parse_object())
    item = {"id": next_id, **data}
    items[next_id] = item
    next_id += 1
    return jsonify(item), 201


@app.put("/items/<int:item_id>")
def replace_item(item_id):
    if item_id not in items:
        return error("not_found", "No item has this ID.", 404)
    data = validate_item(parse_object())
    items[item_id] = {"id": item_id, **data}
    return jsonify(items[item_id]), 200


@app.delete("/items/<int:item_id>")
def delete_item(item_id):
    if item_id not in items:
        return error("not_found", "No item has this ID.", 404)
    del items[item_id]
    return "", 204