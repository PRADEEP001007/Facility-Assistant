"""Dashboard: search, filter and update incidents stored in MongoDB."""
import pandas as pd
import streamlit as st

import db
from classifier import TEAMS

st.set_page_config(page_title="Incident Dashboard", page_icon="📊", layout="wide")
st.title("📊 Incident Dashboard")

try:
    all_docs = db.find_incidents(limit=None)
except Exception as e:
    st.error(f"Can't connect to the database: {e}")
    st.stop()

# --- Summary metrics ---------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total incidents", len(all_docs))
c2.metric("Open / In progress", sum(d["status"] in ("Open", "In Progress") for d in all_docs))
c3.metric("Critical (active)", sum(d["priority"] == "Critical" and d["status"] not in ("Resolved", "Closed") for d in all_docs))
c4.metric("Resolved / Closed", sum(d["status"] in ("Resolved", "Closed") for d in all_docs))

# --- Filters -----------------------------------------------------------------
st.subheader("Find incidents")
f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
search = f1.text_input("Search", placeholder="ID, location, description...")
status = f2.multiselect("Status", db.STATUSES)
priority = f3.multiselect("Priority", db.PRIORITIES)
team = f4.multiselect("Team", TEAMS)

docs = db.find_incidents(status or None, priority or None, team or None, search or None, limit=None)

if not docs:
    st.info("No incidents match these filters. Clear a filter, or report an issue from the chat page.")
    st.stop()

df = pd.DataFrame(docs)
cols = ["incident_id", "issue_type", "location", "description", "priority",
        "assigned_team", "status", "reported_by", "created_at", "updated_at"]
df = df[[c for c in cols if c in df.columns]]
for c in ("created_at", "updated_at"):
    if c in df:
        df[c] = pd.to_datetime(df[c]).dt.strftime("%d %b %Y, %H:%M")

st.dataframe(df, use_container_width=True, hide_index=True,
             column_config={"incident_id": "ID", "issue_type": "Type", "assigned_team": "Team",
                            "reported_by": "Reported by", "created_at": "Created", "updated_at": "Updated"})

left, right = st.columns(2)
with left:
    st.caption("By priority")
    st.bar_chart(df["priority"].value_counts().reindex(db.PRIORITIES, fill_value=0))
with right:
    st.caption("By team")
    st.bar_chart(df["assigned_team"].value_counts())

# --- Update an incident ------------------------------------------------------
st.subheader("Update an incident")
selected = st.selectbox("Incident", [d["incident_id"] for d in docs])
current = next(d for d in docs if d["incident_id"] == selected)

with st.form("update_form"):
    u1, u2, u3 = st.columns(3)
    new_status = u1.selectbox("Status", db.STATUSES, index=db.STATUSES.index(current["status"]))
    new_priority = u2.selectbox("Priority", db.PRIORITIES, index=db.PRIORITIES.index(current["priority"]))
    team_options = sorted(set(TEAMS) | {current["assigned_team"]})
    new_team = u3.selectbox("Team", team_options, index=team_options.index(current["assigned_team"]))
    note = st.text_input("Note (optional)")
    if st.form_submit_button("Save changes"):
        changes = {k: v for k, v in {"status": new_status, "priority": new_priority,
                                     "assigned_team": new_team}.items() if v != current.get(k)}
        if changes or note:
            db.modify_incident(selected, changes, note or None, by="dashboard")
            st.success(f"Saved changes to {selected}")
            st.rerun()
        else:
            st.info("Nothing changed.")

with st.expander(f"History for {selected}"):
    for h in reversed(current.get("history", [])):
        line = f"**{pd.to_datetime(h['at']).strftime('%d %b %Y, %H:%M')}**, {h['change']} ({h.get('by', '')})"
        st.markdown(line + (f"  \n_{h['note']}_" if h.get("note") else ""))
