#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
import os
import pandas as pd
from mutagen.id3 import ID3, TIT2, TPE1, TPE2, TALB, TRCK, TDRC
from mutagen.mp3 import MP3


def write_tags(df1):
    """
    Write ID3 tags to MP3 files.

    Tags written:
        TPE1 - Artist
        TPE2 - Album Artist (Assg_artist)
        TALB - Album
        TRCK - Track number
        TDRC - Year

    Genre and Similar Artists tags are not written.
    """

    required_columns = ["Fullpath", "Artist", "Assg_artist", "Album",
                       "Track_no", "Year"]

    missing_columns = [
        column for column in required_columns
        if column not in df1.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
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

            # Artist
            if pd.notna(row["Artist"]):
                tags.add(TPE1(encoding=3, text=str(row["Artist"])))

            # Album artist
            if pd.notna(row["Assg_artist"]):
                tags.add(TPE2(encoding=3, text=str(row["Assg_artist"])))

            # Album
            if pd.notna(row["Album"]):
                tags.add(TALB(encoding=3, text=str(row["Album"])))

            # Track number
            if pd.notna(row["Track_no"]):
                tags.add(TRCK(encoding=3, text=str(row["Track_no"])))

            # Year
            if pd.notna(row["Year"]):
                year = str(row["Year"]).strip()

                if year and year != "9999":
                    tags.add(TDRC(encoding=3, text=year))

            audio.save()

        except Exception as e:
            print(f"Error writing tags to {file_path}: {e}")

    print("ID3 tagging completed.")
