
#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

import os
import mod_lcl_ops
import mod_net_ops
import mod_tagger


print("\n    Tagger started...", flush=True)

music_folder = input("    Music folder path: ").strip()

if not os.path.isdir(music_folder):
    raise FileNotFoundError(music_folder)


print("    Scanning...", flush=True)
df1 = mod_lcl_ops.walk_folder(music_folder)

if df1.empty:
    print("    No MP3 files found.")

else:
    print("    Processing names...", flush=True)
    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)
    df1 = mod_lcl_ops.process_year(df1)

    print("    YouTube Music lookup...", flush=True)
    ytmusic = mod_net_ops.init_ytmusic()
    df1 = mod_net_ops.add_album_year(df1, ytmusic)
    df1 = mod_net_ops.update_years(df1)

    input("\n    Press Enter to continue...")

    print("    Writing tags...", flush=True)
    mod_tagger.write_tags(df1)

    print("    Renaming folders...", flush=True)
    mod_lcl_ops.rename_path(df1, music_folder)

    print("\n    Finished.", flush=True)
