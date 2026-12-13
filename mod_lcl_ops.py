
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
        "Artist_folder", "Album_folder", "Sublevel_folders",
        "Trackname", "Fullpath", "Extension", "Track_no"
    ]

    df1 = pd.DataFrame(records)

    if df1.empty:
        return pd.DataFrame(columns=columns)

    df1["Track_no"] = df1["Trackname"].str.extract(
        r'^(?:\D*?)\b(?:track\s*)?[\[\(\-]*?(\d{1,2})(?!\d)\b',
        flags=re.IGNORECASE
    )

    df1.loc[df1["Track_no"].isna(), "Track_no"] = "99"

    return df1[columns]


def process_artists(df1):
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
        (df1["Artist"].str.lower() != ".mediaartlocal")
    ].reset_index(drop=True)

    df1["Artist"] = df1["Artist"].apply(unidecode)
    df1["Artist"] = df1["Artist"].str.title()

    return df1


def process_albums(df1):
    df1["Album"] = df1["Album_folder"].copy()

    df1["Album"] = (
        df1["Album"]
        .apply(unidecode)
        .str.replace(
            r'^.*?(?:\b\d{4}\b)[\s\-\.\)]*',
            '',
            regex=True
        )
        .str.replace(r'^([A-Za-z]+)\d+', r'\1', regex=True)
        .str.replace(r'[^\w\s\(\)]', '', regex=True)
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
    df1["Year"] = df1["Album_folder"].str.extract(
        r'(\b\d{4}\b)',
        expand=False
    )

    df1["Year"] = df1["Year"].fillna("9999")

    df1["Year"] = df1.groupby(
        ["Artist", "Album"]
    )["Year"].transform("first")

    return df1


def _merge_folder(source, destination):
    """Move folder contents into an existing destination folder."""
    if not os.path.isdir(source):
        return

    os.makedirs(destination, exist_ok=True)

    for item in os.listdir(source):
        src = os.path.join(source, item)
        dst = os.path.join(destination, item)

        if os.path.isdir(src) and os.path.isdir(dst):
            _merge_folder(src, dst)

        elif os.path.exists(dst):
            print(f"    Skipped existing file: {dst}")

        else:
            shutil.move(src, dst)

    os.rmdir(source)


def rename_path(df1, music_folder):
    print("\n\n    Folder renaming started...")

    if df1.empty:
        print("    No files found. Nothing to rename.")
        return

    # Build new album folder names.
    df1 = df1.copy()
    df1["new_alb"] = (
        df1["Artist"] + " - " +
        df1["Year"] + " - " +
        df1["Album"]
    )

    # Rename or merge artist folders.
    df3 = df1.drop_duplicates(
        subset=["Artist_folder"]
    ).copy()

    for _, row in df3.iterrows():
        old = os.path.join(music_folder, row["Artist_folder"])
        new = os.path.join(music_folder, row["Artist"])

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
            else:
                os.rename(old, new)

            print(
                f"    Renamed {row['Artist_folder']}"
                f"\n         to {row['Artist']}"
            )

        except OSError as error:
            print(f"    Problem artist item: {old}: {error}")

    # Rename or merge album folders.
    df2 = df1.drop_duplicates(
        subset=[
            "Artist_folder", "Album_folder",
            "Year", "Album"
        ]
    ).copy()

    df2 = df2.sort_values(
        ["Artist", "Album", "Year"]
    ).reset_index(drop=True)

    for _, row in df2.iterrows():
        artist = row["Artist"]

        old = os.path.join(
            music_folder,
            artist,
            row["Album_folder"]
        )

        new = os.path.join(
            music_folder,
            artist,
            row["new_alb"]
        )

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
                print(f"    Merged album folder: {row['Album_folder']}")
            else:
                os.rename(old, new)
                print(
                    f"    Renamed {row['Album_folder']}"
                    f"\n         to {row['new_alb']}"
                )

        except OSError as error:
            print(f"    Problem album item: {old}: {error}")

    print("\n    Renaming finished.")
