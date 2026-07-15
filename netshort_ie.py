import re
from yt_dlp.extractor.common import InfoExtractor

class NetShortIE(InfoExtractor):
    """Extractor for netshort.com episodes."""
    # This regex matches the URL pattern you provided
    _VALID_URL = r'(?i)https?://(?:www\.)?netshort\.com/episode/(?:[^/]+-)?(?P<id>\d+)/?'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)

        # DEBUG: Save the webpage to a file to inspect the structure
        # with open('debug_page.html', 'w', encoding='utf-8') as f:
        #     f.write(webpage)

        # Attempt to find JSON data hidden in a script tag (e.g., window.__INITIAL_STATE__)
        # _search_json_data automatically handles finding the JSON within a string
        json_data = self._search_json_data(r'window\.__INITIAL_STATE__\s*=', webpage, 'initial state', video_id, default={})
        
        # 1. Extract the title (Netshort usually has it in OpenGraph tags)
        title = self._og_search_title(webpage, default=None) or self._html_search_regex(
            r'<title>(.*?)</title>', webpage, 'title')

        # 2. Extract the video URL
        # Note: These sites often hide URLs in JSON blobs or script tags.
        # This is a generic search for common streaming formats (m3u8/mp4) inside the HTML.
        video_url = self._search_regex(
            [
                r'["\'](https?://[^\s"\']+\.m3u8[^\s"\']*)["\']',
                r'["\'](https?://[^\s"\']+\.mp4[^\s"\']*)["\']',
                r'video_url\s*:\s*["\']([^"\']+)["\']'
            ],
            webpage, 'video URL')

        # 3. Extract thumbnail (optional)
        thumbnail = self._og_search_thumbnail(webpage)

        return {
            'id': video_id,
            'title': title,
            'url': video_url,
            'thumbnail': thumbnail,
            'ext': 'mp4',
            # Pass headers if the server requires a referer to stream
            'http_headers': {
                'Referer': 'https://netshort.com/',
            }
        }