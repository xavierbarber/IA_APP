from __future__ import annotations

import pandas as pd
import plotly.express as px


class AutoVisualization:
    palette = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]

    def generate_all_plots(self, df, dictionary, y_vars, x_vars, results):
        plots = []
        for y in y_vars:
            for x in x_vars:
                if x == y:
                    continue
                if pd.api.types.is_numeric_dtype(df[y]) and (not pd.api.types.is_numeric_dtype(df[x]) or df[x].nunique() < 10):
                    fig = px.box(df, x=x, y=y, points="all", color=x, color_discrete_sequence=self.palette)
                    kind = "boxplot"
                elif pd.api.types.is_numeric_dtype(df[y]) and pd.api.types.is_numeric_dtype(df[x]):
                    fig = px.scatter(df, x=x, y=y, trendline="ols", color_discrete_sequence=self.palette)
                    kind = "scatter"
                else:
                    fig = px.histogram(df, x=x, color=y)
                    kind = "bar"
                plots.append({"figure": fig, "title": f"{y} vs {x}", "caption": f"Figure: {y} by {x}", "interpretation": "Auto-generated plot.", "variables": [y, x], "type": kind})
        return plots

    def generate_descriptive_plots(self, df, dictionary):
        plots = []
        for col in df.columns[:6]:
            fig = px.histogram(df, x=col)
            plots.append({"figure": fig, "title": f"Distribution of {col}", "caption": "Descriptive plot", "interpretation": "", "variables": [col], "type": "histogram"})
        return plots
