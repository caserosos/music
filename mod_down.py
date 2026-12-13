
#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

import os
from queue import Queue

from yt_dlp import YoutubeDL


playlist_cnt = "40"

music_folder = "/home/caser/Music/YTmusic/"


def _get_ydl_options(folder):
    """Build download options for the selected music folder."""

    folder = os.path.abspath(folder)

    os.makedirs(folder, exist_ok=True)

    return {
        "overwrites": False,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "windowsfilenames": True,
        "playlist_items": "1-" + playlist_cnt,
        "format": "bestaudio/best",
        "outtmpl": os.path.join(
            folder,
            "%(channel)s",
            "%(channel)s - %(release_year)s - %(album)s",
            "%(playlist_index)02d - %(title)s.%(ext)s"
        ),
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
        ]
    }


def worker(q: Queue, download_folder=None):
    """Process download URLs until a shutdown signal is received."""

    folder = download_folder or music_folder

    while True:
        url = q.get()

        try:
            if url is None:
                break

            try:
                ydl_options = _get_ydl_options(folder)

                print(f" Downloading: {url}", flush=True)

                with YoutubeDL(ydl_options) as ydl:
                    ydl.download([url])

            except Exception as error:
                print(f" Download failed: {url}", flush=True)
                print(f" Error: {error}", flush=True)

        finally:
            q.task_done()
