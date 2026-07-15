import re
from yt_dlp.extractor.common import InfoExtractor

class DramaTVIE(InfoExtractor):
    """Extractor for dramatv.co.uk episodes."""
    _VALID_URL = r'(?i)https?://(?:www\.)?dramatv\.co\.uk/videos/(?P<series>[^/]+)/episode-(?P<id>[^/?#\s]+)/?'

    def _real_extract(self, url):
        mobj = self._match_valid_url(url)
        episode_id = mobj.group('id')
        series_slug = mobj.group('series')
        display_id = f"{series_slug}-ep{episode_id}"

        webpage = self._download_webpage(url, display_id)

        # Extract the title from OpenGraph tags or the <title> tag
        title = self._og_search_title(webpage, default=None) or self._html_search_regex(
            r'<title>(.*?)</title>', webpage, 'title')

        # Search for common video source patterns (m3u8 or mp4)
        video_url = self._search_regex(
            [
                r'file\s*:\s*["\'](https?://[^\s"\']+\.m3u8[^\s"\']*)["\']',
                r'src\s*:\s*["\'](https?://[^\s"\']+\.m3u8[^\s"\']*)["\']',
                r'["\'](https?://[^\s"\']+\.m3u8[^\s"\']*)["\']',
                r'["\'](https?://[^\s"\']+\.mp4[^\s"\']*)["\']',
                r'source\s*:\s*["\']([^"\']+)["\']',
                r'url\s*:\s*["\'](https?://[^\s"\']+)["\']'
            ],
            webpage, 'video URL')

        thumbnail = self._og_search_thumbnail(webpage)

        return {
            'id': display_id,
            'title': title,
            'url': video_url,
            'thumbnail': thumbnail,
            'ext': 'mp4',
            # These sites often require a referer to allow streaming
            'http_headers': {
                'Referer': 'https://dramatv.co.uk/',
            }
        }