#!/usr/bin/env /home/caser/Documents/Python/00PyVEnv/Py312/bin/python3
# coding: utf-8
###!/usr/bin/env python3.10


# Import libraries
# import time
import subprocess
import os
from time import sleep
from datetime import datetime as dt
from queue import Queue
from yt_dlp import YoutubeDL



playlist_cnt = str(40)
music_folder = '/home/caser/Music/YTmusic/' # change will not impact main.py
YDL_OPTS = {
    'overwrites': False,
    'quiet': True,
    'no_warnings': True,
    'ignoreerrors':  True,
    'windowsfilenames':  True,
    'playlist_items': ('0-' + playlist_cnt),
    #'format': 'ba[ext=m4a]/ba[ext=mp3]/ba',
    'format': 'bestaudio/best',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3', 
        'preferredquality': '320'
    },
    {'key': 'FFmpegMetadata'},  # Adds metadata (title, artist, etc.)
    {'key': 'EmbedThumbnail'},  # Embeds thumbnail in MP3
    ],
    'outtmpl': (
        str(music_folder) + 
        '%(channel)s/%(channel)s - %(release_year)s - %(album)s/'
        '%(playlist_index)02d - %(title)s.%(ext)s'
        # %(uploader)s  works as well as artist
        # %(playlist)s intead of album,  %(track_number)  instead of ply_index
        # %(artist)s OR %(album_artist)s leads to multiple folders
    )
}


def worker(q: Queue):
    """
    Worker that listens forever for new URLs.
    """
    with YoutubeDL(YDL_OPTS) as ydl:
        while True:
            url = q.get()  # BLOCKS until an item is available

            if url is None:  # shutdown signal
                q.task_done()
                break

            try:
                #print(f"[+] Downloading: {url}")
                ydl.download([url])
            except Exception as e:
                print(f"[+] Downloading: {url}")
                print(f"[!] Error: {e}")
            finally:
                q.task_done()
    return
