import yt_dlp
from netshort_ie import NetShortIE
from dramatv_ie import DramaTVIE

url = "https://dramatv.co.uk/videos/the-girl-who-healed-death/episode-4"

ydl_opts = {
    'format': 'best',
    'outtmpl': '%(title)s.%(ext)s',
    'verbose': True, # Enables detailed debug logs in the console
}

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    ydl.add_info_extractor(NetShortIE())
    ydl.add_info_extractor(DramaTVIE())
    ydl.download([url])