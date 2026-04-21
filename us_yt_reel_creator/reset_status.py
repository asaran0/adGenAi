import pandas as pd
import os

DB_FILE = "output/content_db.xlsx"

def reset_status(record_id):
    if not os.path.exists(DB_FILE):
        print("❌ DB file not found")
        return

    df = pd.read_excel(DB_FILE)

    if "id" not in df.columns or "status" not in df.columns:
        print("❌ Required columns missing")
        return

    found = False

    for index, row in df.iterrows():
        if str(row["id"]) == str(record_id):
            df.at[index, "status"] = "AUDIO_DONE"
            # df.at[index, "status"] = "NEW"
            found = True
            print(f"✅ Reset status for ID: {record_id}")

    if found:
        df.to_excel(DB_FILE, index=False, engine="openpyxl")
        print("📊 DB Updated")
    else:
        print(f"❌ ID not found: {record_id}")


# ▶️ RUN
if __name__ == "__main__":
    # record_id = input("Enter ID to reset: ")
    record_id = "4a659b39-b034-43c3-88fc-31639ea6af27"
    reset_status(record_id)