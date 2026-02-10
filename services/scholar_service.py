from __future__ import annotations

import logging
import time

import requests
from services.pubmed_service import NormalizedPaper

logger = logging.getLogger(__name__)


class SemanticScholarService:
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

    def __init__(self, api_key: str | None = None, timeout: int = 30):
        self.api_key = api_key
        self.timeout = timeout
        self.delay = 0.1 if api_key else 1.0

    def search(self, query: str, max_results: int = 200, year_from: int | None = None, year_to: int | None = None):
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        fields = "paperId,title,abstract,authors,year,citationCount,journal,fieldsOfStudy,tldr,openAccessPdf,externalIds"
        papers: list[NormalizedPaper] = []
        for offset in range(0, max_results, 100):
            params = {"query": query, "limit": min(100, max_results - offset), "offset": offset, "fields": fields}
            if year_from and year_to:
                params["year"] = f"{year_from}-{year_to}"
            try:
                resp = requests.get(self.BASE_URL, params=params, headers=headers, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json().get("data", [])
                for item in data:
                    papers.append(
                        NormalizedPaper(
                            source="Semantic Scholar",
                            paper_id=item.get("paperId", ""),
                            doi=(item.get("externalIds") or {}).get("DOI"),
                            title=item.get("title", ""),
                            abstract=item.get("abstract"),
                            authors=[a.get("name", "") for a in item.get("authors", [])],
                            journal=(item.get("journal") or {}).get("name"),
                            year=item.get("year"),
                            citation_count=item.get("citationCount"),
                            keywords=item.get("fieldsOfStudy") or [],
                        )
                    )
                if not data:
                    break
                time.sleep(self.delay)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Semantic Scholar error: %s", exc)
                break
        return {"papers": [p.to_dict() for p in papers], "total_found": len(papers)}
