import os
from yt_dlp import YoutubeDL
from netshort_ie import NetShortIE
from dramatv_ie import DramaTVIE


def download_video(url):

    ydl_opts = {
        'format': 'best',
        'outtmpl': 'downloads/%(title)s.%(ext)s',
        'verbose': True,  # Enables detailed debug logs in the console
    }

    with YoutubeDL(ydl_opts) as ydl:
        ydl.add_info_extractor(NetShortIE())
        ydl.add_info_extractor(DramaTVIE())
        ydl.download([url])

    return os.path.abspath('downloads')