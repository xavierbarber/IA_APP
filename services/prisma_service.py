from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

import pandas as pd
import plotly.graph_objects as go


@dataclass
class PRISMAFlow:
    records_databases: int = 0
    records_databases_detail: dict[str, int] | None = None
    records_other_methods: int = 0
    duplicates_removed: int = 0
    records_after_dedup: int = 0
    records_screened: int = 0
    records_excluded_screening: int = 0
    exclusion_reasons_screening: dict[str, int] | None = None
    full_texts_sought: int = 0
    full_texts_not_retrieved: int = 0
    full_texts_not_retrieved_reasons: dict[str, int] | None = None
    full_texts_assessed: int = 0
    full_texts_excluded: int = 0
    exclusion_reasons_eligibility: dict[str, int] | None = None
    studies_qualitative: int = 0
    studies_quantitative: int = 0


class PRISMAService:
    def __init__(self, gemini_service):
        self.gemini = gemini_service
        self.flow = PRISMAFlow(
            records_databases_detail={},
            exclusion_reasons_screening={},
            full_texts_not_retrieved_reasons={},
            exclusion_reasons_eligibility={},
        )

    def screen_papers(self, papers: list[dict[str, Any]], inclusion_criteria: list[str], exclusion_criteria: list[str]):
        included, excluded, review = [], [], []
        for paper in papers:
            text = f"{paper.get('title','')}\n{paper.get('abstract','')}"
            decision = "Review"
            reason = "Insufficient information"
            conf = 0.6
            try:
                result = self.gemini._generate_json(
                    f"Evaluate if this study should be included. Return JSON keys decision(include/exclude/review), reason, confidence.\nInclusion:{inclusion_criteria}\nExclusion:{exclusion_criteria}\nPaper:{text[:8000]}"
                )
                decision = str(result.get("decision", "review")).capitalize()
                reason = result.get("reason", reason)
                conf = float(result.get("confidence", conf))
            except Exception:
                pass
            row = {**paper, "decision": decision, "reason": reason, "confidence": conf}
            if decision == "Include":
                included.append(row)
            elif decision == "Exclude":
                excluded.append(row)
                self.flow.exclusion_reasons_screening[reason] = self.flow.exclusion_reasons_screening.get(reason, 0) + 1
            else:
                review.append(row)
        self.flow.records_screened = len(papers)
        self.flow.records_excluded_screening = len(excluded)
        self.flow.full_texts_sought = len(included) + len(review)
        return {"included": included, "excluded": excluded, "review": review, "flow": asdict(self.flow)}

    def assess_eligibility(self, papers_with_fulltext: list[dict[str, Any]]):
        eligible, excluded = [], []
        for paper in papers_with_fulltext:
            if paper.get("full_text"):
                eligible.append(paper)
            else:
                excluded.append({**paper, "reason": "Full text unavailable"})
        self.flow.full_texts_assessed = len(papers_with_fulltext)
        self.flow.full_texts_excluded = len(excluded)
        self.flow.studies_qualitative = len(eligible)
        self.flow.studies_quantitative = len([p for p in eligible if p.get("has_quant_data", True)])
        return {"eligible": eligible, "excluded": excluded, "flow": asdict(self.flow)}

    def generate_prisma_diagram(self, flow: PRISMAFlow) -> go.Figure:
        labels = [
            ("Identification", f"Databases (n={flow.records_databases})\nOther methods (n={flow.records_other_methods})"),
            ("After dedup", f"Records after dedup (n={flow.records_after_dedup})"),
            ("Screening", f"Screened (n={flow.records_screened})"),
            ("Full text", f"Full texts sought (n={flow.full_texts_sought})"),
            ("Eligibility", f"Assessed (n={flow.full_texts_assessed})"),
            ("Included", f"Qualitative (n={flow.studies_qualitative})\nQuantitative (n={flow.studies_quantitative})"),
        ]
        fig = go.Figure()
        y = 1.0
        for title, txt in labels:
            fig.add_annotation(x=0.35, y=y, text=f"<b>{title}</b><br>{txt}", showarrow=False, bgcolor="#1e3a8a", font=dict(color="white"), borderpad=8)
            y -= 0.16
        fig.update_layout(height=900, width=1000, plot_bgcolor="white", xaxis=dict(visible=False), yaxis=dict(visible=False))
        return fig

    def export_prisma_checklist(self) -> pd.DataFrame:
        items = [{"item": i + 1, "description": f"PRISMA item {i+1}", "completed": i < 10} for i in range(27)]
        return pd.DataFrame(items)
