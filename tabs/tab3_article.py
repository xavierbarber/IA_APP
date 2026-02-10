from __future__ import annotations

import streamlit as st

from services.gemini_service import GeminiService
from utils.export import build_word_report


def render_tab3(config):
    st.subheader("📝 Article Generation")
    gemini = GeminiService(config.gemini_api_key)
    shared = st.session_state.get("shared_data", {})
    state = shared.get("state_of_art", {})
    analysis = shared.get("analysis_results", {})

    st.markdown("### Panel de estado")
    st.write(f"{'🟢' if state.get('state_of_art_text') else '🔴'} State of the Art generado")
    st.write(f"{'🟢' if analysis.get('bivariate') is not None else '🔴'} Análisis bivariante")
    st.write(f"{'🟢' if analysis.get('multivariate') is not None else '🔴'} Análisis multivariante")
    st.write(f"{'🟢' if analysis.get('figures') else '🔴'} Figuras")

    sections = shared.get("article_sections", {})
    if st.button("🤖 Generar Introduction"):
        sections["Introduction"] = gemini.synthesize_state_of_art([{"text": state.get("state_of_art_text", "")}])
    if st.button("🤖 Generar Material & Methods"):
        sections["Methods"] = gemini.generate_text(f"Generate methods from analysis: {analysis}")
    if st.button("🤖 Generar Results"):
        sections["Results"] = gemini.generate_text(f"Generate results from: {analysis}")
    if st.button("🤖 Generar Discussion"):
        sections["Discussion"] = gemini.generate_discussion(state.get("state_of_art_text", ""), analysis)
    if st.button("🤖 Generar Abstract"):
        sections["Abstract"] = gemini.generate_text(f"Create structured abstract from: {sections}")

    for key in ["Introduction", "Methods", "Results", "Discussion", "Abstract"]:
        sections[key] = st.text_area(key, value=sections.get(key, ""), height=160)

    shared["article_sections"] = sections
    st.session_state["shared_data"] = shared

    manuscript = "\n\n".join([f"## {k}\n{v}" for k, v in sections.items() if v])
    st.markdown("### Vista previa")
    st.markdown(manuscript or "No hay contenido.")

    docx = build_word_report("Research Article", sections)
    st.download_button("📥 Descargar como Word (.docx)", docx, file_name="article.docx")
