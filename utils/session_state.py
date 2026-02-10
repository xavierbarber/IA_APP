from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import streamlit as st


SHARED_DEFAULT = {
    "state_of_art": {},
    "dataset": None,
    "dictionary": None,
    "analysis_results": {},
    "article_sections": {},
}


def init_session_state() -> None:
    if "shared_data" not in st.session_state:
        st.session_state["shared_data"] = SHARED_DEFAULT.copy()
    st.session_state.setdefault("logs", [])
    st.session_state.setdefault("last_autosave", None)


def log_event(message: str) -> None:
    st.session_state["logs"].append(message)


def save_session_state(path: str | Path) -> Path:
    target = Path(path)
    serializable = {
        "shared_data": {
            **st.session_state.get("shared_data", {}),
        }
    }
    target.write_text(json.dumps(serializable, default=str, indent=2), encoding="utf-8")
    return target


def autosave_session_state() -> Path:
    temp_path = Path(tempfile.gettempdir()) / "ia_app_autosave.json"
    return save_session_state(temp_path)


def load_session_state(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    st.session_state["shared_data"] = data.get("shared_data", SHARED_DEFAULT.copy())
    return data


def reset_session_state() -> None:
    keys = list(st.session_state.keys())
    for k in keys:
        del st.session_state[k]
    init_session_state()
