from __future__ import annotations

import pandas as pd
import streamlit as st

from analysis.bivariate import BivariateAnalysis
from analysis.data_loader import DataLoader
from analysis.multivariate import MultivariateAnalysis
from analysis.visualization import AutoVisualization
from services.gemini_service import GeminiService
from utils.export import build_excel_report


def render_tab2(config):
    st.subheader("📊 Data Analysis")
    loader = DataLoader()
    bivar = BivariateAnalysis()
    multi = MultivariateAnalysis()
    viz = AutoVisualization()
    gemini = GeminiService(config.gemini_api_key)
    ss = st.session_state
    ss.setdefault("tab2", {})

    st.markdown("### Sección A: Carga y validación")
    data_file = st.file_uploader("Dataset", type=["csv", "tsv", "xlsx", "xls", "sav", "dta"], key="data_upload")
    dict_file = st.file_uploader("Diccionario", type=["txt", "csv"], key="dict_upload")
    if data_file:
        ss.tab2["df"] = loader.load_dataset(data_file)
        st.dataframe(ss.tab2["df"].head(10))
    if dict_file:
        ss.tab2["dict"] = loader.load_dictionary(dict_file)
        st.dataframe(ss.tab2["dict"].head(10))
    if st.button("🔗 Vincular datos con diccionario") and ss.tab2.get("df") is not None and ss.tab2.get("dict") is not None:
        proc, report = loader.merge_and_validate(ss.tab2["df"], ss.tab2["dict"])
        ss.tab2["df"] = proc
        ss.tab2["validation"] = report
    if ss.tab2.get("validation"):
        st.json(ss.tab2["validation"])

    st.markdown("### Sección C: Variables")
    if ss.tab2.get("dict") is not None and st.button("🤖 Sugerir variables según bibliografía"):
        state = ss.get("shared_data", {}).get("state_of_art", {}).get("state_of_art_text", "")
        plan = gemini.intelligent_analysis_plan(state, {"n_rows": len(ss.tab2.get("df", []))}, ss.tab2["dict"].to_dict("records"))
        ss.tab2["plan"] = plan
    if ss.tab2.get("plan"):
        st.json(ss.tab2["plan"])

    columns = ss.tab2.get("df", pd.DataFrame()).columns.tolist()
    y_vars = st.multiselect("Variables respuesta (Y)", columns, default=columns[:1] if columns else [])
    x_vars = st.multiselect("Covariables (X)", [c for c in columns if c not in y_vars], default=[c for c in columns[:5] if c not in y_vars])

    st.markdown("### Sección D: Bivariante")
    if st.button("📊 Ejecutar análisis bivariante") and y_vars and x_vars:
        table = bivar.run_all_bivariate(y_vars, x_vars, ss.tab2["df"])
        ss.tab2["bivariate"] = table
    if ss.tab2.get("bivariate") is not None:
        st.dataframe(ss.tab2["bivariate"])

    st.markdown("### Sección E: Multivariante")
    if st.button("📈 Ejecutar análisis multivariante") and y_vars and x_vars:
        ss.tab2["multivariate"] = multi.auto_multivariate(y_vars, x_vars, ss.tab2["df"], "")
        ss.tab2["figures"] = viz.generate_all_plots(ss.tab2["df"], ss.tab2.get("dict"), y_vars, x_vars, ss.tab2["multivariate"])
    if ss.tab2.get("multivariate"):
        st.json(ss.tab2["multivariate"])
    for plot in ss.tab2.get("figures", [])[:6]:
        with st.expander(plot["title"]):
            st.plotly_chart(plot["figure"], use_container_width=True)

    st.markdown("### Sección F: Guardado")
    if st.button("💾 Guardar análisis"):
        st.session_state["shared_data"].update({"dataset": ss.tab2.get("df"), "dictionary": ss.tab2.get("dict"), "analysis_results": {"bivariate": ss.tab2.get("bivariate"), "multivariate": ss.tab2.get("multivariate"), "figures": ss.tab2.get("figures", [])}})
        st.success("Análisis guardado en sesión")

    sheets = {}
    if isinstance(ss.tab2.get("bivariate"), pd.DataFrame):
        sheets["bivariate"] = ss.tab2["bivariate"]
    excel = build_excel_report(sheets) if sheets else b""
    st.download_button("📥 Descargar resultados", excel, file_name="analysis_results.xlsx", disabled=not bool(sheets))
