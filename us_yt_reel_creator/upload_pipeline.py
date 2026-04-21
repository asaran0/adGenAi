import os
import pandas as pd
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# 📂 CONFIG
DB_FILE = "output/content_db.xlsx"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

# 🔐 AUTH
def get_authenticated_service():
    flow = InstalledAppFlow.from_client_secrets_file(
        "client_secret.json", SCOPES
    )
    credentials = flow.run_local_server(port=0)
    return build("youtube", "v3", credentials=credentials)


# 🚀 UPLOAD FUNCTION
def upload_video(youtube, file_path, title, description, tags):
    request_body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags.split(","),
            "categoryId": "22"  # People & Blogs (best for reels)
        },
        "status": {
            "privacyStatus": "unlisted",  # SAFE MODE
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(file_path, chunksize=-1, resumable=True)

    request = youtube.videos().insert(
        part="snippet,status",
        body=request_body,
        media_body=media
    )

    response = None

    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"📤 Upload progress: {int(status.progress() * 100)}%")

    print("✅ Upload Complete:", response["id"])
    return response["id"]


# 📊 PIPELINE
def process_youtube_pipeline():
    if not os.path.exists(DB_FILE):
        print("❌ DB not found")
        return

    df = pd.read_excel(DB_FILE)
    updated = False

    youtube = get_authenticated_service()

    for index, row in df.iterrows():
        if row.get("status") == "VIDEO_DONE" and row.get("youtube_status") != "UPLOADED":
            try:
                file_path = row["video_file"]

                if not os.path.exists(file_path):
                    print(f"❌ Missing video: {file_path}")
                    continue

                print(f"🚀 Uploading: {row['id']}")

                video_id = upload_video(
                    youtube,
                    file_path=file_path,
                    title=row.get("youtube_title", "Motivation"),
                    description=row.get("youtube_description", ""),
                    tags=row.get("youtube_tags", "")
                )

                df.at[index, "youtube_status"] = "UPLOADED"
                df.at[index, "youtube_video_id"] = video_id

                updated = True

            except Exception as e:
                print(f"❌ Error uploading {row['id']}: {e}")

    if updated:
        df.to_excel(DB_FILE, index=False, engine="openpyxl")
        print("📊 DB Updated → YOUTUBE UPLOADED")
    else:
        print("ℹ️ No videos to upload")


# ▶️ RUN
if __name__ == "__main__":
    process_youtube_pipeline()