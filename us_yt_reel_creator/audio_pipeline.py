import os
import subprocess
import pandas as pd
from datetime import datetime
from TTS.api import TTS

# 📂 Config
DB_FILE = "output/content_db.xlsx"
OUTPUT_DIR = "output/audio"
VOICE_FILE = "voices/clean_voice.wav"

# 🎤 Load XTTS model once
tts = TTS(
    model_name="tts_models/multilingual/multi-dataset/xtts_v2",
    gpu=False
)


# 🔊 Generate audio for one story
def generate_audio(text, file_id):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    wav_path = f"{OUTPUT_DIR}/{file_id}.wav"
    mp3_path = f"{OUTPUT_DIR}/{file_id}.mp3"

    print(f"🎤 Generating audio for ID: {file_id}")

    tts.tts_to_file(
        text=text,
        file_path=wav_path,
        speaker_wav=VOICE_FILE,
        language="en"
    )

    # Convert to MP3
    subprocess.run([
        "ffmpeg", "-y",
        "-i", wav_path,
        "-vn",
        "-ar", "44100",
        "-ac", "2",
        "-b:a", "192k",
        mp3_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"✅ Audio done: {mp3_path}")
    return mp3_path


# 📊 Process Excel DB
def process_audio_pipeline():
    if not os.path.exists(DB_FILE):
        print("❌ DB file not found")
        return

    df = pd.read_excel(DB_FILE)

    updated = False

    for index, row in df.iterrows():
        if row["status"] == "NEW":
            try:
                story = row["story"]
                file_id = row["id"]

                # 🎤 Generate audio
                generate_audio(story, file_id)

                # ✅ Update status
                df.at[index, "status"] = "AUDIO_DONE"
                df.at[index, "audio_file"] = f"{OUTPUT_DIR}/{file_id}.mp3"

                updated = True

            except Exception as e:
                print(f"❌ Error for ID {row['id']}: {e}")

    # 💾 Save back to Excel
    if updated:
        df.to_excel(DB_FILE, index=False, engine="openpyxl")
        print("📊 DB Updated: AUDIO_DONE")
    else:
        print("ℹ️ No NEW records found")


# ▶️ RUN
if __name__ == "__main__":
    process_audio_pipeline()