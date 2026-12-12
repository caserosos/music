#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12


# Import libraries
# # import time
import os
import pandas as pd
import mod_lcl_ops
import mod_tagger

# read inputs
print('\n    Tagger has started...')
#allowed_extensions = {".mp3", ".m4a", ".flac", ".aac"}
#print('    Allowed extensions are: ' + str(allowed_extensions))
music_folder = input('    Paste genre folder path and press enter. (1st level should be artist name.) \n')
print('    Link received, continuing code...\n')
#music_folder = '/home/caser/Music/Trial/'


# Read artist names in folder and create a table. Clean the names.
df1 = mod_lcl_ops.walk_folder(music_folder)
df1 = mod_lcl_ops.process_artists(df1)
df1 = mod_lcl_ops.process_albums(df1)
df1 = mod_lcl_ops.process_year(df1)

#df1.to_excel('trial_folder1.xlsx')

# load lastfm later to bypass wait time
import mod_lastfm
# Send table to lastfm and write tags
df1 = mod_lastfm.add_genres(df1)
#df1.to_excel('trial_lastfm1.xlsx')
df1 = mod_lastfm.add_similar_artists(df1)
#df1 = mod_lastfm.add_album_year(df1) # No viable method in api for year data
#df1.to_excel('trial_lastfm2.xlsx')

# Rename artist tag and folder (core prog etc)
df1 = mod_lcl_ops.assg_genre(df1)
#df1.to_excel('trial_folder2.xlsx')

Genre_lib = music_folder + 'Genre_lib.xlsx'
df1.to_excel(Genre_lib)
print('\n    Genre_lib file written into music folder.')

# Write tags into files
### will rename artist folders
try:
    input("\n\n    Press enter to write tags and rename folder names...\n")
except SyntaxError:
    pass
mod_tagger.write_tags(df1)

# Rename artist folder names
mod_lcl_ops.rename_path(df1, music_folder)
#df1.to_excel('trial_folder3.xlsx')

print('\n    Code is finished.\n')

'''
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
