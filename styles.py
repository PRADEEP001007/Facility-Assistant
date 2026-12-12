"""Shared look and feel: warm, calm, chat-first design."""
import streamlit as st

PRIORITY_ICON = {"Critical": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}
STATUS_ICON = {"Open": "🔵", "In Progress": "🟣", "On Hold": "⏸️", "Resolved": "✅", "Closed": "⚫"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Inter:wght@400;500;600&display=swap');

:root {
    --bg: #FAF9F5; --panel: #FFFFFF; --side: #F3F1EA;
    --text: #3D3929; --muted: #7A776D; --line: #E6E2D8;
    --accent: #C96442; --accent-soft: rgba(201,100,66,0.08); --bubble: #EFEDE5;
}

/* Fonts: sans for interface, serif for reading */
html, body, button, input, textarea, label, [data-testid="stSidebar"] {
    font-family: 'Inter', system-ui, sans-serif;
}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {
    font-family: 'Lora', Georgia, serif; font-size: 1.04rem; line-height: 1.7; color: var(--text);
}
h1, h2, h3, h4, h5, .greeting, .page-title, .stat-value, .section-title {
    font-family: 'Lora', Georgia, serif !important; font-weight: 500; color: var(--text);
}

/* Layout: narrow centred column for chat, wide for the dashboard */
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 780px; padding-top: 2.5rem; }
[data-testid="stMain"]:has(.wide-page) .block-container { max-width: 1180px; }

/* Sidebar */
[data-testid="stSidebar"] { background: var(--side); border-right: 1px solid var(--line); }
[data-testid="stSidebarNavLink"] { border-radius: 10px; }

/* Empty-state greeting */
.greeting-wrap { text-align: center; margin: 9vh 0 30px; }
.greeting-mark { color: var(--accent); font-size: 2rem; line-height: 1; }
.greeting { font-size: 2.5rem; margin: 10px 0 6px; line-height: 1.2; }
.greeting-sub { color: var(--muted); font-size: 1rem; }

/* Chat messages: user in a soft bubble on the right, assistant as plain text */
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stChatMessage"] { background: transparent; padding: 4px 0; margin-bottom: 8px; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: var(--bubble); border-radius: 18px; padding: 10px 18px;
    margin-left: auto; width: fit-content; max-width: 82%;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {
    font-family: 'Inter', system-ui, sans-serif; font-size: 0.98rem;
}

/* Chat input */
[data-testid="stBottom"] > div { background: var(--bg); }
[data-testid="stChatInput"] {
    background: var(--panel); border: 1px solid var(--line); border-radius: 20px;
    box-shadow: 0 4px 18px rgba(61,57,41,0.06);
}
[data-testid="stChatInput"] button { background: var(--accent); color: #fff; border-radius: 10px; }

/* Buttons and chips */
.stButton > button {
    border-radius: 12px; border: 1px solid var(--line); background: var(--panel);
    color: var(--text); font-size: 0.9rem; transition: all .15s ease;
}
.stButton > button:hover { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }

/* Dashboard */
.page-title { font-size: 2.1rem; margin: 0; }
.page-title span { color: var(--accent); font-style: italic; }
.page-sub { color: var(--muted); margin: 4px 0 24px; }
.stat-card {
    background: var(--panel); border: 1px solid var(--line); border-radius: 14px;
    padding: 16px 18px; border-top: 3px solid var(--card-accent);
}
.stat-label { color: var(--muted); font-size: 0.82rem; font-weight: 500; }
.stat-value { font-size: 2.1rem; margin-top: 2px; }
.section-title { font-size: 1.25rem; margin: 26px 0 10px; }
[data-testid="stExpander"] details { border-radius: 12px; border-color: var(--line); }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def greeting(title: str, subtitle: str, mark: str = "✦"):
    st.markdown(
        f'<div class="greeting-wrap"><div class="greeting-mark">{mark}</div>'
        f'<div class="greeting">{title}</div><div class="greeting-sub">{subtitle}</div></div>',
        unsafe_allow_html=True,
    )


def hero(title_html: str, subtitle: str, pills=()):
    """Page header for wide pages such as the dashboard."""
    st.markdown(
        f'<div class="wide-page"></div><p class="page-title">{title_html}</p>'
        f'<div class="page-sub">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def stat_card(col, label: str, value, accent: str):
    col.markdown(
        f'<div class="stat-card" style="--card-accent:{accent}">'
        f'<div class="stat-label">{label}</div><div class="stat-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def section(title: str):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)