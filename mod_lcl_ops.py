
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

    for root, _, files in os.walk(music_folder):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext != ".mp3":
                continue

            fullpath = os.path.join(root, file)
            rel_path = os.path.relpath(fullpath, music_folder)
            parts = rel_path.split(os.sep)

            records.append({
                "Artist_folder": parts[0] if len(parts) > 1 else "",
                "Album_folder": parts[1] if len(parts) > 1 else "",
                "Sublevel_folders": (
                    "/".join(parts[2:-1]) if len(parts) > 3 else ""
                ),
                "Trackname": file,
                "Fullpath": fullpath,
                "Extension": ext
            })

    columns = [
        "Artist_folder", "Album_folder", "Sublevel_folders",
        "Trackname", "Fullpath", "Extension", "Track_no"
    ]

    df1 = pd.DataFrame(records)
    if df1.empty:
        return pd.DataFrame(columns=columns)

    df1["Track_no"] = df1["Trackname"].str.extract(
        r'^(?:\D*?)\b(?:track\s*)?[\[\(\-]*?(\d{1,2})(?!\d)\b',
        flags=re.IGNORECASE
    ).fillna("99")

    return df1[columns]


def process_artists(df1):
    df1 = df1.copy()
    df1["Artist"] = (
        df1["Artist_folder"]
        .fillna("")
        .astype(str)
        .str.replace(r'[\[\(].*?[\]\)]', '', regex=True)
        .str.replace(
            r'\s*-\s*(?:topic|official|channel)\s*$',
            '',
            flags=re.IGNORECASE,
            regex=True
        )
        .str.strip()
        .apply(unidecode)
        .str.title()
    )

    df1 = df1[
        (df1["Artist"] != "") &
        (df1["Artist"].str.lower() != ".mediaartlocal")
    ].reset_index(drop=True)

    return df1


def process_albums(df1):
    df1 = df1.copy()
    df1["Album"] = (
        df1["Album_folder"]
        .fillna("")
        .astype(str)
        .apply(unidecode)
        .str.replace(
            r'^.*?(?:\b\d{4}\b)[\s\-\.\)]*',
            '',
            regex=True
        )
        .str.replace(r'^([A-Za-z]+)\d+', r'\1', regex=True)
        .str.replace(r'[^\w\s\(\)]', '', regex=True)
        .str.replace(
            r'\s*-\s*(?:topic|official)\s*$',
            '',
            flags=re.IGNORECASE,
            regex=True
        )
        .str.replace(r'\s+', ' ', regex=True)
        .str.strip()
        .str.title()
    )

    return df1


def process_year(df1):
    df1 = df1.copy()
    df1["Year"] = (
        df1["Album_folder"]
        .fillna("")
        .astype(str)
        .str.extract(r'(\b\d{4}\b)', expand=False)
        .fillna("9999")
    )

    df1["Year"] = df1.groupby(
        ["Artist", "Album"]
    )["Year"].transform("first")

    return df1


def _unique_destination(path):
    """Return a non-existing path if the requested path is occupied."""
    if not os.path.exists(path):
        return path

    folder, filename = os.path.split(path)
    name, extension = os.path.splitext(filename)
    counter = 2

    while True:
        candidate = os.path.join(
            folder, f"{name} ({counter}){extension}"
        )
        if not os.path.exists(candidate):
            return candidate
        counter += 1


def _merge_folder(source, destination):
    """Merge folder contents without overwriting conflicting files."""
    if not os.path.isdir(source):
        return

    os.makedirs(destination, exist_ok=True)

    for item in os.listdir(source):
        src = os.path.join(source, item)
        dst = os.path.join(destination, item)

        if os.path.isdir(src) and os.path.isdir(dst):
            _merge_folder(src, dst)

        elif os.path.exists(dst):
            safe_dst = _unique_destination(dst)
            shutil.move(src, safe_dst)
            print(f"    Kept duplicate as: {safe_dst}")

        else:
            shutil.move(src, dst)

    os.rmdir(source)


def rename_path(df1, music_folder):
    print("\n    Folder renaming started...")

    if df1.empty:
        print("    No files found. Nothing to rename.")
        return

    df1 = df1.copy()
    df1["new_alb"] = (
        df1["Artist"].astype(str) + " - " +
        df1["Year"].astype(str) + " - " +
        df1["Album"].astype(str)
    )

    # Rename or merge artist folders.
    artist_map = df1[
        ["Artist_folder", "Artist"]
    ].drop_duplicates()

    for _, row in artist_map.iterrows():
        old = os.path.join(music_folder, row["Artist_folder"])
        new = os.path.join(music_folder, row["Artist"])

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
            else:
                os.rename(old, new)

            print(f"    Artist: {row['Artist_folder']} -> {row['Artist']}")

        except OSError as error:
            print(f"    Artist rename failed: {old}: {error}")

    # Rename or merge album folders.
    album_map = df1[
        ["Artist", "Album_folder", "Year", "Album", "new_alb"]
    ].drop_duplicates()

    for _, row in album_map.iterrows():
        artist_path = os.path.join(music_folder, row["Artist"])
        old = os.path.join(artist_path, row["Album_folder"])
        new = os.path.join(artist_path, row["new_alb"])

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
            else:
                os.rename(old, new)

            print(f"    Album: {row['Album_folder']} -> {row['new_alb']}")

        except OSError as error:
            print(f"    Album rename failed: {old}: {error}")

    print("\n    Folder renaming completed.")
