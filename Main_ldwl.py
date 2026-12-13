#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import threading
from queue import Queue

import mod_down
import mod_lcl_ops
import mod_net_ops
import mod_tagger
import mod_photos


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

music_folder = "/home/caser/Music/YTmusic/"
link_file = "/home/caser/Documents/110_Shared2a/Dwnl music links.txt"

NUM_WORKERS = 3


print("\n    YTmusic_multi_link_downloader has started.")
print(f"    Download path: {music_folder}")


# ---------------------------------------------------------
# Read links and download
# ---------------------------------------------------------

links = mod_lcl_ops.read_links(link_file)

q = Queue()

for link in links:
    q.put(link)

threads = []

try:
    print("    Download phase has started...")

    for _ in range(NUM_WORKERS):
        t = threading.Thread(
            target=mod_down.worker,
            args=(q,),
            daemon=True
        )
        t.start()
        threads.append(t)

    q.join()

except KeyboardInterrupt:
    print("\n    Download process interrupted.")

finally:
    for _ in threads:
        q.put(None)

    for t in threads:
        t.join()

print("    Download phase completed.")


# ---------------------------------------------------------
# Wait for user confirmation
# ---------------------------------------------------------

input("\n    Press enter to revise tags and folders...\n")


# ---------------------------------------------------------
# Scan and process local collection
# ---------------------------------------------------------

df1 = mod_lcl_ops.walk_folder(music_folder)

df1 = mod_lcl_ops.process_artists(df1)
df1 = mod_lcl_ops.process_albums(df1)
df1 = mod_lcl_ops.process_year(df1)


# ---------------------------------------------------------
# Download artist and album photos
# ---------------------------------------------------------

mod_photos.scrape_music_photos(
    genre_path=music_folder,
    skip_existing=True,
    export_excel=True
)


# ---------------------------------------------------------
# Retrieve album years from YouTube Music
# ---------------------------------------------------------

df1 = mod_net_ops.add_album_year(df1)
df1 = mod_net_ops.update_years(df1)


# ---------------------------------------------------------
# Write ID3 tags
# ---------------------------------------------------------

mod_tagger.write_tags(df1)


# ---------------------------------------------------------
# Rename artist and album folders
# ---------------------------------------------------------

mod_lcl_ops.rename_path(df1, music_folder)


print("\n    Code is finished.\n")
