from __future__ import annotations

import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats


class BivariateAnalysis:
    def auto_select_test(self, x_var, y_var, df, dictionary=None) -> str:
        x = df[x_var]
        y = df[y_var]
        x_cat = str(x.dtype) in {"category", "object", "bool"} or x.nunique() < 10
        y_cat = str(y.dtype) in {"category", "object", "bool"} or y.nunique() < 10
        if not y_cat and x_cat:
            return "t-test" if x.nunique() == 2 else "anova"
        if not y_cat and not x_cat:
            return "pearson"
        return "chi2"

    def run_bivariate(self, y_var, x_var, df) -> dict:
        test = self.auto_select_test(x_var, y_var, df)
        x, y = df[x_var], df[y_var]
        out = {"test_name": test, "statistic": None, "p_value": None, "effect_size": {}, "assumptions": {}}
        if test == "t-test":
            groups = [g.dropna().values for _, g in df.groupby(x_var)[y_var]]
            stat, p = stats.ttest_ind(groups[0], groups[1], equal_var=False)
            d = pg.compute_effsize(groups[0], groups[1], eftype="cohen")
            out.update({"test_name": "Welch t-test", "statistic": stat, "p_value": p, "effect_size": {"name": "Cohen d", "value": d}})
        elif test == "anova":
            aov = pg.anova(data=df[[x_var, y_var]].dropna(), dv=y_var, between=x_var)
            out.update({"test_name": "ANOVA", "statistic": float(aov["F"].iloc[0]), "p_value": float(aov["p-unc"].iloc[0]), "effect_size": {"name": "eta2", "value": float(aov["np2"].iloc[0])}})
        elif test == "pearson":
            stat, p = stats.pearsonr(x, y)
            out.update({"test_name": "Pearson", "statistic": stat, "p_value": p, "effect_size": {"name": "r", "value": stat}})
        else:
            tab = pd.crosstab(x, y)
            stat, p, _, _ = stats.chi2_contingency(tab)
            out.update({"test_name": "Chi-square", "statistic": stat, "p_value": p, "effect_size": {"name": "Cramers V", "value": np.sqrt(stat / (tab.values.sum() * (min(tab.shape) - 1)))}})
        out["interpretation"] = f"{x_var} vs {y_var}: p={out['p_value']:.4g}"
        return out

    def run_all_bivariate(self, y_vars, x_vars, df) -> pd.DataFrame:
        rows = []
        for y in y_vars:
            for x in x_vars:
                if x == y:
                    continue
                r = self.run_bivariate(y, x, df)
                rows.append({"Variable X": x, "Variable Y": y, "Test": r["test_name"], "Statistic": r["statistic"], "p_value": r["p_value"], "Effect": r["effect_size"].get("value")})
        out = pd.DataFrame(rows).sort_values("p_value")
        out["Significant"] = out["p_value"] < 0.05
        return out

    def generate_bivariate_table(self, results) -> pd.DataFrame:
        return pd.DataFrame(results)
