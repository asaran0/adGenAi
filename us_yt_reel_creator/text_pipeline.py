import random
import requests
import pandas as pd
import os
import uuid
from datetime import datetime

API_KEY = "AIzaSyAH4BP8tue4ZSFeAUIayksYKE38A4Uu61g"

OUTPUT_FILE = "output/content_db.xlsx"
topics = [
    "success mindset",
    "failure to success",
    "self discipline",
    "money mindset",
    "loneliness and growth"
]
topic = random.choice(topics)




def generate_content(topic, existing_titles):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"

    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": API_KEY
    }

    prompt = f"""
You are a viral YouTube Shorts creator for USA audience.

Generate content in JSON format:

{{
"title": "short catchy hook title",
"story": "viral emotional short script (80-100 words, short lines)",
"youtube_title": "SEO optimized YouTube title under 60 characters",
"youtube_description": "engaging description with CTA and keywords",
"youtube_tags": "comma separated tags"
}}

Topic: {topic}

Avoid repeating these titles:
{existing_titles[-10:]}

Make it highly emotional, curiosity-driven, and viral.
Return ONLY JSON.
"""

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        print("❌ API Error:", response.text)
        return None

    text = response.json()["candidates"][0]["content"]["parts"][0]["text"]

    try:
        import json
        return json.loads(text)
    except:
        print("❌ JSON Parse Error:", text)
        return None

# 📌 Load existing stories
def load_db():
    if os.path.exists(OUTPUT_FILE):
        return pd.read_excel(OUTPUT_FILE)
    else:
        return pd.DataFrame(columns=[
            "id", "date", "topic", "title", "story",
            "youtube_title", "youtube_description", "youtube_tags",
            "status"
        ])


def save_to_db(rows):
    os.makedirs("output", exist_ok=True)

    df = load_db()
    new_df = pd.DataFrame(rows)

    final_df = pd.concat([df, new_df], ignore_index=True)

    # Remove duplicate titles
    final_df = final_df.drop_duplicates(subset=["title"])

    final_df.to_excel(OUTPUT_FILE, index=False, engine="openpyxl")

    print("✅ Saved to DB (Excel)")



# 📌 Generate story
def generate_story(topic, existing_stories):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"

    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": API_KEY
    }

    prompt = f"""
You are a viral content creator for USA audience.

Generate 1 highly engaging short-form video script.

STRICT RULES:
- Start with a powerful 3-word hook
- Emotional storytelling
- Max 80–150 words
- Simple US English
- Short lines (for subtitles)
- Strong motivational ending
- Complete the story with inspiration

Topic: {topic}

Avoid repeating these ideas:
{existing_stories[-5:]}

Make it completely unique and highly emotional.
"""

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        print("❌ API Error:", response.text)
        return None

    return response.json()["candidates"][0]["content"]["parts"][0]["text"]



def generate_pipeline(topic, count=3):
    db = load_db()
    existing_titles = db["title"].tolist()

    rows = []

    for i in range(count):
        content = generate_content(topic, existing_titles)

        if not content:
            continue

        row = {
            "id": str(uuid.uuid4()),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "topic": topic,
            "title": content["title"],
            "story": content["story"],
            "youtube_title": content["youtube_title"],
            "youtube_description": content["youtube_description"],
            "youtube_tags": content["youtube_tags"],
            "status": "NEW"
        }

        print(f"\n🔥 Generated:\n{content['title']}\n")

        rows.append(row)
        existing_titles.append(content["title"])

    save_to_db(rows)


# ▶️ RUN
if __name__ == "__main__":
    generate_pipeline(topic, count=1)


