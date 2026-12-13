
import os
import shutil
import re
import pandas as pd
from unidecode import unidecode


def read_links(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def walk_folder(music_folder):
    records = []

    for root, dirs, files in os.walk(music_folder):
        for file in files:
            ext = os.path.splitext(file)[1].lower()

            if ext != ".mp3":
                continue

            fullpath = os.path.join(root, file)
            rel_path = os.path.relpath(fullpath, music_folder)
            parts = rel_path.split(os.sep)

            artist = parts[0] if len(parts) > 0 else None
            album = parts[1] if len(parts) > 1 else None
            sublevels = "/".join(parts[2:-1]) if len(parts) > 3 else ""

            records.append({
                "Artist_folder": artist,
                "Album_folder": album,
                "Sublevel_folders": sublevels,
                "Trackname": file,
                "Fullpath": fullpath,
                "Extension": ext
            })

    columns = [
        "Artist_folder",
        "Album_folder",
        "Sublevel_folders",
        "Trackname",
        "Fullpath",
        "Extension"
    ]

    df1 = pd.DataFrame(records, columns=columns)

    df1["Track_no"] = df1["Trackname"].str.extract(
        r'^(?:\D*?)\b(?:track\s*)?[\[\(\-]*?(\d{1,2})(?!\d)\b',
        flags=re.IGNORECASE
    )

    df1["Track_no"] = df1["Track_no"].fillna("99")

    return df1


def process_artists(df1):
    df1 = df1.copy()

    df1["Artist"] = df1["Artist_folder"].copy()

    df1["Artist"] = (
        df1["Artist"]
        .str.replace(r'[\[\(].*?[\]\)]', '', regex=True)
        .str.strip()
    )

    df1["Artist"] = df1["Artist"].str.replace(
        r"-|topic|official|band|channel",
        "",
        flags=re.IGNORECASE,
        regex=True
    )

    df1["Artist"] = df1["Artist"].str.strip()

    df1 = df1[
        (df1["Artist"] != "") &
        (df1["Artist"] != ".mediaartlocal")
    ].reset_index(drop=True)

    df1["Artist"] = df1["Artist"].apply(unidecode)
    df1["Artist"] = df1["Artist"].str.title()

    return df1


def process_albums(df1):
    df1 = df1.copy()

    df1["Album"] = df1["Album_folder"].copy()

    df1["Album"] = (
        df1["Album"]
        .apply(unidecode)
        .str.replace(
            r'^.*?(?:\b\d{4}\b)[\s\-\.\)]*',
            '',
            regex=True
        )
        .str.replace(
            r'^([A-Za-z]+)\d+',
            r'\1',
            regex=True
        )
        .str.replace(
            r'[^\w\s\(\)]',
            '',
            regex=True
        )
        .str.replace(r'\s+', ' ', regex=True)
        .str.strip()
    )

    df1["Album"] = df1["Album"].str.replace(
        r"topic|official|band",
        "",
        flags=re.IGNORECASE,
        regex=True
    )

    df1["Album"] = df1["Album"].apply(unidecode)
    df1["Album"] = df1["Album"].str.title()

    return df1


def process_year(df1):
    df1 = df1.copy()

    df1["Year"] = df1["Album_folder"].str.extract(
        r'(\b\d{4}\b)',
        expand=False
    )

    df1["Year"] = df1["Year"].fillna("9999")

    df1["Year"] = df1.groupby(
        ["Artist", "Album"]
    )["Year"].transform("first")

    return df1


def rename_path(df1, music_folder):
    """
    Rename artist folders using Artist.
    Rename album folders using Artist - Year - Album.
    """

    print("\n\n    Folder renaming started...")

    if df1 is None or df1.empty:
        print("    No folders to rename.")
        return

    required = [
        "Artist_folder",
        "Album_folder",
        "Artist",
        "Album",
        "Year"
    ]

    missing = [
        column for column in required
        if column not in df1.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df = df1.copy()

    df["new_alb"] = (
        df["Artist"].astype(str) + " - " +
        df["Year"].astype(str) + " - " +
        df["Album"].astype(str)
    )

    # Rename artist folders
    artist_rows = df.drop_duplicates(
        subset=["Artist_folder"]
    )

    for _, row in artist_rows.iterrows():

        old_name = str(row["Artist_folder"])
        new_name = str(row["Artist"])

        old_path = os.path.join(music_folder, old_name)
        new_path = os.path.join(music_folder, new_name)

        try:
            if not os.path.isdir(old_path):
                continue

            if os.path.abspath(old_path) == os.path.abspath(new_path):
                continue

            if os.path.exists(new_path):
                print(
                    f"    Artist destination already exists: {new_path}"
                )
                continue

            os.rename(old_path, new_path)

            print(
                f"    Renamed artist: {old_name} -> {new_name}"
            )

        except OSError as exc:
            print(f"    Problem artist item: {old_path} - {exc}")

    # Rename album folders
    album_rows = df.drop_duplicates(
        subset=[
            "Artist_folder",
            "Album_folder",
            "Year",
            "Album"
        ]
    ).sort_values(
        ["Artist", "Album", "Year"]
    )

    for _, row in album_rows.iterrows():

        artist_name = str(row["Artist"])
        old_album = str(row["Album_folder"])
        new_album = str(row["new_alb"])

        artist_path = os.path.join(music_folder, artist_name)
        old_path = os.path.join(artist_path, old_album)
        new_path = os.path.join(artist_path, new_album)

        try:
            if not os.path.isdir(old_path):
                continue

            if os.path.abspath(old_path) == os.path.abspath(new_path):
                continue

            if os.path.exists(new_path):
                print(
                    f"    Album destination already exists: {new_path}"
                )
                continue

            os.rename(old_path, new_path)

            print(
                f"    Renamed album: {old_album} -> {new_album}"
            )

        except OSError as exc:
            print(f"    Problem album item: {old_path} - {exc}")

    print("\n    Renaming finished.")


