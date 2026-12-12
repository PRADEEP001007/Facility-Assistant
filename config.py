"""Reads settings from Streamlit secrets (cloud) or a .env file (local)."""
import os
from dotenv import load_dotenv

load_dotenv()


def get_setting(key: str, default=None):
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass  # no secrets.toml locally - fall back to environment
    return os.getenv(key, default)