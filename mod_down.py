#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8



from queue import Queue
from yt_dlp import YoutubeDL


playlist_cnt = "40"

music_folder = "/home/caser/Music/YTmusic/"

YDL_OPTS = {
    "overwrites": False,
    "quiet": True,
    "no_warnings": True,
    "ignoreerrors": True,
    "windowsfilenames": True,
    "playlist_items": "0-" + playlist_cnt,
    "format": "bestaudio/best",
    "postprocessors": [
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320"
        },
        {
            "key": "FFmpegMetadata"
        },
        {
            "key": "EmbedThumbnail"
        }
    ],
    "outtmpl": (
        music_folder +
        "%(channel)s/%(channel)s - %(release_year)s - %(album)s/"
        "%(playlist_index)02d - %(title)s.%(ext)s"
    )
}


def worker(q: Queue):
    """Process download URLs until a shutdown signal is received."""

    while True:
        url = q.get()

        try:
            if url is None:
                break

            print(f"    Downloading: {url}")

            with YoutubeDL(YDL_OPTS) as ydl:
                ydl.download([url])

        except Exception as error:
            print(f"    Download failed: {url}")
            print(f"    Error: {error}")

        finally:
            q.task_done()
