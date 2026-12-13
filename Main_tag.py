#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import os
import mod_lcl_ops
import mod_net_ops
import mod_tagger


print("\n    Tagger has started...")

music_folder = input(
    "    Paste music folder path and press enter:\n"
).strip()

if not os.path.isdir(music_folder):
    raise FileNotFoundError(f"Music folder not found: {music_folder}")

df1 = mod_lcl_ops.walk_folder(music_folder)

if df1.empty:
    print("    No MP3 files found.")
else:
    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)
    df1 = mod_lcl_ops.process_year(df1)

    df1 = mod_net_ops.add_album_year(df1)
    df1 = mod_net_ops.update_years(df1)

    input("\n    Press Enter to write tags and rename folders...")

    mod_tagger.write_tags(df1)
    mod_lcl_ops.rename_path(df1, music_folder)

    print("\n    Code is finished.")
