from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import google.generativeai as genai
import streamlit as st

logger = logging.getLogger(__name__)


def _retry_call(func, max_retries: int = 3, base_delay: float = 1.0):
    last_exc = None
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            delay = base_delay * (2**attempt)
            logger.warning("Gemini call failed (attempt %s): %s", attempt + 1, exc)
            time.sleep(delay)
    raise RuntimeError(f"Gemini request failed after {max_retries} retries") from last_exc


@st.cache_data(show_spinner=False)
def _cached_generate(_model_name: str, prompt: str) -> str:
    model = genai.GenerativeModel(_model_name)
    response = _retry_call(lambda: model.generate_content(prompt))
    usage = getattr(response, "usage_metadata", None)
    if usage:
        logger.info("Gemini tokens used: %s", usage)
    return response.text


@dataclass
class GeminiService:
    api_key: str
    model_name: str = "gemini-2.0-flash"

    def __post_init__(self) -> None:
        if self.api_key:
            genai.configure(api_key=self.api_key)

    def _generate_json(self, prompt: str) -> dict[str, Any]:
        try:
            text = _cached_generate(self.model_name, prompt)
        except Exception:
            text = _cached_generate("gemini-1.5-pro", prompt)
        cleaned = text.strip().removeprefix("```json").removesuffix("```").strip()
        return json.loads(cleaned)


    def generate_text(self, prompt: str) -> str:
        return _cached_generate(self.model_name, prompt)

    def generate_search_keywords(self, topic_text: str) -> dict[str, Any]:
        prompt = f"""
You are an expert medical librarian.
Generate optimized search strategy as valid JSON for topic:\n{topic_text}
Include keys: main_keywords, mesh_terms, boolean_queries(pubmed/scholar/semantic_scholar), inclusion_criteria, exclusion_criteria, date_range(from,to).
Make PubMed query include MeSH and boolean operators.
"""
        return self._generate_json(prompt)

    def analyze_paper(self, title: str, abstract: str, full_text: str | None = None) -> dict[str, Any]:
        prompt = f"""
Analyze this scientific paper and return JSON with keys: objective, methodology, main_results,
limitations, evidence_level, relevance_score_1_to_10.
TITLE: {title}
ABSTRACT: {abstract}
FULL TEXT: {full_text or 'N/A'}
"""
        return self._generate_json(prompt)

    def synthesize_state_of_art(self, papers_analysis: list[dict[str, Any]]) -> str:
        prompt = f"Write a thematic state-of-the-art narrative (not per-paper bullets) from: {json.dumps(papers_analysis)[:12000]}"
        return _cached_generate(self.model_name, prompt)

    def identify_variables(self, state_of_art: str, variable_dict: dict[str, Any]) -> dict[str, Any]:
        prompt = f"Given literature summary and variable dictionary, identify candidate outcomes and covariates. Return JSON.\nState:{state_of_art[:8000]}\nDict:{json.dumps(variable_dict)[:8000]}"
        return self._generate_json(prompt)

    def generate_discussion(self, state_of_art: str, results: dict[str, Any]) -> str:
        prompt = f"Generate discussion comparing literature and our findings.\nLIT:{state_of_art[:12000]}\nRESULTS:{json.dumps(results)[:12000]}"
        return _cached_generate(self.model_name, prompt)

    def intelligent_analysis_plan(self, state_of_art: str, df_info: dict[str, Any], dictionary: dict[str, Any]) -> dict[str, Any]:
        prompt = f"""
You are a senior biostatistician planning the analysis of a research dataset.
CONTEXT FROM LITERATURE REVIEW:\n{state_of_art[:8000]}
DATASET DESCRIPTION:\n{json.dumps(df_info)[:6000]}
VARIABLE DESCRIPTIONS:\n{json.dumps(dictionary)[:6000]}
Return JSON with keys primary_outcomes, secondary_outcomes, key_predictors, confounders,
effect_modifiers, suggested_analyses, suggested_visualizations, sample_size_considerations,
missing_data_strategy.
"""
        return self._generate_json(prompt)
