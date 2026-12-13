
#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
# READS GENRE FILE AND LISTS CONTENTS AND CHECKS NEW ALBUMS

import os
import mod_chck_new


print("\n    Album checker has started...")

music_folder = input(
    "    Paste music folder path and press enter:\n"
).strip()

if not os.path.isdir(music_folder):
    raise FileNotFoundError(
        f"Music folder not found: {music_folder}"
    )

df1, df2 = mod_chck_new.check_music_collection(
    music_folder
)

output_file = os.path.join(
    music_folder,
    "New_albums.xlsx"
)

mod_chck_new.export_to_excel(
    df2,
    output_file
)

print(f"\n    New albums exported to: {output_file}")
print(f"    Local albums: {len(df1)}")
print(f"    New albums: {len(df2)}")

print("\n    Code is finished.")
