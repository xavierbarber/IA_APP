from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any

import chardet
import pandas as pd


@dataclass
class DataLoader:
    missing_values: tuple = ("NA", "N/A", "", ".", -999, -99, "null", "None")

    def load_dataset(self, file) -> pd.DataFrame:
        name = getattr(file, "name", "uploaded")
        suffix = name.split(".")[-1].lower()
        if suffix in {"csv", "tsv", "txt"}:
            raw = file.read()
            encoding = chardet.detect(raw).get("encoding") or "utf-8"
            sep = "\t" if suffix == "tsv" else None
            return pd.read_csv(io.BytesIO(raw), encoding=encoding, sep=sep, engine="python", na_values=self.missing_values)
        if suffix in {"xlsx", "xls"}:
            return pd.read_excel(file)
        if suffix == "sav":
            import pyreadstat

            df, _ = pyreadstat.read_sav(file)
            return df
        if suffix == "dta":
            return pd.read_stata(file)
        raise ValueError(f"Unsupported format: {suffix}")

    def load_dictionary(self, file) -> pd.DataFrame:
        raw = file.read()
        text = raw.decode("utf-8", errors="ignore")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        rows = []
        for ln in lines:
            if "|" in ln:
                parts = [x.strip() for x in ln.split("|")]
            else:
                parts = [x.strip() for x in ln.split(",")]
            if len(parts) >= 3:
                rows.append({"variable_name": parts[0], "type": parts[1], "description": parts[2], "levels": parts[3] if len(parts) > 3 else ""})
        return pd.DataFrame(rows)

    def merge_and_validate(self, df: pd.DataFrame, dictionary: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
        processed = df.copy()
        matched, unmatched_data, unmatched_dict, type_conflicts = [], [], [], []
        for col in processed.columns:
            row = dictionary[dictionary["variable_name"] == col]
            if row.empty:
                unmatched_data.append(col)
                continue
            matched.append(col)
            dtype = row.iloc[0]["type"].lower()
            detected = str(processed[col].dtype)
            try:
                if dtype in {"numeric", "continuous", "integer"}:
                    processed[col] = pd.to_numeric(processed[col], errors="coerce")
                elif dtype in {"date"}:
                    processed[col] = pd.to_datetime(processed[col], errors="coerce")
                elif dtype in {"categorical", "factor", "ordinal", "binary"}:
                    processed[col] = processed[col].astype("category")
            except Exception:
                type_conflicts.append({"var": col, "dict_type": dtype, "detected_type": detected, "suggestion": "Check raw coding."})
        for var in dictionary["variable_name"].tolist():
            if var not in processed.columns:
                unmatched_dict.append(var)
        missing_summary = {c: {"count": int(processed[c].isna().sum()), "pct": float(processed[c].isna().mean() * 100)} for c in processed.columns}
        unique_values = {c: processed[c].dropna().unique().tolist()[:20] for c in processed.select_dtypes(include=["category", "object"]).columns}
        report = {
            "matched": matched,
            "unmatched_data": unmatched_data,
            "unmatched_dict": unmatched_dict,
            "type_conflicts": type_conflicts,
            "missing_summary": missing_summary,
            "unique_values": unique_values,
        }
        return processed, report

    def recategorize_variable(self, df: pd.DataFrame, var_name: str, instructions: str, gemini_service) -> pd.DataFrame:
        prompt = f"Return JSON with keys new_var_name and transformation_code. Code must transform df based on: {instructions}"
        payload = gemini_service._generate_json(prompt)
        code = payload.get("transformation_code", "")
        local_ns = {"df": df.copy(), "pd": pd}
        safe_builtins = {"len": len, "min": min, "max": max, "sum": sum, "range": range, "float": float, "int": int}
        exec(code, {"__builtins__": safe_builtins}, local_ns)
        result = local_ns.get("df", df.copy())
        if result.shape[0] != df.shape[0]:
            raise ValueError("Transformation invalid: row count changed")
        return result
