#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import os
import threading
from queue import Queue

import mod_down
import mod_lcl_ops
import mod_net_ops
import mod_tagger
import mod_photos


music_folder = "/home/caser/Music/YTmusic/"
link_file = "/home/caser/Documents/110_Shared2a/Dwnl music links.txt"
NUM_WORKERS = 3


print("\n    YTmusic multi-link downloader has started...")

if not os.path.isdir(music_folder):
    raise FileNotFoundError(f"Music folder not found: {music_folder}")

if not os.path.isfile(link_file):
    raise FileNotFoundError(f"Link file not found: {link_file}")


links = mod_lcl_ops.read_links(link_file)

if not links:
    print("    No download links found.")
else:
    q = Queue()

    for link in links:
        q.put(link)

    threads = []

    try:
        for _ in range(NUM_WORKERS):
            thread = threading.Thread(
                target=mod_down.worker,
                args=(q,),
                daemon=True
            )
            thread.start()
            threads.append(thread)

        q.join()

    except KeyboardInterrupt:
        print("\n    Download interrupted.")

    finally:
        for _ in threads:
            q.put(None)

        for thread in threads:
            thread.join()


input(
    "\n    Press Enter to scrape photos, write tags "
    "and rename folders..."
)

mod_photos.scrape_music_photos(
    genre_path=music_folder,
    skip_existing=True,
    export_excel=True
)

df1 = mod_lcl_ops.walk_folder(music_folder)

if df1.empty:
    print("    No MP3 files found.")
else:
    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)
    df1 = mod_lcl_ops.process_year(df1)

    df1 = mod_net_ops.add_album_year(df1)
    df1 = mod_net_ops.update_years(df1)

    mod_tagger.write_tags(df1)
    mod_lcl_ops.rename_path(df1, music_folder)

    print("\n    Code is finished.")
