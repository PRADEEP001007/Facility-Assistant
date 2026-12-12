"""Tools the LLM can call. Each one runs a real database operation."""
import db
from classifier import ISSUE_TYPES, TEAMS, classify



def _opt(schema: dict) -> dict:
    """Optional field: the model may send null instead of leaving it out."""
    schema = dict(schema)
    schema["type"] = [schema["type"], "null"]
    if "enum" in schema:
        schema["enum"] = list(schema["enum"]) + [None]
    return schema

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "create_incident",
            "description": "Create a new facility incident. Only call once you know the issue type, a specific location, and a description.",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_type": {"type": "string", "enum": ISSUE_TYPES},
                    "location": {"type": "string", "description": "Building, floor, room or area, e.g. 'Block A, Floor 2, Room 204'"},
                    "description": {"type": "string", "description": "Clear summary of the problem in the user's words"},
                    "priority": {"type": "string", "enum": db.PRIORITIES, "description": "Your suggested priority"},
                    "reported_by": _opt({"type": "string", "description": "Reporter's name if they gave it"}),
                },
                "required": ["issue_type", "location", "description", "priority"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_incident",
            "description": "Fetch one incident by its ID, e.g. INC-0007.",
            "parameters": {
                "type": "object",
                "properties": {"incident_id": {"type": "string"}},
                "required": ["incident_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_incidents",
            "description": "Search or list incidents, optionally filtered by status, priority, team, or free text (location, description, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": _opt({"type": "string", "enum": db.STATUSES}),
                    "priority": _opt({"type": "string", "enum": db.PRIORITIES}),
                    "team": _opt({"type": "string", "enum": TEAMS}),
                    "search": _opt({"type": "string"}),
                    "limit": _opt({"type": "integer"}),
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_incident",
            "description": "Update an existing incident's status, priority, team, or add a note.",
            "parameters": {
                "type": "object",
                "properties": {
                    "incident_id": {"type": "string"},
                    "status": _opt({"type": "string", "enum": db.STATUSES}),
                    "priority": _opt({"type": "string", "enum": db.PRIORITIES}),
                    "assigned_team": _opt({"type": "string", "enum": TEAMS}),
                    "note": _opt({"type": "string"}),
                },
                "required": ["incident_id"],
            },
        },
    },
]


def _brief(doc: dict) -> dict:
    keep = ["incident_id", "issue_type", "location", "description", "priority",
            "assigned_team", "status", "created_at", "updated_at"]
    return {k: doc.get(k) for k in keep}


def create_incident(issue_type, location, description, priority="Medium", reported_by=None):
    if not location or len(location.strip()) < 3:
        return {"error": "Location is missing or too vague. Ask the user for the exact location."}
    result = classify(issue_type, description, priority)
    doc = db.insert_incident({
        "issue_type": result["issue_type"],
        "location": location.strip(),
        "description": description.strip(),
        "priority": result["priority"],
        "assigned_team": result["assigned_team"],
        "classification_reason": result["classification_reason"],
        "reported_by": reported_by or "Anonymous",
    })
    return {"success": True, "incident": _brief(doc),
            "classification_reason": result["classification_reason"]}


def get_incident(incident_id):
    doc = db.find_incident(incident_id)
    if not doc:
        return {"error": f"No incident found with ID {incident_id}"}
    doc["history"] = doc.get("history", [])[-5:]
    return {"success": True, "incident": doc}


def list_incidents(status=None, priority=None, team=None, search=None, limit=10):
    docs = db.find_incidents(status, priority, team, search, limit=min(limit or 10, 25))
    return {"success": True, "count": len(docs), "incidents": [_brief(d) for d in docs]}


def update_incident(incident_id, status=None, priority=None, assigned_team=None, note=None):
    if not db.find_incident(incident_id):
        return {"error": f"No incident found with ID {incident_id}"}
    changes = {"status": status, "priority": priority, "assigned_team": assigned_team}
    doc = db.modify_incident(incident_id, changes, note)
    if not doc:
        return {"error": "Nothing to update. Ask the user what should change."}
    return {"success": True, "incident": _brief(doc)}


TOOL_FUNCTIONS = {
    "create_incident": create_incident,
    "get_incident": get_incident,
    "list_incidents": list_incidents,
    "update_incident": update_incident,
}


def run_tool(name: str, args: dict) -> dict:
    fn = TOOL_FUNCTIONS.get(name)
    if not fn:
        return {"error": f"Unknown tool {name}"}
    args = {k: v for k, v in (args or {}).items() if v is not None}
    try:
        return fn(**args)
    except TypeError as e:
        return {"error": f"Bad arguments for {name}: {e}"}
    except Exception as e:
        return {"error": f"{name} failed: {e}"}
