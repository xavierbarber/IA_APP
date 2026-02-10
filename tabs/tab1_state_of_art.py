from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from services.gemini_service import GeminiService
from services.google_scholar import GoogleScholarService
from services.prisma_service import PRISMAService
from services.pubmed_service import PubMedService, deduplicate_papers, NormalizedPaper
from services.scholar_service import SemanticScholarService
from utils.export import build_word_report


def render_tab1(config):
    st.subheader("📚 State of the Art")
    gemini = GeminiService(config.gemini_api_key)
    ss = st.session_state
    ss.setdefault("tab1", {})

    with st.expander("Paso 1: Tema", expanded=True):
        uploaded = st.file_uploader("Tema (.txt)", type=["txt"], key="topic_upload")
        if uploaded:
            ss.tab1["topic"] = uploaded.read().decode("utf-8", errors="ignore")
        topic = st.text_area("Descripción del tema", value=ss.tab1.get("topic", ""), height=150)
        ss.tab1["topic"] = topic
        if st.button("🔑 Generar palabras clave"):
            ss.tab1["keywords"] = gemini.generate_search_keywords(topic)

    with st.expander("Paso 2: Revisión keywords", expanded=True):
        kw = ss.tab1.get("keywords", {})
        st.json(kw) if kw else st.info("Genera keywords primero.")

    with st.expander("Paso 3: Búsqueda", expanded=True):
        if st.button("🔍 Buscar en bases de datos"):
            kw = ss.tab1.get("keywords", {})
            if not kw:
                st.warning("Primero genera keywords")
            else:
                with st.status("Buscando en fuentes...") as status:
                    q_pub = kw.get("boolean_queries", {}).get("pubmed", ss.tab1["topic"])
                    q_sch = kw.get("boolean_queries", {}).get("semantic_scholar", ss.tab1["topic"])
                    q_gs = kw.get("boolean_queries", {}).get("scholar", ss.tab1["topic"])
                    pub = PubMedService(config.ncbi_email, config.ncbi_api_key).search(q_pub)
                    sem = SemanticScholarService(config.semantic_scholar_api_key, config.request_timeout).search(q_sch)
                    gog = GoogleScholarService(config.serpapi_api_key, config.request_timeout).search(q_gs)
                    all_papers = [NormalizedPaper(**p) for p in [*pub["papers"], *sem["papers"], *gog["papers"]]]
                    deduped, dups = deduplicate_papers(all_papers)
                    ss.tab1["papers"] = [p.to_dict() for p in deduped]
                    ss.tab1["prisma_counts"] = {"PubMed": pub["total_found"], "Semantic Scholar": sem["total_found"], "Google Scholar": gog["total_found"], "duplicates": dups}
                    status.update(label="Búsqueda completa", state="complete")
        papers = pd.DataFrame(ss.tab1.get("papers", []))
        if not papers.empty:
            st.dataframe(papers)
            if "year" in papers:
                st.plotly_chart(px.histogram(papers, x="year", title="Papers por año"), use_container_width=True)

    with st.expander("Paso 4: Cribado IA", expanded=True):
        if st.button("🤖 Cribado automático con IA"):
            prisma = PRISMAService(gemini)
            screen = prisma.screen_papers(
                ss.tab1.get("papers", []),
                ss.tab1.get("keywords", {}).get("inclusion_criteria", []),
                ss.tab1.get("keywords", {}).get("exclusion_criteria", []),
            )
            ss.tab1["screening"] = screen
        if "screening" in ss.tab1:
            st.dataframe(pd.DataFrame(ss.tab1["screening"]["included"] + ss.tab1["screening"]["excluded"] + ss.tab1["screening"]["review"]))

    with st.expander("Paso 5: Generación", expanded=True):
        if st.button("📝 Generar State of the Art"):
            included = ss.tab1.get("screening", {}).get("included", ss.tab1.get("papers", []))
            analyses = [gemini.analyze_paper(p.get("title", ""), p.get("abstract", "")) for p in included[:30]]
            ss.tab1["state_text"] = gemini.synthesize_state_of_art(analyses)
            prisma = PRISMAService(gemini)
            flow = prisma.flow
            counts = ss.tab1.get("prisma_counts", {})
            flow.records_databases_detail = counts
            flow.records_databases = sum([counts.get("PubMed", 0), counts.get("Semantic Scholar", 0), counts.get("Google Scholar", 0)])
            flow.duplicates_removed = counts.get("duplicates", 0)
            flow.records_after_dedup = len(ss.tab1.get("papers", []))
            ss.tab1["prisma_fig"] = prisma.generate_prisma_diagram(flow)
        st.text_area("State of the Art", value=ss.tab1.get("state_text", ""), height=280, key="state_text_edit")
        if ss.tab1.get("prisma_fig"):
            st.plotly_chart(ss.tab1["prisma_fig"], use_container_width=True)

    with st.expander("Paso 6: Exportación", expanded=True):
        if st.button("💾 Guardar en sesión"):
            st.session_state["shared_data"]["state_of_art"] = {
                "state_of_art_text": ss.tab1.get("state_text", ""),
                "papers_included": ss.tab1.get("screening", {}).get("included", []),
                "search_keywords": ss.tab1.get("keywords", {}),
                "prisma_flow": ss.tab1.get("screening", {}).get("flow", {}),
            }
            st.success("Guardado.")
        report = build_word_report("State of the Art", {"State of the Art": ss.tab1.get("state_text", "")})
        st.download_button("📥 Descargar informe", report, file_name="state_of_art.docx")
