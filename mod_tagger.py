#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import os
import pandas as pd
from mutagen.id3 import ID3, TPE1, TPE2, TALB, TRCK, TDRC
from mutagen.mp3 import MP3


def write_tags(df1):

    required_columns = [
        "Fullpath",
        "Artist",
        "Album",
        "Track_no",
        "Year"
    ]

    missing = [
        col for col in required_columns
        if col not in df1.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(missing)}"
        )

    for _, row in df1.iterrows():

        file_path = row["Fullpath"]

        if not isinstance(file_path, str) or not os.path.isfile(file_path):
            print(f"File not found: {file_path}")
            continue

        try:
            audio = MP3(file_path, ID3=ID3)

            if audio.tags is None:
                audio.add_tags()

            tags = audio.tags

            artist = str(row["Artist"]).strip()
            album = str(row["Album"]).strip()
            track_no = str(row["Track_no"]).strip()
            year = str(row["Year"]).strip()

            if artist:
                tags.add(TPE1(encoding=3, text=artist))
                tags.add(TPE2(encoding=3, text=artist))

            if album:
                tags.add(TALB(encoding=3, text=album))

            if track_no and track_no.lower() != "nan":
                tags.add(TRCK(encoding=3, text=track_no))

            if year and year != "9999" and year.lower() != "nan":
                tags.add(TDRC(encoding=3, text=year))

            audio.save()

        except Exception as error:
            print(f"Tagging error: {file_path}: {error}")

    print("\n    ID3 tagging completed.")
