import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from scipy.stats import percentileofscore
import shap
import joblib

# =====================================================
# LOAD DATA (MONTH M) — MATCHES MONITOR STRUCTURE
# =====================================================

email_df = pd.read_csv("email_cumulative.csv")
usb_df = pd.read_csv("usb_cumulative.csv")
psy_df = pd.read_csv("psychometric.csv")

email_df.columns = email_df.columns.str.strip()
usb_df.columns = usb_df.columns.str.strip()
psy_df.columns = psy_df.columns.str.strip()

print("✅ Training Data Loaded (Repeat Mode)")

# =====================================================
# AGGREGATION — SAME AS MONITOR
# =====================================================

usb_agg = usb_df.groupby("user").agg(
    sensitive_files_accessed=("sensitive_files_accessed", "sum"),
    files_accessed=("files_accessed", "sum"),
    usb_insertions=("usb_insertions", "sum")
).reset_index()

email_agg = email_df.groupby("user").agg(
    external_emails=("external_emails", "sum"),
    attachments_sent=("attachments_sent", "sum"),
    bcc_in_email=("bcc_in_email", "sum"),
    avg_email_size=("avg_email_size", "mean"),
    total_emails=("total_emails", "sum")
).reset_index()

final_df = usb_agg.merge(email_agg, on="user", how="outer")
final_df.fillna(0, inplace=True)

# =====================================================
# MERGE PERSONALITY (UNCHANGED)
# =====================================================

psy_df = psy_df.rename(columns={"user_id": "user"})

final_df = final_df.merge(
    psy_df[["user", "O", "C", "E", "A", "N"]],
    on="user",
    how="left"
)

final_df.fillna(0, inplace=True)

# Flip personality logic
final_df["C"] = 100 - final_df["C"]
final_df["A"] = 100 - final_df["A"]

# =====================================================
# SAME WEIGHTS (UNCHANGED)
# =====================================================

weights = {
    "sensitive_files_accessed": 0.18,
    "external_emails": 0.15,
    "attachments_sent": 0.15,
    "bcc_in_email": 0.12,
    "usb_insertions": 0.06,
    "files_accessed": 0.06,
    "avg_email_size": 0.03,
    "total_emails": 0.01,
    "N": 0.07,
    "C": 0.04,
    "A": 0.02,
    "O": 0.01,
    "E": 0.01
}

feature_columns = list(weights.keys())

for col in feature_columns:
    if col not in final_df.columns:
        final_df[col] = 0

X = final_df[feature_columns].copy()

for col in feature_columns:
    X[col] *= weights[col]

# =====================================================
# SCALING
# =====================================================

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# =====================================================
# TRAIN MODEL
# =====================================================

model = IsolationForest(
    n_estimators=300,
    random_state=42
)

model.fit(X_scaled)

scores = model.decision_function(X_scaled)

final_df["anomaly_score"] = scores
final_df["trust_percentile"] = [
    percentileofscore(scores, s) for s in scores
]

# =====================================================
# MONTHLY FLAG (UNCHANGED)
# =====================================================

relative_threshold = np.percentile(scores, 5)

final_df["final_flag"] = (
    final_df["anomaly_score"] < relative_threshold
)

flagged = final_df[final_df["final_flag"]]

print(f"🚨 Users Flagged: {len(flagged)}")

# =====================================================
# SAVE BASELINE (UNCHANGED)
# =====================================================

joblib.dump(model, "baseline_model.pkl")
joblib.dump(scaler, "baseline_scaler.pkl")
joblib.dump(feature_columns, "baseline_features.pkl")

np.save("relative_threshold.npy", relative_threshold)

# Dynamic limits
mean_sensitive = final_df["sensitive_files_accessed"].mean()
std_sensitive = final_df["sensitive_files_accessed"].std()
sensitive_dynamic = mean_sensitive + 3 * std_sensitive

mean_usb = final_df["usb_insertions"].mean()
std_usb = final_df["usb_insertions"].std()
usb_dynamic = mean_usb + 3 * std_usb

np.save("sensitive_dynamic.npy", sensitive_dynamic)
np.save("usb_dynamic.npy", usb_dynamic)

print("✅ Repeat Model Training Complete")
