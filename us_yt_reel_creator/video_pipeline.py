import requests
import os
import pandas as pd
import numpy as np
from moviepy.editor import *
from PIL import Image, ImageDraw, ImageFont
import random

# 📂 CONFIG
DB_FILE = "output/content_db.xlsx"
AUDIO_DIR = "output/audio"
VIDEO_DIR = "output/video"
ASSETS_DIR = "assets"
CACHE_INDEX_FILE = f"{ASSETS_DIR}/cache_index.json"

font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
if not os.path.exists(font_path):
    font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"

os.makedirs(VIDEO_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

PEXELS_API_KEY = "8DRN6mB3iaPHTQO6mlPM5d9P2lt9l8l3SKGNVqpcn1wfJ3XvmX1UR23c"

import json

def optimize_hook(story):
    lines = story.split(".")
    first = lines[0] if lines else story

    # 🔥 aggressive viral hooks
    hooks = [
        f"Nobody talks about this: {first}",
        f"This will change your mindset forever.",
        f"Watch this before it's too late.",
        f"99% people fail because of this.",
        f"The harsh truth is: {first}",
    ]

    import random
    return random.choice(hooks)

def get_retention_weights(n):
    """
    Creates a viral pacing curve:
    start fast → slow middle → strong ending
    """
    weights = []

    for i in range(n):
        if i < n * 0.2:
            weights.append(1.5)  # fast hook
        elif i < n * 0.7:
            weights.append(1.0)  # normal
        else:
            weights.append(1.3)  # strong ending

    total = sum(weights)
    return [w / total for w in weights]

def get_retention_weights(n):
    """
    Creates a viral pacing curve:
    start fast → slow middle → strong ending
    """
    weights = []

    for i in range(n):
        if i < n * 0.2:
            weights.append(1.5)  # fast hook
        elif i < n * 0.7:
            weights.append(1.0)  # normal
        else:
            weights.append(1.3)  # strong ending

    total = sum(weights)
    return [w / total for w in weights]

def load_cache_index():
    if not os.path.exists(CACHE_INDEX_FILE):
        return {}
    with open(CACHE_INDEX_FILE, "r") as f:
        return json.load(f)

def save_cache_index(data):
    with open(CACHE_INDEX_FILE, "w") as f:
        json.dump(data, f, indent=2)

def split_story_into_scenes(text):
    import re
    sentences = re.split(r'[.!?\n]', text)
    return [s.strip() for s in sentences if s.strip()]


def extract_keywords(sentence):
    sentence = sentence.lower()

    # simple emotion + keyword mapping (fast & effective)
    keywords = []

    if any(word in sentence for word in ["alone", "dark", "pain", "fail"]):
        keywords.append("struggle failure dark")

    if any(word in sentence for word in ["success", "win", "achieve"]):
        keywords.append("success winning achievement")

    if any(word in sentence for word in ["dream", "future", "goal"]):
        keywords.append("dream goals ambition")

    if any(word in sentence for word in ["work", "grind", "effort"]):
        keywords.append("hard work hustle")

    if any(word in sentence for word in ["life", "journey"]):
        keywords.append("life journey cinematic")

    # fallback
    if not keywords:
        keywords.append("motivation cinematic")

    return random.choice(keywords)

def download_video_for_query(query, index):
    try:
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": PEXELS_API_KEY}
        params = {"query": query, "per_page": 1}

        res = requests.get(url, headers=headers, params=params).json()

        video_url = res["videos"][0]["video_files"][0]["link"]

        path = f"{ASSETS_DIR}/scene_{index}.mp4"

        r = requests.get(video_url, stream=True)
        if r.status_code != 200:
            return None

        with open(path, "wb") as f:
            for chunk in r.iter_content(1024):
                f.write(chunk)

        return path

    except:
        return None
    
def download_videos_for_scene(query, count=3):
    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": PEXELS_API_KEY}
    params = {"query": query, "per_page": count}

    res = requests.get(url, headers=headers, params=params).json()

    paths = []

    for i, video in enumerate(res.get("videos", [])):
        try:
            files = video.get("video_files", [])

            # 🎯 pick best quality (avoid tiny clips)
            best_file = max(files, key=lambda x: x.get("width", 0))

            video_url = best_file["link"]
            path = f"{ASSETS_DIR}/scene_{query.replace(' ', '_')}_{i}.mp4"

            if os.path.exists(path):
                paths.append(path)
                continue

            r = requests.get(video_url, stream=True)
            if r.status_code != 200:
                continue

            with open(path, "wb") as f:
                for chunk in r.iter_content(1024):
                    f.write(chunk)

            if os.path.getsize(path) > 500000:  # avoid tiny videos
                paths.append(path)

        except:
            continue

    return paths

def download_videos_with_cache(query, count=10):  # 🔥 increased count
    cache_index = load_cache_index()

    safe_query = query.replace(" ", "_")
    cache_dir = f"{ASSETS_DIR}/cache/{safe_query}"
    os.makedirs(cache_dir, exist_ok=True)

    cached_files = cache_index.get(query, [])
    cached_files = [f for f in cached_files if os.path.exists(f)]

    # 🎯 target minimum cache size
    TARGET_CACHE = 12

    if len(cached_files) >= TARGET_CACHE:
        print(f"⚡ Using cache_index for: {query}")
        return cached_files

    print(f"🌐 Expanding cache for: {query}")

    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": PEXELS_API_KEY}
    params = {"query": query, "per_page": TARGET_CACHE}

    res = requests.get(url, headers=headers, params=params).json()

    new_files = []

    for i, video in enumerate(res.get("videos", [])):
        try:
            files = video.get("video_files", [])
            if not files:
                continue

            best_file = max(files, key=lambda x: x.get("width", 0))
            video_url = best_file["link"]

            file_path = f"{cache_dir}/{safe_query}_{len(cached_files)+i}.mp4"

            if os.path.exists(file_path):
                new_files.append(file_path)
                continue

            r = requests.get(video_url, stream=True)
            if r.status_code != 200:
                continue

            with open(file_path, "wb") as f:
                for chunk in r.iter_content(1024):
                    f.write(chunk)

            if os.path.getsize(file_path) > 500000:
                new_files.append(file_path)

        except:
            continue

    all_files = cached_files + new_files
    cache_index[query] = all_files
    save_cache_index(cache_index)

    return all_files

def create_background_video(story, duration):
    scenes = split_story_into_scenes(story)

    if not scenes:
        return ColorClip((1080,1920), color=(20,20,20)).set_duration(duration)

    all_clips = []
    weights = get_retention_weights(len(scenes))

    for i, scene in enumerate(scenes):
        try:
            scene_duration = duration * weights[i]
            query = extract_keywords(scene)
            print(f"🎥 Scene {i+1}: {query}")

            video_paths = download_videos_with_cache(query, count=12)

            if len(video_paths) < 5:
                print("⚠️ Low cache → retrying download")
                video_paths = download_videos_with_cache(query, count=12)

            random.shuffle(video_paths)

            # 🎬 timeline-based clips (FIXED)
            timeline_clips = []
            current_time = 0
            current_scene_time = 0

            MIN_CLIP = 4
            MAX_CLIP = 8
            FADE_DURATION = 0.3
            SAFE_MARGIN = 0.2  # remove black edges

            while current_scene_time < scene_duration:
                path = random.choice(video_paths)

                try:
                    clip = VideoFileClip(path).without_audio()
                    clip = crop_to_vertical(clip)

                    clip_len = random.uniform(MIN_CLIP, MAX_CLIP)

                    max_start = max(0, clip.duration - clip_len)
                    start = random.uniform(0, max_start)

                    # 🔥 trim edges to avoid black frames
                    start = min(start + SAFE_MARGIN, clip.duration - clip_len)
                    end = start + clip_len - SAFE_MARGIN

                    if end <= start:
                        continue

                    subclip = clip.subclip(start, end)

                    remaining = scene_duration - current_scene_time
                    subclip = subclip.subclip(0, min(subclip.duration, remaining))

                    # 🔥 KEY FIX → place clip on timeline
                    subclip = subclip.set_start(current_time)
                    # 🔥 smooth fade
                    subclip = subclip.crossfadein(FADE_DURATION)

                    # slight zoom (nice effect)
                    subclip = subclip.resize(lambda t: 1 + 0.02*t)

                    timeline_clips.append(subclip)

                    # 🔥 overlap logic (prevents black gap)
                    current_time += subclip.duration - FADE_DURATION
                    current_scene_time += subclip.duration

                except Exception as e:
                    print("⚠️ Clip error:", e)
                    continue

            if timeline_clips:
                scene_video = CompositeVideoClip(
                    timeline_clips,
                    size=(1080,1920)
                ).set_duration(scene_duration)

                all_clips.append(scene_video)

        except Exception as e:
            print("⚠️ Scene error:", e)
            continue

    if not all_clips:
        return ColorClip((1080,1920), color=(20,20,20)).set_duration(duration)

    # 🔥 FINAL JOIN (NO BLACK FRAMES)
    final_video = concatenate_videoclips(all_clips, method="chain")

    # 🎯 ensure exact duration
    if final_video.duration < duration:
        print("⚠️ Extending video to match audio")
        final_video = final_video.loop(duration=duration)
    else:
        final_video = final_video.subclip(0, duration)

    return final_video
# 🎯 FIX CROPPING (NO BLACK BARS)
def crop_to_vertical(video):
    w, h = video.size
    target_ratio = 9 / 16

    if (w / h) > target_ratio:
        new_w = int(h * target_ratio)
        x_center = w // 2
        video = video.crop(x_center - new_w//2, 0, x_center + new_w//2, h)
    else:
        new_h = int(w / target_ratio)
        y_center = h // 2
        video = video.crop(0, y_center - new_h//2, w, y_center + new_h//2)

    return video.resize((1080, 1920))


# 🎬 MULTI VIDEO BACKGROUND

# 🧠 SPLIT INTO PHRASES (NO FAST FLICKER)

def split_into_sentences(text):
    import re
    sentences = re.split(r'[.!?\n]', text)
    return [s.strip() for s in sentences if s.strip()]

def create_pro_subtitles(text, duration):
    import re

    sentences = re.split(r'[.!?\n]', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    clips = []

    # safer font size (clean look)
    font = ImageFont.truetype(font_path, 55)

    total_words = len(text.split())
    current_time = 0

    for sentence in sentences:
        words = sentence.split()

        # ⏱️ dynamic duration based on words (more natural sync)
        sentence_duration = duration * (len(words) / max(total_words, 1))

        # 🖼️ create transparent image
        img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # 📏 split into 2 lines if long
        if len(words) > 6:
            half = len(words) // 2
            line1 = " ".join(words[:half])
            line2 = " ".join(words[half:])
        else:
            line1 = sentence
            line2 = ""

        # 📍 bottom position (1 inch above bottom)
        y_base = 1550

        # shadow for readability
        def draw_text_centered(text, y):
            w = draw.textlength(text, font=font)
            x = (1080 - w) / 2

            draw.text((x+2, y+2), text, font=font, fill=(0,0,0,180))
            draw.text((x, y), text, font=font, fill=(255,255,255,255))

        draw_text_centered(line1, y_base)
        if line2:
            draw_text_centered(line2, y_base + 70)

        # 🎬 create clip
        clip = ImageClip(np.array(img)).set_duration(sentence_duration)

        # ✨ smooth fade (no flicker)
        # clip = clip.fadein(0.3).fadeout(0.3)
        clip = clip.resize(lambda t: 1 + 0.02*t)

        clip = clip.set_start(current_time)
        clips.append(clip)

        current_time += sentence_duration

    return CompositeVideoClip(clips, size=(1080, 1920))

# 🎬 CREATE VIDEO
def create_viral_video(file_id, story):
    audio_path = f"{AUDIO_DIR}/{file_id}.mp3"
    video_path = f"{VIDEO_DIR}/{file_id}.mp4"

    if not os.path.exists(audio_path):
        print(f"❌ Missing audio: {file_id}")
        return None

    print(f"🎬 Creating video: {file_id}")

    audio = AudioFileClip(audio_path)
    duration = audio.duration

    # 🎥 background
    bg = create_background_video(story, duration)

    # 🎯 subtitles
    subtitles = create_pro_subtitles(story, duration)

    # 🌑 overlay
    overlay = ColorClip((1080,1920), color=(0,0,0)).set_opacity(0.25).set_duration(duration)
    # overlay = ColorClip((1080,1920), color=(0,0,0)).set_opacity(0.2)
    # 🎬 final

    hook_text = optimize_hook(story)

    hook_img = Image.new("RGBA", (1080,1920), (0,0,0,0))
    draw = ImageDraw.Draw(hook_img)
    font = ImageFont.truetype(font_path, 80)

    w = draw.textlength(hook_text, font=font)
    x = (1080 - w) / 2

    draw.text((x+2, 300+2), hook_text, font=font, fill=(0,0,0,180))
    draw.text((x, 300), hook_text, font=font, fill=(255,255,255,255))

    hook_clip = ImageClip(np.array(hook_img)).set_duration(3)
    hook_clip = hook_clip.fadein(0.3).fadeout(0.3)

    final = CompositeVideoClip([
    bg,
    overlay,
    subtitles,
    hook_clip
    ])

    final = final.set_audio(audio)

    # ✅ CRITICAL FIX (prevents corruption)
    final.write_videofile(
        video_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        threads=4
    )

    return video_path

# 🎵 ADD MUSIC
def add_music(video_path):
    try:
        music_path = f"{ASSETS_DIR}/music.mp3"

        if not os.path.exists(music_path):
            return video_path

        video = VideoFileClip(video_path)
        music = AudioFileClip(music_path).volumex(0.2).set_duration(video.duration)

        final_audio = CompositeAudioClip([video.audio, music])
        final = video.set_audio(final_audio)

        final_path = video_path.replace(".mp4", "_final.mp4")
        final.write_videofile(final_path, fps=30)

        return final_path

    except Exception as e:
        print("⚠️ Music skipped:", e)
        return video_path


# 📊 PIPELINE
def process_video_pipeline():
    if not os.path.exists(DB_FILE):
        print("❌ DB not found")
        return

    df = pd.read_excel(DB_FILE)
    updated = False

    for index, row in df.iterrows():
        if row["status"] == "AUDIO_DONE":
            try:
                file_id = row["id"]
                story = row["story"]

                video_file = create_viral_video(file_id, story)

                if video_file:
                    final_video = add_music(video_file)

                    df.at[index, "status"] = "VIDEO_DONE"
                    df.at[index, "video_file"] = final_video
                    updated = True

            except Exception as e:
                print(f"❌ Error for {row['id']}: {e}")

    if updated:
        df.to_excel(DB_FILE, index=False, engine="openpyxl")
        print("📊 DB Updated → VIDEO_DONE")
    else:
        print("ℹ️ No AUDIO_DONE records")


# ▶️ RUN
if __name__ == "__main__":
    process_video_pipeline()