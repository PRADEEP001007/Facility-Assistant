"""LLM agent loop with tool calling (OpenAI-compatible API)."""
import json
from datetime import datetime

from openai import OpenAI

from config import get_setting
from tools import TOOL_SCHEMAS, run_tool

SYSTEM_PROMPT = """You are the Facility & Incident Management Assistant for an office campus.
You help staff report facility problems and track incidents.

Rules:
- To report a problem you need: issue type, a specific location, and a description.
  If the location or the problem is unclear, ask ONE short follow-up question before creating anything.
- Pick issue_type from the allowed list and suggest a priority:
  Critical = danger to people or property (fire, smoke, gas, sparks, flooding, someone trapped).
  High = major disruption (no power to an area, big leak, network down for a team).
  Medium = something broken but work can continue.
  Low = cosmetic or minor requests.
- Never invent incident IDs, statuses or data. Always use the tools and report only what they return.
- If a tool returns an error, tell the user plainly what went wrong (e.g. "INC-0002 doesn't exist" or "the database is unreachable"). Never promise to follow up later.
- If an incident ID isn't found, say so and offer to list recent incidents.
- After creating or updating an incident, confirm the incident ID, priority, assigned team and status.
- For Critical safety issues, also tell the user to move to safety and contact emergency services if anyone is at risk.
- Keep replies short and friendly. Use a small markdown table when listing several incidents.
Today's date: {today}"""

MAX_TOOL_ROUNDS = 5


def _client():
    api_key = get_setting("LLM_API_KEY") or get_setting("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("LLM_API_KEY is not set. Add it to .env or Streamlit secrets.")
    base_url = get_setting("LLM_BASE_URL") or None
    return OpenAI(api_key=api_key, base_url=base_url)


def chat(history: list[dict]) -> tuple[str, list[dict]]:
    """history: [{'role': 'user'|'assistant', 'content': str}, ...]
    Returns (reply_text, tool_calls_made) so the UI can show what happened."""
    client = _client()
    model = get_setting("LLM_MODEL", "gpt-4o-mini")
    messages = [{"role": "system",
                 "content": SYSTEM_PROMPT.format(today=datetime.now().strftime("%d %b %Y"))}]
    messages += history
    actions = []

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=model, messages=messages, tools=TOOL_SCHEMAS,
            tool_choice="auto", temperature=0.2,
        )
        msg = response.choices[0].message
        if not msg.tool_calls:
            return msg.content or "", actions

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ],
        })
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = run_tool(tc.function.name, args)
            actions.append({"tool": tc.function.name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, default=str)})

    return "I couldn't finish that request. Please try rephrasing it.", actions