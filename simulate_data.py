from __future__ import annotations

import numpy as np
import pandas as pd

np.random.seed(42)
n = 200

df = pd.DataFrame(
    {
        "id": np.arange(1, n + 1),
        "age": np.random.normal(52, 14, n).round(1),
        "sex": np.random.choice(["Male", "Female"], n),
        "bmi": np.random.normal(27, 4.2, n).round(1),
        "smoker": np.random.choice([0, 1], n, p=[0.7, 0.3]),
        "systolic_bp": np.random.normal(128, 16, n).round(0),
        "diastolic_bp": np.random.normal(79, 11, n).round(0),
        "cholesterol": np.random.normal(205, 35, n).round(0),
        "glucose": np.random.normal(101, 20, n).round(0),
        "treatment_group": np.random.choice(["A", "B", "C"], n),
        "followup_months": np.random.choice([3, 6, 12], n),
        "outcome_binary": np.random.choice([0, 1], n, p=[0.58, 0.42]),
        "outcome_score": np.random.normal(58, 12, n).round(1),
        "severity_ordinal": np.random.choice([1, 2, 3, 4], n, p=[0.2, 0.35, 0.3, 0.15]),
        "visit_date": pd.date_range("2023-01-01", periods=n, freq="D"),
    }
)

df.to_csv("sample_dataset.csv", index=False)

dict_df = pd.DataFrame(
    [
        ["id", "integer", "Unique participant identifier", ""],
        ["age", "continuous", "Age in years", ""],
        ["sex", "binary", "Biological sex", "Male=Male;Female=Female"],
        ["bmi", "continuous", "Body mass index", ""],
        ["smoker", "binary", "Current smoker", "0=No;1=Yes"],
        ["systolic_bp", "continuous", "Systolic blood pressure", ""],
        ["diastolic_bp", "continuous", "Diastolic blood pressure", ""],
        ["cholesterol", "continuous", "Total cholesterol mg/dL", ""],
        ["glucose", "continuous", "Fasting glucose mg/dL", ""],
        ["treatment_group", "categorical", "Intervention group", "A=Control;B=Lifestyle;C=Drug"],
        ["followup_months", "ordinal", "Follow-up month", "3=Month3;6=Month6;12=Month12"],
        ["outcome_binary", "binary", "Primary binary outcome", "0=No event;1=Event"],
        ["outcome_score", "continuous", "Clinical score outcome", ""],
        ["severity_ordinal", "ordinal", "Severity category", "1=Mild;2=Moderate;3=Severe;4=Critical"],
        ["visit_date", "date", "Visit date", ""],
    ],
    columns=["variable_name", "type", "description", "levels"],
)
dict_df.to_csv("sample_dictionary.csv", index=False)

with open("sample_topic.txt", "w", encoding="utf-8") as f:
    f.write("Impact of cardiometabolic risk factors on binary clinical outcomes in adult patients.")

print("Generated sample_dataset.csv, sample_dictionary.csv, sample_topic.txt")
