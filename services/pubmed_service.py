from __future__ import annotations

import logging
import time
from dataclasses import dataclass, asdict
from typing import Iterable

from Bio import Entrez
from fuzzywuzzy import fuzz

logger = logging.getLogger(__name__)


@dataclass
class NormalizedPaper:
    source: str
    paper_id: str
    doi: str | None
    title: str
    abstract: str | None
    authors: list[str]
    journal: str | None
    year: int | None
    citation_count: int | None = None
    keywords: list[str] | None = None
    mesh_terms: list[str] | None = None
    publication_type: str | None = None
    url: str | None = None

    def to_dict(self):
        return asdict(self)


def deduplicate_papers(papers: Iterable[NormalizedPaper]) -> tuple[list[NormalizedPaper], int]:
    source = list(papers)
    dedup: list[NormalizedPaper] = []
    for paper in source:
        duplicate = False
        for existing in dedup:
            if paper.doi and existing.doi and paper.doi.lower() == existing.doi.lower():
                duplicate = True
                break
            if fuzz.token_set_ratio(paper.title, existing.title) > 90:
                duplicate = True
                break
        if not duplicate:
            dedup.append(paper)
    return dedup, len(source) - len(dedup)


class PubMedService:
    def __init__(self, email: str, api_key: str | None = None):
        Entrez.email = email or "example@example.com"
        Entrez.api_key = api_key
        self.delay = 0.34 if api_key else 1.0

    def _sleep(self):
        time.sleep(self.delay)

    def search(self, query: str, max_results: int = 500, date_from: str | None = None, date_to: str | None = None):
        papers: list[NormalizedPaper] = []
        try:
            term = query
            if date_from and date_to:
                term = f"({query}) AND ({date_from}[Date - Publication] : {date_to}[Date - Publication])"
            handle = Entrez.esearch(db="pubmed", term=term, retmax=max_results)
            result = Entrez.read(handle)
            ids = result.get("IdList", [])
            for i in range(0, len(ids), 100):
                batch_ids = ids[i : i + 100]
                self._sleep()
                fetch = Entrez.efetch(db="pubmed", id=",".join(batch_ids), rettype="medline", retmode="xml")
                records = Entrez.read(fetch)
                for article in records.get("PubmedArticle", []):
                    medline = article.get("MedlineCitation", {})
                    art = medline.get("Article", {})
                    title = str(art.get("ArticleTitle", ""))
                    abstract = " ".join(art.get("Abstract", {}).get("AbstractText", [])) if art.get("Abstract") else None
                    authors = [
                        f"{a.get('ForeName', '')} {a.get('LastName', '')}".strip()
                        for a in art.get("AuthorList", [])
                    ]
                    journal = art.get("Journal", {}).get("Title")
                    year = None
                    try:
                        year = int(art.get("Journal", {}).get("JournalIssue", {}).get("PubDate", {}).get("Year"))
                    except Exception:  # noqa: BLE001
                        pass
                    papers.append(
                        NormalizedPaper(
                            source="PubMed",
                            paper_id=str(medline.get("PMID", "")),
                            doi=None,
                            title=title,
                            abstract=abstract,
                            authors=authors,
                            journal=journal,
                            year=year,
                            keywords=[],
                            mesh_terms=[m.get("DescriptorName", "") for m in medline.get("MeshHeadingList", [])],
                        )
                    )
        except Exception as exc:  # noqa: BLE001
            logger.exception("PubMed search failed: %s", exc)
        return {
            "papers": [p.to_dict() for p in papers],
            "total_found": len(papers),
        }
