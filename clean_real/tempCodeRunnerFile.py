import os
import shutil
import subprocess
import numpy as np
import pandas as pd
from glob import glob

print("\n🚀 MASTER MULTI-MONTH SIMULATION STARTED\n")

# =====================================================
# REQUIRED CUMULATIVE HEADERS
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
# ENSURE CUMULATIVE FILES EXIST WITH HEADERS
# =====================================================

def initialize_cumulatives():
    if not os.path.exists("email_cumulative.csv"):
        pd.DataFrame(columns=EMAIL_COLUMNS).to_csv(
            "email_cumulative.csv", index=False
        )

    if not os.path.exists("usb_cumulative.csv"):
        pd.DataFrame(columns=USB_COLUMNS).to_csv(
            "usb_cumulative.csv", index=False
        )

initialize_cumulatives()

# =====================================================
# DETECT MONTH FOLDERS
# =====================================================

email_month_folders = sorted(glob("*_email"))

if not email_month_folders:
    print("❌ No month folders found.")
    exit()

print("📁 Detected Months:")
for folder in email_month_folders:
    print("   -", folder)

# =====================================================
# CREATE LOG DIRECTORIES
# =====================================================

os.makedirs("threshold_logs", exist_ok=True)
os.makedirs("cumulative_logs", exist_ok=True)
os.makedirs("archived_cumulatives", exist_ok=True)

# =====================================================
# PROCESS EACH MONTH
# =====================================================

for email_folder in email_month_folders:

    month_label = email_folder.replace("_email", "")
    usb_folder = f"{month_label}_usbfiles"

    if not os.path.exists(usb_folder):
        continue

    print(f"\n📆 PROCESSING MONTH: {month_label.upper()}")

    month_log_folder = os.path.join("cumulative_logs", month_label)
    os.makedirs(month_log_folder, exist_ok=True)

    day = 1

    while True:

        email_file = os.path.join(email_folder, f"email_{day}.csv")
        usb_file = os.path.join(usb_folder, f"usbfile_{day}.csv")

        if not os.path.exists(email_file) or not os.path.exists(usb_file):
            print(f"📅 Month {month_label} complete ({day-1} days)")
            break

        print(f"   📆 Simulating Day {day}")

        shutil.copy(email_file, "daily_email_activity.csv")
        shutil.copy(usb_file, "daily_usb_activity.csv")

        # Run monitor (correct filename)
        subprocess.run(["python", "monitor.py"])

        # Log cumulative snapshots safely
        if os.path.exists("email_cumulative.csv"):
            shutil.copy(
                "email_cumulative.csv",
                os.path.join(
                    month_log_folder,
                    f"day_{day}_email_cumulative.csv"
                )
            )

        if os.path.exists("usb_cumulative.csv"):
            shutil.copy(
                "usb_cumulative.csv",
                os.path.join(
                    month_log_folder,
                    f"day_{day}_usb_cumulative.csv"
                )
            )

        day += 1

    # =====================================================
    # MONTH END PROCESSING
    # =====================================================

    print("   🔄 Archiving cumulatives")

    if os.path.exists("email_cumulative.csv"):
        shutil.move(
            "email_cumulative.csv",
            f"archived_cumulatives/{month_label}_email_cumulative.csv"
        )

    if os.path.exists("usb_cumulative.csv"):
        shutil.move(
            "usb_cumulative.csv",
            f"archived_cumulatives/{month_label}_usb_cumulative.csv"
        )

    # =====================================================
    # LOG THRESHOLDS
    # =====================================================

    print("   📊 Logging thresholds")

    threshold_file = f"threshold_logs/{month_label}_thresholds.npz"

    if os.path.exists("relative_threshold.npy"):
        np.savez(
            threshold_file,
            relative_threshold=np.load("relative_threshold.npy"),
            sensitive_dynamic=np.load("sensitive_dynamic.npy"),
            usb_dynamic=np.load("usb_dynamic.npy"),
            hard_sensitive_limit=np.load("hard_sensitive_limit.npy"),
            hard_usb_limit=np.load("hard_usb_limit.npy")
        )

    if os.path.exists("user_baseline_thresholds.csv"):
        shutil.copy(
            "user_baseline_thresholds.csv",
            f"threshold_logs/{month_label}_user_limits.csv"
        )

    # =====================================================
    # RETRAIN MODEL FOR NEXT MONTH
    # =====================================================

    print("   🧠 Retraining model for next month")
    subprocess.run(["python", "make_model_repeated.py"])

    # =====================================================
    # RESET CUMULATIVES WITH HEADERS
    # =====================================================

    pd.DataFrame(columns=EMAIL_COLUMNS).to_csv(
        "email_cumulative.csv", index=False
    )

    pd.DataFrame(columns=USB_COLUMNS).to_csv(
        "usb_cumulative.csv", index=False
    )

print("\n🎉 MULTI-MONTH SIMULATION COMPLETE\n")
