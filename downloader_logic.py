# downloader_logic.py
import yt_dlp, os, re, json, urllib.request, requests
from datetime import datetime
from io import BytesIO

REELSHORT_DOMAINS = ("reelshort.com",)
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0",
    "Accept-Language": "en-US,en;q=0.9",
}

class DownloaderLogic:
    def __init__(self):
        self.download_history = []
        self.cookies_file = None

    def get_default_path(self):
        return os.path.join(os.path.expanduser("~"), "Downloads")

    def set_cookies_file(self, path):
        self.cookies_file = path if (path and os.path.exists(path)) else None

    def add_to_history(self, title, type_, res, path):
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_title = os.path.splitext(title)[0]
        self.download_history.insert(0, (clean_title, type_, res, path, date_str))

    def clear_all_history(self):
        self.download_history.clear()

    @staticmethod
    def _clean_error(msg):
        msg = re.sub(r"\x1b\[[0-9;]*m", "", str(msg))
        msg = re.sub(r"^\s*\[[\w.:/-]+\]\s*ERROR\s*[:\-]?\s*", "", msg, flags=re.IGNORECASE)
        return msg.strip()

    @staticmethod
    def is_reelshort(url):
        return any(d in url for d in REELSHORT_DOMAINS)

    @staticmethod
    def _get_next_data(url):
        r = requests.get(url, headers=_HEADERS, timeout=15)
        r.raise_for_status()
        m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                      r.text, re.DOTALL)
        if not m:
            raise Exception("Cannot find video data on ReelShort page.")
        return json.loads(m.group(1)).get("props", {}).get("pageProps", {})

    def _reelshort_series_info(self, url):
        book_id_match = re.search(r"([a-f0-9]{24})", url)
        if not book_id_match:
            raise Exception("Cannot find Book ID in this URL.")
        book_id = book_id_match.group(1)
        slug_match = re.search(r"(?:full-episodes|movie|episodes)/([a-z0-9-]+)-" + book_id, url)
        slug = slug_match.group(1) if slug_match else "drama"
        base = f"https://www.reelshort.com/full-episodes/{slug}-{book_id}"

        pp   = self._get_next_data(base)
        data = pp.get("data", {})
        book_title    = data.get("book_title", "ReelShort Drama")
        chapter_count = data.get("chapter_count", 0)
        paid_start    = data.get("paid_start") or 0

        # collect all chapters across pages
        chapter_list = list(data.get("chapter_list", []))
        page = 2
        while len(chapter_list) < chapter_count:
            try:
                pp2  = self._get_next_data(f"{base}/{page}")
                more = pp2.get("data", {}).get("chapter_list", [])
                if not more: break
                chapter_list.extend(more); page += 1
            except Exception:
                break

        # thumbnail: book cover > video_pic > first episode thumb
        thumb_url = (data.get("book_pic") or data.get("video_pic") or
                     (chapter_list[0].get("video_pic") if chapter_list else ""))
        thumb_bytes = None
        if thumb_url:
            try:
                req = urllib.request.Request(thumb_url, headers=_HEADERS)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    thumb_bytes = BytesIO(resp.read())
            except Exception:
                pass

        return {"book_title": book_title, "book_id": book_id, "slug": slug,
                "chapter_list": chapter_list, "chapter_count": chapter_count,
                "paid_start": paid_start, "thumb_bytes": thumb_bytes}

    def _reelshort_episode_url(self, slug, book_id, serial_number, chapter_id):
        ep_label = "trailer" if serial_number == 0 else f"episode-{serial_number}"
        page_url = f"https://www.reelshort.com/episodes/{ep_label}-{slug}-{book_id}-{chapter_id}"
        pp = self._get_next_data(page_url)
        ep = pp.get("data", {})
        return ep.get("video_url", ""), ep.get("video_pic", "")

    def fetch_info(self, url):
        if self.is_reelshort(url):
            try:
                info     = self._reelshort_series_info(url)
                ep_count = len(info["chapter_list"])
                return {"title": info["book_title"], "uploader": "ReelShort",
                        "duration_str": f"{ep_count} episodes",
                        "thumbnail_bytes": info["thumb_bytes"],
                        "is_playlist": True, "episode_count": ep_count,
                        "needs_cookies": False, "_reelshort": info}
            except Exception as e:
                raise Exception(f"ReelShort: {self._clean_error(str(e))}")

        if ".m3u8" in url.lower():
            return {"title": "HLS Stream", "uploader": "", "duration_str": "HLS/m3u8",
                    "thumbnail_bytes": None, "is_playlist": False,
                    "episode_count": 0, "needs_cookies": False}

        ydl_opts = {"quiet": True, "no_warnings": True,
                    "skip_download": True, "extract_flat": "in_playlist"}
        if self.cookies_file:
            ydl_opts["cookiefile"] = self.cookies_file
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError as e:
            clean = self._clean_error(str(e))
            if "unsupported url" in clean.lower():
                domain = url.split("/")[2] if "//" in url else url
                raise Exception(f"Site '{domain}' is not supported.")
            raise Exception(clean or str(e))
        except Exception as e:
            raise Exception(self._clean_error(str(e)) or str(e))

        if info is None:
            raise Exception("Could not fetch video info.")

        is_playlist = info.get("_type") == "playlist"
        if is_playlist:
            entries      = [e for e in info.get("entries", []) if e]
            episode_count = len(entries)
            thumbnail_url = info.get("thumbnail") or (entries[0].get("thumbnail") if entries else None)
            title = info.get("title", "Playlist")
            uploader = info.get("uploader") or info.get("channel") or ""
            duration_str = f"{episode_count} episodes"
        else:
            episode_count = 0
            thumbnail_url = info.get("thumbnail")
            title    = info.get("title", "Unknown")
            uploader = info.get("uploader") or info.get("channel") or ""
            secs     = info.get("duration") or 0
            h,m,s    = int(secs//3600), int((secs%3600)//60), int(secs%60)
            duration_str = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

        thumb_bytes = None
        if thumbnail_url:
            try:
                req = urllib.request.Request(thumbnail_url, headers=_HEADERS)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    thumb_bytes = BytesIO(resp.read())
            except Exception:
                pass

        return {"title": title, "uploader": uploader, "duration_str": duration_str,
                "thumbnail_bytes": thumb_bytes, "is_playlist": is_playlist,
                "episode_count": episode_count, "needs_cookies": False}

    def process_download(self, url, save_path, selected_format, selected_quality,
                         progress_callback, success_callback, error_callback,
                         download_playlist=False, preview_info=None):
        if not url:
            error_callback("Please enter a URL first!"); return
        if not os.path.exists(save_path):
            error_callback("Save path does not exist!"); return

        res_map = {"4K (2160p)":"2160","2K (1440p)":"1440","1080p":"1080","720p":"720","480p":"480"}
        if "Audio" in selected_format:
            codec = "mp3" if "MP3" in selected_format else "m4a"
            fmt   = "bestaudio/best"
            pp    = [{"key":"FFmpegExtractAudio","preferredcodec":codec,"preferredquality":"192"}]
            file_type = f"Audio ({codec.upper()})"; resolution_log = selected_quality
        else:
            out_ext = "mp4" if "MP4" in selected_format else "mkv"
            fmt = ("bestvideo+bestaudio/best" if selected_quality == "Best Available"
                   else f"bestvideo[height<={res_map.get(selected_quality,'1080')}]+bestaudio/best")
            pp  = [{"key":"FFmpegVideoConvertor","preferedformat":out_ext}]
            file_type = f"Video ({out_ext.upper()})"; resolution_log = selected_quality

        if self.is_reelshort(url):
            error_callback("Use the ReelShort window to download ReelShort videos."); return

        outtmpl = (f"{save_path}/%(playlist_title)s/%(playlist_index)s - %(title)s.%(ext)s"
                   if download_playlist else f"{save_path}/%(title)s.%(ext)s")
        ydl_opts = {"outtmpl": outtmpl, "progress_hooks": [progress_callback],
                    "noplaylist": not download_playlist, "format": fmt,
                    "postprocessors": pp, "ignoreerrors": download_playlist, "quiet": True}
        if self.cookies_file:
            ydl_opts["cookiefile"] = self.cookies_file
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(url, download=False)
                if download_playlist and info_dict and info_dict.get("_type") == "playlist":
                    playlist_title = info_dict.get("title","Playlist")
                    entries = info_dict.get("entries",[])
                    total   = len([e for e in entries if e])
                    ydl.download([url])
                    display_title = f"{playlist_title} ({total} episodes)"
                else:
                    display_title = info_dict.get("title","Unknown Title") if info_dict else os.path.basename(url)
                    ydl.download([url])
            self.add_to_history(display_title, file_type, resolution_log, save_path)
            success_callback(display_title)
        except Exception as e:
            error_callback(self._clean_error(str(e)) or str(e))
