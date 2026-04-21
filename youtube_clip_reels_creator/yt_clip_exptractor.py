import os
from yt_dlp import YoutubeDL
from scenedetect import detect, ContentDetector, split_video_ffmpeg
import whisper
from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip

def download_video(search_query):
    """Searches and downloads the most relevant video."""
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4',
        'default_search': 'ytsearch1:',
        'outtmpl': 'input_video.mp4',
    }
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([search_query])
    return "input_video.mp4"

def find_viral_clips(video_path):
    """Uses AI Scene Detection to find interesting moments."""
    print("Detecting scenes...")
    scene_list = detect(video_path, ContentDetector())
    # We'll take a scene that is between 10-30 seconds long
    for i, scene in enumerate(scene_list):
        start, end = scene[0].get_seconds(), scene[1].get_seconds()
        if 10 < (end - start) < 30:
            return start, end
    return 0, 30 # Default to first 30s if no perfect scene found

def create_reel(video_path, start_time, end_time):
    """Crops to 9:16 and adds basic formatting."""
    video = VideoFileClip(video_path).subclip(start_time, end_time)
    
    # 1. Crop to Vertical (9:16)
    w, h = video.size
    target_ratio = 9/16
    target_w = h * target_ratio
    video_cropped = video.crop(x_center=w/2, width=target_w)
    
    # 2. Add 'Viral' Text Overlay (Optional)
    # Note: Requires ImageMagick installed on Mac for TextClip
    # txt_clip = TextClip("MUST WATCH 😱", fontsize=70, color='white', font='Arial-Bold')
    # txt_clip = txt_clip.set_pos('top').set_duration(video.duration)
    
    final = CompositeVideoClip([video_cropped])
    final.write_videofile("viral_reel.mp4", codec="libx264", audio_codec="aac")

# --- EXECUTION ---
query = "funny cat moments 2024" # Change this to your niche
video_file = download_video(query)
start, end = find_viral_clips(video_file)
create_reel(video_file, start, end)
