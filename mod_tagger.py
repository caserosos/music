
#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

import os
import re
import pandas as pd

from mutagen.id3 import (
    ID3, TPE1, TPE2, TALB, TRCK, TDRC, TPOS
)
from mutagen.mp3 import MP3


def write_tags(df1):

    required_columns = [
        "Fullpath",
        "Artist",
        "Album",
        "Track_no",
        "Year",
        "Disc_no"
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

        if (
            not isinstance(file_path, str)
            or not os.path.isfile(file_path)
        ):
            print(f"File not found: {file_path}")
            continue

        try:
            audio = MP3(file_path, ID3=ID3)

            if audio.tags is None:
                audio.add_tags()
            tags = audio.tags

            artist = row["Artist"]
            album = row["Album"]
            track_no = row["Track_no"]
            year = row["Year"]
            disc_no = row["Disc_no"]

            updates = []

            if pd.notna(artist) and str(artist).strip():
                artist = str(artist).strip()
                updates.extend([
                    ("TPE1", TPE1(encoding=3, text=artist)),
                    ("TPE2", TPE2(encoding=3, text=artist))
                ])

            if pd.notna(album) and str(album).strip():
                updates.append((
                    "TALB",
                    TALB(encoding=3, text=str(album).strip())
                ))

            if pd.notna(track_no) and str(track_no).strip():
                track_no = str(track_no).strip()

                if re.fullmatch(r"\d+", track_no):
                    updates.append((
                        "TRCK",
                        TRCK(
                            encoding=3,
                            text=str(int(track_no))
                        )
                    ))

            if pd.notna(disc_no) and str(disc_no).strip():
                disc_no = str(disc_no).strip()

                if re.fullmatch(r"\d+", disc_no):
                    updates.append((
                        "TPOS",
                        TPOS(
                            encoding=3,
                            text=str(int(disc_no))
                        )
                    ))

            if pd.notna(year):
                year = str(year).strip()

                if re.fullmatch(r"(?:19|20)\d{2}", year):
                    updates.append((
                        "TDRC",
                        TDRC(encoding=3, text=year)
                    ))

            # Remove existing values before writing updated tags.
            for frame, new_tag in updates:
                tags.delall(frame)
                tags.add(new_tag)

            audio.save()

        except Exception as error:
            print(f"Tagging error: {file_path}: {error}")

    print("\n    ID3 tagging completed.")
