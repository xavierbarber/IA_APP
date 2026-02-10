from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GridSearchCV
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


class MultivariateAnalysis:
    def fit_linear_regression(self, y_var, x_vars, df):
        data = df[[y_var, *x_vars]].dropna()
        X = sm.add_constant(pd.get_dummies(data[x_vars], drop_first=True))
        y = data[y_var]
        model = sm.OLS(y, X).fit()
        coef = model.summary2().tables[1].reset_index().rename(columns={"index": "Variable"})
        return {"model_summary": model.summary().as_text(), "coefficients": coef, "r_squared": model.rsquared, "adj_r_squared": model.rsquared_adj, "aic": model.aic, "bic": model.bic}

    def fit_logistic_regression(self, y_var, x_vars, df):
        data = df[[y_var, *x_vars]].dropna()
        X = sm.add_constant(pd.get_dummies(data[x_vars], drop_first=True))
        y = data[y_var].astype(int)
        model = sm.Logit(y, X).fit(disp=0)
        pred = model.predict(X)
        fpr, tpr, _ = roc_curve(y, pred)
        roc_fig = px.line(x=fpr, y=tpr, labels={"x": "FPR", "y": "TPR"}, title="ROC Curve")
        coef = model.summary2().tables[1].reset_index().rename(columns={"index": "Variable"})
        coef["OR"] = coef["Coef."].apply(lambda v: float(np.exp(v)))
        return {"model_summary": model.summary().as_text(), "coefficients": coef, "aic": model.aic, "bic": model.bic, "concordance": roc_auc_score(y, pred), "roc_curve": roc_fig}

    def fit_ordinal_regression(self, y_var, x_vars, df):
        return {"note": "Ordinal regression placeholder"}

    def fit_decision_tree(self, y_var, x_vars, df, task="classification"):
        data = df[[y_var, *x_vars]].dropna()
        X = pd.get_dummies(data[x_vars], drop_first=True)
        y = data[y_var]
        model = DecisionTreeClassifier(random_state=42) if task == "classification" else DecisionTreeRegressor(random_state=42)
        search = GridSearchCV(model, {"max_depth": [2, 3, 4, 5], "ccp_alpha": [0.0, 0.001, 0.01]}, cv=3)
        search.fit(X, y)
        best = search.best_estimator_
        imp = pd.DataFrame({"feature": X.columns, "importance": best.feature_importances_}).sort_values("importance", ascending=False)
        return {"best_params": search.best_params_, "feature_importance": imp}

    def generate_forest_plot(self, or_data: pd.DataFrame):
        return px.scatter(or_data, x="OR", y="Variable", error_x=(or_data.get("OR") - or_data.get("OR_lower", or_data.get("OR"))), title="Forest plot")

    def auto_multivariate(self, y_vars, x_vars, df, state_of_art):
        results = {}
        for y in y_vars:
            if pd.api.types.is_numeric_dtype(df[y]) and df[y].nunique() > 10:
                results[y] = {"linear": self.fit_linear_regression(y, x_vars, df)}
            elif df[y].dropna().nunique() == 2:
                results[y] = {"logistic": self.fit_logistic_regression(y, x_vars, df), "tree": self.fit_decision_tree(y, x_vars, df)}
            else:
                results[y] = {"ordinal": self.fit_ordinal_regression(y, x_vars, df)}
        return results
