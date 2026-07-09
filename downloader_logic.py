# downloader_logic.py
import yt_dlp
import os
from datetime import datetime

class DownloaderLogic:
    def __init__(self):
        self.download_history = []

    def get_default_path(self):
        return os.path.join(os.path.expanduser("~"), "Downloads")

    def add_to_history(self, title, type_, res, path):
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_title = os.path.splitext(title)[0]
        self.download_history.insert(0, (clean_title, type_, res, path, date_str))

    def clear_all_history(self):
        self.download_history.clear()

    def process_download(self, url, save_path, selected_format, selected_quality, progress_callback, success_callback, error_callback):
        if not url:
            error_callback("សូមបញ្ចូល URL វីដេអូជាមុនសិន!")
            return
        if not os.path.exists(save_path):
            error_callback("ទីតាំងរក្សាទុកមិនត្រឹមត្រូវឡើយ!")
            return

        ydl_opts = {
            'outtmpl': f'{save_path}/%(title)s.%(ext)s',
            'progress_hooks': [progress_callback],
            'noplaylist': True
        }

        res_map = {"4K (2160p)": "2160", "2K (1440p)": "1440", "1080p": "1080", "720p": "720", "480p": "480"}

        if "Audio" in selected_format:
            codec = 'mp3' if 'MP3' in selected_format else 'm4a'
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': codec, 'preferredquality': '192'}]
            file_type = f"Audio ({codec.upper()})"
            resolution_log = selected_quality
        else:
            ext = 'mp4' if 'MP4' in selected_format else 'mkv'
            ydl_opts['format'] = 'bestvideo+bestaudio/best' if selected_quality == "Best Available" else f'bestvideo[height<={res_map.get(selected_quality, "1080")}]+bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegVideoConvertor', 'preferedformat': ext}]
            file_type = f"Video ({ext.upper()})"
            resolution_log = selected_quality

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(url, download=False)
                video_title = info_dict.get('title', 'Unknown Title')
                ydl.download([url])
            
            self.add_to_history(video_title, file_type, resolution_log, save_path)
            success_callback(video_title)
        except Exception as e:
            error_callback(str(e))