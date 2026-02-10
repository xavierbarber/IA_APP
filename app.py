from __future__ import annotations

import datetime as dt
import tempfile

import streamlit as st

from config import AppConfig, DEFAULT_THEME_CSS
from tabs.tab1_state_of_art import render_tab1
from tabs.tab2_analysis import render_tab2
from tabs.tab3_article import render_tab3
from utils.session_state import autosave_session_state, init_session_state, load_session_state, reset_session_state

st.set_page_config(page_title="Research Article Generator", layout="wide")
st.markdown(DEFAULT_THEME_CSS, unsafe_allow_html=True)

init_session_state()

st.sidebar.title("⚙️ Configuración")
defcfg = AppConfig()
config = AppConfig(
    gemini_api_key=st.sidebar.text_input("Gemini API key", value=defcfg.gemini_api_key, type="password"),
    serpapi_api_key=st.sidebar.text_input("SerpAPI key", value=defcfg.serpapi_api_key, type="password"),
    ncbi_api_key=st.sidebar.text_input("NCBI API key", value=defcfg.ncbi_api_key, type="password"),
    ncbi_email=st.sidebar.text_input("NCBI email", value=defcfg.ncbi_email),
    semantic_scholar_api_key=st.sidebar.text_input("Semantic Scholar API key", value=defcfg.semantic_scholar_api_key, type="password"),
    request_timeout=st.sidebar.number_input("Timeout (s)", 5, 120, defcfg.request_timeout),
)

st.sidebar.help("Configura claves para habilitar todas las búsquedas.")
if st.sidebar.button("Guardar estado sesión"):
    path = autosave_session_state()
    st.sidebar.success(f"Guardado: {path}")

load_file = st.sidebar.file_uploader("Cargar estado JSON", type=["json"])
if load_file and st.sidebar.button("Restaurar estado"):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
    tmp.write(load_file.read())
    tmp.flush()
    load_session_state(tmp.name)
    st.sidebar.success("Estado restaurado")

if st.sidebar.button("Reset"):
    reset_session_state()
    st.rerun()

last = st.session_state.get("last_autosave")
if not last or (dt.datetime.now() - last).total_seconds() > 300:
    autosave_session_state()
    st.session_state["last_autosave"] = dt.datetime.now()

st.title("🧬 Research Article Generator")
progress_steps = [
    bool(st.session_state["shared_data"].get("state_of_art")),
    bool(st.session_state["shared_data"].get("analysis_results")),
    bool(st.session_state["shared_data"].get("article_sections")),
]
st.progress(sum(progress_steps) / 3, text="Progreso global")

with st.expander("Logs"):
    st.write(st.session_state.get("logs", []))

t1, t2, t3 = st.tabs(["📚 State of the Art", "📊 Data Analysis", "📝 Article Generation"])
with t1:
    render_tab1(config)
with t2:
    render_tab2(config)
with t3:
    render_tab3(config)
