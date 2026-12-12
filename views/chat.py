"""Chat page: report and manage incidents in natural language."""
import streamlit as st

from agent import chat
from styles import greeting

QUICK_STARTS = [
    ("💧 Report a leak", "The AC in Room 204, Block A, 2nd floor is leaking water onto the carpet"),
    ("⚡ Report an emergency", "There are sparks coming from a socket near the pantry on floor 3"),
    ("📋 Open high-priority", "Show me all open high-priority incidents"),
    ("🔎 Check a status", "What's the status of INC-0001?"),
    ("✅ Resolve an incident", "Mark INC-0001 as resolved, the technician fixed it"),
    ("🧭 What can you do?", "Hi, what can you help me with?"),
]

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    if st.button("＋  New conversation", width="stretch"):
        st.session_state.messages = []
        st.rerun()
    st.toggle("Show database actions", value=False, key="show_actions",
              help="Show the tool calls and database results behind each answer")
    st.caption("Use **Dashboard** above to browse, filter and edit all incidents.")


def render_actions(actions):
    if not actions or not st.session_state.get("show_actions"):
        return
    with st.expander(f"Database actions ({len(actions)})"):
        for a in actions:
            ok = "error" not in a["result"]
            st.markdown(f"{'✅' if ok else '⚠️'} `{a['tool']}`")
            st.json({"arguments": a["args"], "result": a["result"]}, expanded=False)


if not st.session_state.messages:
    greeting("How can I help with your facility today?",
             "Report a problem, check an incident, or update its status.")
    cols = st.columns(3)
    for i, (label, text) in enumerate(QUICK_STARTS):
        if cols[i % 3].button(label, key=f"qs_{i}", width="stretch", help=text):
            st.session_state.pending = text
            st.rerun()

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        render_actions(m.get("actions"))

prompt = st.chat_input("Describe an issue or ask about an incident...")
prompt = prompt or st.session_state.pop("pending", None)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                reply, actions = chat(history)
            except Exception as e:
                reply, actions = f"⚠️ Couldn't reach the AI service or database: `{e}`", []
        st.markdown(reply)
        render_actions(actions)
    st.session_state.messages.append({"role": "assistant", "content": reply, "actions": actions})
    st.rerun()