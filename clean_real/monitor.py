import os
import pandas as pd
import numpy as np
import joblib
import subprocess
import shutil
import datetime
import shap

# =====================================================
# COLUMN DEFINITIONS
# =====================================================

EMAIL_COLUMNS = [
    "user",
    "total_emails",
    "external_emails",
    "attachments_sent",
    "bcc_in_email",
    "avg_email_size"
]

USB_COLUMNS = [
    "user",
    "usb_insertions",
    "files_accessed",
    "sensitive_files_accessed"
]

# =====================================================
# SAFE CSV READER
# =====================================================

def safe_read_csv(path, columns):
    if not os.path.exists(path):
        return pd.DataFrame(columns=columns)

    if os.path.getsize(path) <= 2:
        return pd.DataFrame(columns=columns)

    return pd.read_csv(path)

# =====================================================
# LOAD BASELINE
# =====================================================

model = joblib.load("baseline_model.pkl")
scaler = joblib.load("baseline_scaler.pkl")
feature_columns = joblib.load("baseline_features.pkl")
relative_threshold = np.load("relative_threshold.npy")

print("✅ Baseline Loaded")

# =====================================================
# LOAD DAILY FILES
# =====================================================

EMAIL_FILE = "daily_email_activity.csv"
USB_FILE = "daily_usb_activity.csv"

email_daily = safe_read_csv(EMAIL_FILE, EMAIL_COLUMNS)
usb_daily = safe_read_csv(USB_FILE, USB_COLUMNS)

email_daily.columns = email_daily.columns.str.strip()
usb_daily.columns = usb_daily.columns.str.strip()

# =====================================================
# LOAD CUMULATIVES
# =====================================================

email_cumulative = safe_read_csv("email_cumulative.csv", EMAIL_COLUMNS)
usb_cumulative = safe_read_csv("usb_cumulative.csv", USB_COLUMNS)

# =====================================================
# UPDATE CUMULATIVES
# =====================================================

email_cumulative = pd.concat([email_cumulative, email_daily], ignore_index=True)
usb_cumulative = pd.concat([usb_cumulative, usb_daily], ignore_index=True)

email_cumulative.to_csv("email_cumulative.csv", index=False)
usb_cumulative.to_csv("usb_cumulative.csv", index=False)

print("✅ Cumulatives Updated")

# =====================================================
# AGGREGATION + SCORING
# =====================================================

if len(usb_cumulative) == 0 and len(email_cumulative) == 0:
    print("⚠️ No data to score today.")
    print("\n🔁 System Ready For Next Day")
    exit()

usb_agg = usb_cumulative.groupby("user").agg(
    sensitive_files_accessed=("sensitive_files_accessed", "sum"),
    files_accessed=("files_accessed", "sum"),
    usb_insertions=("usb_insertions", "sum")
).reset_index()

email_agg = email_cumulative.groupby("user").agg(
    external_emails=("external_emails", "sum"),
    attachments_sent=("attachments_sent", "sum"),
    bcc_in_email=("bcc_in_email", "sum"),
    avg_email_size=("avg_email_size", "mean"),
    total_emails=("total_emails", "sum")
).reset_index()

final_df = usb_agg.merge(email_agg, on="user", how="outer")
final_df.fillna(0, inplace=True)

# Ensure all expected features exist
for col in feature_columns:
    if col not in final_df.columns:
        final_df[col] = 0

if len(final_df) == 0:
    print("⚠️ No users to score.")
    print("\n🔁 System Ready For Next Day")
    exit()

X = final_df[feature_columns].copy()

# If you used weights during training, uncomment this block

"""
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

for col in feature_columns:
    if col in weights:
        X[col] *= weights[col]
"""

X_scaled = scaler.transform(X)

scores = model.decision_function(X_scaled)
final_df["anomaly_score"] = scores

alerts = final_df[
    final_df["anomaly_score"] <= relative_threshold
]

if len(alerts) > 0:
    print("🚨 Alerts Today:", len(alerts))
else:
    print("✅ No Alerts Today")

# =====================================================
# DAILY SHAP LOGGING (INSTEAD OF PRINTING)
# =====================================================

if len(alerts) > 0:

    LOG_DIR = "daily_shap_logs"
    os.makedirs(LOG_DIR, exist_ok=True)

    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    log_file_path = os.path.join(LOG_DIR, f"shap_log_{today_str}.txt")

    explainer = shap.TreeExplainer(model)

    with open(log_file_path, "a") as log_file:

        log_file.write("\n========================================\n")
        log_file.write(f"SHAP Log Date: {today_str}\n")
        log_file.write(f"Total Alerts: {len(alerts)}\n")
        log_file.write("========================================\n")

        for idx in alerts.index[:10]:

            user = final_df.loc[idx, "user"]
            score = round(final_df.loc[idx, "anomaly_score"], 4)

            shap_values = explainer.shap_values(
                X_scaled[idx].reshape(1, -1)
            )

            impacts = pd.DataFrame({
                "Feature": feature_columns,
                "Impact": shap_values[0]
            })

            impacts["AbsImpact"] = impacts["Impact"].abs()
            impacts = impacts.sort_values(
                "AbsImpact", ascending=False
            )

            log_file.write("\n----------------------------------------\n")
            log_file.write(f"User: {user}\n")
            log_file.write(f"Anomaly Score: {score}\n")
            log_file.write("Top Risk Drivers:\n")

            for _, row in impacts.head(5).iterrows():

                direction = (
                    "Increased Risk"
                    if row["Impact"] < 0
                    else "Reduced Risk"
                )

                log_file.write(
                    f" - {row['Feature']} ({direction})\n"
                )

    print(f"📁 SHAP explanations logged to {log_file_path}")

print("\n🔁 System Ready For Next Day")
print("Threshold:", relative_threshold)
print("Score min:", scores.min())
print("Score max:", scores.max())
