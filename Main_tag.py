#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12

import mod_lcl_ops
import mod_net_ops
import mod_tagger


print("\n    Tagger has started...")

music_folder = input(
    "    Paste music folder path and press enter. "
    "(1st level should be artist name.)\n"
)

print("    Path received, continuing...\n")

# Scan and process local collection
df1 = mod_lcl_ops.walk_folder(music_folder)
df1 = mod_lcl_ops.process_artists(df1)
df1 = mod_lcl_ops.process_albums(df1)
df1 = mod_lcl_ops.process_year(df1)

# Retrieve album years from YouTube Music
df1 = mod_net_ops.add_album_year(df1)
df1 = mod_net_ops.update_years(df1)

# Write tags and rename folders
input("\n    Press enter to write tags and rename folders...\n")

mod_tagger.write_tags(df1)
mod_lcl_ops.rename_path(df1, music_folder)

print("\n    Code is finished.\n")
