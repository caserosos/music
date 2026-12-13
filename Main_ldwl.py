#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12

# READS LINKS FILE AND DONWLOADS MULTIPLE LINKS

# Import libraries
# # import time
import os
import threading
from queue import Queue
import pandas as pd
import mod_down
import mod_lcl_ops
import mod_tagger
import mod_photos

# read inputs.
music_folder = '/home/caser/Music/YTmusic/' # change will not impact mod_down
link_file = '/home/caser/Documents/110_Shared2a/Dwnl music links.txt'
NUM_WORKERS = 3
print(
    '\n    YTmusic_multi_link_downloader has started.',
    '\n    >> Download path is ' + str(music_folder), 
    '\n    >> Only mp3 files are allowed',
    '\n    >> Max playlist items is 40. Revise "mod_dwon.py" if more tracks.\n'
    )
#playlist_cnt = mod_down.process_plylst()


# Initiate queue ops and queue item
links = mod_lcl_ops.read_links(link_file)
q = Queue()
for link in links:
    q.put(link)

print("    Download phase has started...")
try:
    # start workers
    threads = []
    for _ in range(NUM_WORKERS):
        t = threading.Thread(
                target=mod_down.worker,
                args=(q,),
                daemon=True,
            )
        t.start()
        threads.append(t)

    q.join()

except KeyboardInterrupt:
    print('\n    Keyboard interrupt activated. Download process stopped.')


# Signal workers to exit
for _ in threads:
    q.put(None)

for t in threads:
    t.join()

print("    Shutdown complete for download_worker. Changing to next phase...\n")



### will rename artist folders
try:
    input("\n\n    Press enter to revise tags and artist folder names...\n")
except SyntaxError:
    pass

# Read artist names in folder and create a table. Clean the names.
df1 = mod_lcl_ops.walk_folder(music_folder)
df1 = mod_lcl_ops.process_artists(df1)
df1 = mod_lcl_ops.process_albums(df1)
df1 = mod_lcl_ops.process_year(df1)
#df1.to_excel('trial_folder1.xlsx')


# Scrape images
df = mod_photos.scrape_music_photos(
    genre_path=music_folder,
    skip_existing=True,
    export_excel=True
)


# load lastfm later to bypass wait time
import mod_lastfm
# Send table to lastfm and write tags
df1 = mod_lastfm.add_genres(df1)
#df1.to_excel('trial_lastfm1.xlsx')
df1 = mod_lastfm.add_similar_artists(df1)
#df1 = mod_lastfm.add_album_year(df1) #was not successfull
#df1.to_excel('trial_lastfm2.xlsx')

# Rename artist tag and folder (core prog etc)
df1 = mod_lcl_ops.assg_genre(df1)
Genre_lib = music_folder + 'Genre_lib.xlsx'
df1.to_excel(Genre_lib)
print('\n    File written into music folder.')

# Write tags into files
mod_tagger.write_tags(df1)

# Rename artist folder names
mod_lcl_ops.rename_path(df1, music_folder)


print('\n    Code is finished.\n')

'''

#python yt-dlp lib. multiple links via queue library
#links will be fed one by one so queue should listen
TARGET: Download tag data from internet. And write assgn a tag into id3tag artist line.
STRUCTURE
1. assg tag
2. band name
3. other tags
then write genres (jellyfin will use it for "more like this" recommendations.)

artist name>> yt >> force into tag
album name >> yt
donwload year from lastfm
lastfm per artist


'''

