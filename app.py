"""Entry point: sets up the theme and the two pages (Assistant and Dashboard)."""
import streamlit as st

from styles import inject_css

st.set_page_config(page_title="Facility Assistant", page_icon="🛠️", layout="wide")
inject_css()

pages = [
    st.Page("views/chat.py", title="Assistant", icon="💬", default=True),
    st.Page("views/dashboard.py", title="Dashboard", icon="📊"),
]
st.navigation(pages).run()