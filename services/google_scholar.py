from __future__ import annotations

import logging

import requests
import streamlit as st
from services.pubmed_service import NormalizedPaper

logger = logging.getLogger(__name__)


class GoogleScholarService:
    def __init__(self, api_key: str | None = None, timeout: int = 30):
        self.api_key = api_key
        self.timeout = timeout

    def search(self, query: str, max_results: int = 100):
        if not self.api_key:
            st.warning("SerpAPI key is not configured. Skipping Google Scholar search.")
            return {"papers": [], "total_found": 0}
        papers: list[NormalizedPaper] = []
        for start in range(0, max_results, 20):
            params = {
                "engine": "google_scholar",
                "q": query,
                "api_key": self.api_key,
                "start": start,
            }
            try:
                resp = requests.get("https://serpapi.com/search", params=params, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json().get("organic_results", [])
                for item in data:
                    pub = item.get("publication_info", {})
                    papers.append(
                        NormalizedPaper(
                            source="Google Scholar",
                            paper_id=item.get("result_id", ""),
                            doi=None,
                            title=item.get("title", ""),
                            abstract=item.get("snippet"),
                            authors=pub.get("authors") or [],
                            journal=pub.get("summary"),
                            year=item.get("year"),
                            citation_count=(item.get("inline_links", {}).get("cited_by", {}).get("total")),
                            url=item.get("link"),
                        )
                    )
            except Exception as exc:  # noqa: BLE001
                logger.exception("SerpAPI error: %s", exc)
                break
        return {"papers": [p.to_dict() for p in papers], "total_found": len(papers)}
