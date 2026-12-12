"""Dashboard: search, filter and update incidents stored in MongoDB."""
import pandas as pd
import streamlit as st

import db
from classifier import TEAMS
from styles import PRIORITY_ICON, STATUS_ICON, hero, section, stat_card

hero("Incident <span>Dashboard</span>",
     "Live view of every facility incident, straight from the database.")

try:
    all_docs = db.find_incidents(limit=None)
except Exception as e:
    st.error(f"Can't connect to the database: {e}")
    st.stop()

active = [d for d in all_docs if d["status"] not in ("Resolved", "Closed")]
c1, c2, c3, c4 = st.columns(4)
stat_card(c1, "Total incidents", len(all_docs), "#3b82f6")
stat_card(c2, "Active", len(active), "#a855f7")
stat_card(c3, "Critical (active)", sum(d["priority"] == "Critical" for d in active), "#ef4444")
stat_card(c4, "Resolved / Closed", len(all_docs) - len(active), "#22c55e")

# --- Filters -----------------------------------------------------------------
section("🔎 Find incidents")
with st.container(border=True):
    f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
    search = f1.text_input("Search", placeholder="ID, location, description...")
    status = f2.multiselect("Status", db.STATUSES)
    priority = f3.multiselect("Priority", db.PRIORITIES)
    team = f4.multiselect("Team", TEAMS)

docs = db.find_incidents(status or None, priority or None, team or None, search or None, limit=None)

if not docs:
    st.info("No incidents match these filters. Clear a filter, or report an issue from the Assistant page.")
    st.stop()

df = pd.DataFrame(docs)
table = pd.DataFrame({
    "ID": df["incident_id"],
    "Priority": df["priority"].map(lambda p: f"{PRIORITY_ICON.get(p, '')} {p}"),
    "Status": df["status"].map(lambda s: f"{STATUS_ICON.get(s, '')} {s}"),
    "Type": df["issue_type"],
    "Location": df["location"],
    "Description": df["description"],
    "Team": df["assigned_team"],
    "Reported by": df.get("reported_by", ""),
    "Created": pd.to_datetime(df["created_at"]).dt.strftime("%d %b %Y, %H:%M"),
})
st.caption(f"Showing {len(table)} of {len(all_docs)} incidents")
st.dataframe(table, width="stretch", hide_index=True,
             column_config={"Description": st.column_config.TextColumn(width="large")})

# --- Charts ------------------------------------------------------------------
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**By priority**")
        st.bar_chart(df["priority"].value_counts().reindex(db.PRIORITIES, fill_value=0),
                     color="#C96442", height=240)
with right:
    with st.container(border=True):
        st.markdown("**By team**")
        st.bar_chart(df["assigned_team"].value_counts(), color="#8A9A7B", height=240,
                     horizontal=True)

# --- Update an incident ------------------------------------------------------
section("✏️ Update an incident")
with st.container(border=True):
    selected = st.selectbox(
        "Incident", [d["incident_id"] for d in docs],
        format_func=lambda i: f"{i} · {next(d['location'] for d in docs if d['incident_id'] == i)}",
    )
    current = next(d for d in docs if d["incident_id"] == selected)
    st.markdown(f"{PRIORITY_ICON.get(current['priority'], '')} **{current['priority']}** · "
                f"{STATUS_ICON.get(current['status'], '')} {current['status']} · "
                f"{current['assigned_team']}  \n_{current['description']}_")

    with st.form("update_form", border=False):
        u1, u2, u3 = st.columns(3)
        new_status = u1.selectbox("Status", db.STATUSES, index=db.STATUSES.index(current["status"]))
        new_priority = u2.selectbox("Priority", db.PRIORITIES, index=db.PRIORITIES.index(current["priority"]))
        team_options = sorted(set(TEAMS) | {current["assigned_team"]})
        new_team = u3.selectbox("Team", team_options, index=team_options.index(current["assigned_team"]))
        note = st.text_input("Note (optional)", placeholder="e.g. Technician assigned, parts ordered")
        if st.form_submit_button("💾 Save changes", type="primary"):
            changes = {k: v for k, v in {"status": new_status, "priority": new_priority,
                                         "assigned_team": new_team}.items() if v != current.get(k)}
            if changes or note:
                db.modify_incident(selected, changes, note or None, by="dashboard")
                st.toast(f"Saved changes to {selected}", icon="✅")
                st.rerun()
            else:
                st.info("Nothing changed.")

    with st.expander(f"🕒 History for {selected}"):
        for h in reversed(current.get("history", [])):
            when = pd.to_datetime(h["at"]).strftime("%d %b %Y, %H:%M")
            st.markdown(f"**{when}** · {h['change']} _({h.get('by', '')})_"
                        + (f"  \n> {h['note']}" if h.get("note") else ""))