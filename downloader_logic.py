# downloader_logic.py
import yt_dlp, os, re, json, urllib.request, requests
from datetime import datetime
from io import BytesIO

REELSHORT_DOMAINS = ("reelshort.com",)
DRAMABOX_DOMAINS  = ("dramaboxdb.com", "dramabox.com", "dramaboxapp.com")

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
    def is_dramabox(url):
        return any(d in url for d in DRAMABOX_DOMAINS)

    @staticmethod
    def is_supported_drama_site(url):
        return DownloaderLogic.is_reelshort(url) or DownloaderLogic.is_dramabox(url)

    # ── shared helper ──────────────────────────────────────────────────────
    @staticmethod
    def _get_next_data(url):
        r = requests.get(url, headers=_HEADERS, timeout=15)
        r.raise_for_status()
        m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                      r.text, re.DOTALL)
        if not m:
            raise Exception("Cannot find video data on page (__NEXT_DATA__ missing).")
        return json.loads(m.group(1)).get("props", {}).get("pageProps", {})

    @staticmethod
    def _fetch_thumb(url):
        if not url:
            return None
        try:
            req = urllib.request.Request(url, headers=_HEADERS)
            with urllib.request.urlopen(req, timeout=10) as resp:
                return BytesIO(resp.read())
        except Exception:
            return None

    # ── ReelShort ──────────────────────────────────────────────────────────
    def _reelshort_series_info(self, url):
        book_id_match = re.search(r"([a-f0-9]{24})", url)
        if not book_id_match:
            raise Exception("Cannot find Book ID in this ReelShort URL.")
        book_id = book_id_match.group(1)
        slug_match = re.search(r"(?:full-episodes|movie|episodes)/([a-z0-9-]+)-" + book_id, url)
        slug = slug_match.group(1) if slug_match else "drama"
        base = f"https://www.reelshort.com/full-episodes/{slug}-{book_id}"

        pp   = self._get_next_data(base)
        data = pp.get("data", {})
        book_title    = data.get("book_title", "ReelShort Drama")
        chapter_count = data.get("chapter_count", 0)
        paid_start    = data.get("paid_start") or 0

        chapter_list = list(data.get("chapter_list", []))
        page = 2
        while len(chapter_list) < chapter_count:
            try:
                pp2  = self._get_next_data(f"{base}/{page}")
                more = pp2.get("data", {}).get("chapter_list", [])
                if not more:
                    break
                chapter_list.extend(more)
                page += 1
            except Exception:
                break

        # book_pic is NOT on the series listing page — fetch it from episode 1
        # The episode page has: data.book_pic (vertical poster) and data.video_pic (scene snapshot)
        book_pic = ""
        if chapter_list:
            first = chapter_list[0]
            cid    = first.get("chapter_id", "")
            serial = first.get("serial_number", 1)
            try:
                ep_label = "trailer" if serial == 0 else f"episode-{serial}"
                ep_url   = f"https://www.reelshort.com/episodes/{ep_label}-{slug}-{book_id}-{cid}"
                ep_pp    = self._get_next_data(ep_url)
                book_pic = ep_pp.get("data", {}).get("book_pic", "")
                # also fill in chapter_count / paid_start if missing from series page
                if not chapter_count:
                    chapter_count = ep_pp.get("data", {}).get("chapter_count", 0)
                if not paid_start:
                    paid_start = ep_pp.get("data", {}).get("paid_start") or 0
            except Exception:
                pass

        thumb_bytes = self._fetch_thumb(book_pic)

        return {"site": "reelshort",
                "book_title": book_title, "book_id": book_id, "slug": slug,
                "chapter_list": chapter_list, "chapter_count": chapter_count,
                "paid_start": paid_start, "thumb_bytes": thumb_bytes}

    def _reelshort_episode_url(self, slug, book_id, serial_number, chapter_id):
        ep_label = "trailer" if serial_number == 0 else f"episode-{serial_number}"
        page_url = f"https://www.reelshort.com/episodes/{ep_label}-{slug}-{book_id}-{chapter_id}"
        pp = self._get_next_data(page_url)
        ep = pp.get("data", {})
        return ep.get("video_url", ""), ep.get("video_pic", "")

    # ── DramaBox ───────────────────────────────────────────────────────────
    def _dramabox_series_info(self, url):
        # URL patterns:
        #   https://www.dramaboxdb.com/movie/42000020646/the-stand-in-bride-she-rules-it-all
        #   https://www.dramabox.com/drama/42000004343/If-I-Never-Loved-You
        book_id_match = re.search(r"/(?:movie|drama)/(\d+)", url)
        if not book_id_match:
            raise Exception("Cannot find numeric Book ID in this DramaBox URL.")
        book_id = book_id_match.group(1)

        # normalise to official dramaboxdb.com domain
        slug_match = re.search(r"/(?:movie|drama)/\d+/([^/?#]+)", url)
        slug = slug_match.group(1) if slug_match else "drama"
        base_url = f"https://www.dramaboxdb.com/movie/{book_id}/{slug}"

        pp   = self._get_next_data(base_url)
        data = pp.get("data", {})

        # DramaBox __NEXT_DATA__ keys differ from ReelShort
        book_title    = (data.get("bookName") or data.get("book_title") or
                         data.get("name") or "DramaBox Drama")
        chapter_count = data.get("chapterCount") or data.get("chapter_count") or 0
        paid_start    = data.get("paidStart") or data.get("paid_start") or 0

        # chapters may already be in data
        raw_chapters = data.get("chapters") or data.get("chapter_list") or []

        # convert to unified format (same keys as ReelShort)
        chapter_list = []
        for ch in raw_chapters:
            chapter_list.append({
                "chapter_id":     str(ch.get("id") or ch.get("chapter_id") or ch.get("chapterId", "")),
                "serial_number":  int(ch.get("episode") or ch.get("serialNumber") or
                                      ch.get("serial_number") or ch.get("chapterIndex") or 0),
                "title":          ch.get("name") or ch.get("title") or "",
                "video_pic":      ch.get("cover") or ch.get("video_pic") or "",
                "unlocked":       ch.get("unlocked", True),
            })

        # sort by serial number
        chapter_list.sort(key=lambda x: x["serial_number"])

        # thumbnail: book cover field
        thumb_url = (data.get("cover") or data.get("bookCover") or
                     data.get("book_pic") or data.get("video_pic") or
                     (chapter_list[0].get("video_pic") if chapter_list else ""))
        thumb_bytes = self._fetch_thumb(thumb_url)

        return {"site": "dramabox",
                "book_title": book_title, "book_id": book_id, "slug": slug,
                "chapter_list": chapter_list, "chapter_count": chapter_count,
                "paid_start": paid_start, "thumb_bytes": thumb_bytes}

    def _dramabox_episode_url(self, book_id, slug, serial_number, chapter_id):
        """Get the direct video URL for one DramaBox episode."""
        # Episode page URL pattern
        ep_slug = "trailer" if serial_number == 0 else f"episode-{serial_number}"
        page_url = f"https://www.dramaboxdb.com/movie/{book_id}/{slug}/{ep_slug}"

        try:
            pp = self._get_next_data(page_url)
            ep = pp.get("data", {})
            # DramaBox may use video_url, videoUrl, or source
            vurl = (ep.get("video_url") or ep.get("videoUrl") or
                    ep.get("source") or ep.get("videoSource") or "")
            if vurl:
                return vurl, ep.get("video_pic") or ep.get("cover") or ""
        except Exception:
            pass

        # Fallback: try fetching raw page and extracting <source src="...mp4">
        try:
            r = requests.get(page_url, headers=_HEADERS, timeout=15)
            m = re.search(
                r'<source\s+src="(https://[^"]*hwztvideo[^"]*\.mp4[^"]*)"',
                r.text
            )
            if m:
                return m.group(1), ""
            # also try __NEXT_DATA__ for video_url in any nested object
            nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.DOTALL)
            if nd:
                text = nd.group(1)
                vm = re.search(r'"video_url"\s*:\s*"([^"]+)"', text)
                if not vm:
                    vm = re.search(r'"videoUrl"\s*:\s*"([^"]+)"', text)
                if vm:
                    return vm.group(1), ""
        except Exception:
            pass

        return "", ""

    # ── unified series info (called by UI) ────────────────────────────────
    def get_series_info(self, url):
        """Returns unified series dict for both ReelShort and DramaBox."""
        if self.is_reelshort(url):
            return self._reelshort_series_info(url)
        elif self.is_dramabox(url):
            return self._dramabox_series_info(url)
        else:
            raise Exception(f"URL is not a supported drama site.")

    def get_episode_video_url(self, series, chapter):
        """Returns (video_url, thumb_url) for one chapter/episode."""
        site = series.get("site", "reelshort")
        if site == "reelshort":
            return self._reelshort_episode_url(
                series["slug"], series["book_id"],
                chapter["serial_number"], chapter["chapter_id"]
            )
        else:  # dramabox
            return self._dramabox_episode_url(
                series["book_id"], series["slug"],
                chapter["serial_number"], chapter["chapter_id"]
            )

    # ── fetch_info (for main window preview) ──────────────────────────────
    def fetch_info(self, url):
        if self.is_supported_drama_site(url):
            try:
                info     = self.get_series_info(url)
                ep_count = len(info["chapter_list"])
                site_name = "ReelShort" if info["site"] == "reelshort" else "DramaBox"
                return {"title": info["book_title"], "uploader": site_name,
                        "duration_str": f"{ep_count} episodes",
                        "thumbnail_bytes": info["thumb_bytes"],
                        "is_playlist": True, "episode_count": ep_count,
                        "needs_cookies": False, "_series": info}
            except Exception as e:
                raise Exception(f"{self._clean_error(str(e))}")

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
            entries       = [e for e in info.get("entries", []) if e]
            episode_count = len(entries)
            thumbnail_url = info.get("thumbnail") or (entries[0].get("thumbnail") if entries else None)
            title    = info.get("title", "Playlist")
            uploader = info.get("uploader") or info.get("channel") or ""
            duration_str = f"{episode_count} episodes"
        else:
            episode_count = 0
            thumbnail_url = info.get("thumbnail")
            title    = info.get("title", "Unknown")
            uploader = info.get("uploader") or info.get("channel") or ""
            secs     = info.get("duration") or 0
            h, m, s  = int(secs//3600), int((secs%3600)//60), int(secs%60)
            duration_str = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

        thumb_bytes = self._fetch_thumb(thumbnail_url)

        return {"title": title, "uploader": uploader, "duration_str": duration_str,
                "thumbnail_bytes": thumb_bytes, "is_playlist": is_playlist,
                "episode_count": episode_count, "needs_cookies": False}

    # ── process_download (main window) ────────────────────────────────────
    def process_download(self, url, save_path, selected_format, selected_quality,
                         progress_callback, success_callback, error_callback,
                         download_playlist=False, preview_info=None):
        if not url:
            error_callback("Please enter a URL first!"); return
        if not os.path.exists(save_path):
            error_callback("Save path does not exist!"); return

        if self.is_supported_drama_site(url):
            error_callback("Use the Drama window to download ReelShort / DramaBox videos.")
            return

        res_map = {"4K (2160p)": "2160", "2K (1440p)": "1440",
                   "1080p": "1080", "720p": "720", "480p": "480"}
        if "Audio" in selected_format:
            codec = "mp3" if "MP3" in selected_format else "m4a"
            fmt   = "bestaudio/best"
            pp    = [{"key": "FFmpegExtractAudio", "preferredcodec": codec,
                      "preferredquality": "192"}]
            file_type = f"Audio ({codec.upper()})"; resolution_log = selected_quality
        else:
            out_ext = "mp4" if "MP4" in selected_format else "mkv"
            fmt = ("bestvideo+bestaudio/best" if selected_quality == "Best Available"
                   else f"bestvideo[height<={res_map.get(selected_quality,'1080')}]+bestaudio/best")
            pp  = [{"key": "FFmpegVideoConvertor", "preferedformat": out_ext}]
            file_type = f"Video ({out_ext.upper()})"; resolution_log = selected_quality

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
                    playlist_title = info_dict.get("title", "Playlist")
                    entries = info_dict.get("entries", [])
                    total   = len([e for e in entries if e])
                    ydl.download([url])
                    display_title = f"{playlist_title} ({total} episodes)"
                else:
                    display_title = (info_dict.get("title", "Unknown Title")
                                     if info_dict else os.path.basename(url))
                    ydl.download([url])
            self.add_to_history(display_title, file_type, resolution_log, save_path)
            success_callback(display_title)
        except Exception as e:
            error_callback(self._clean_error(str(e)) or str(e))
