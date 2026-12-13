
import os
import shutil
import re
import pandas as pd
from unidecode import unidecode


def read_links(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


# ---------------------------------------------------------
# Scan music folders
# ---------------------------------------------------------


def _get_disc_number(album_folder, sublevel):
    """Detect disc numbers from common folder naming conventions."""

    text = f"{album_folder or ''}/{sublevel or ''}"

    patterns = [
        r'\b(?:cd|disc|disk|volume|vol|part|pt)\.?\s*0*(\d+)\b',
        r'\b0*(\d+)\s*(?:cd|disc|disk|volume|vol)\b',
        r'\b(?:cd|disc|disk|volume|vol|part|pt)\s*(one|two|three|four)\b',
    ]

    number_words = {
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4"
    }

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)

        if match:
            value = match.group(1).lower()
            return number_words.get(value, str(int(value)) if value.isdigit() else None)

    return None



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

            artist_folder = parts[0] if len(parts) > 1 else ""
            album_folder = parts[1] if len(parts) > 1 else ""

            sublevel = (
                os.path.join(*parts[2:-1])
                if len(parts) > 3 else ""
            )

            disc_no = _get_disc_number(
                album_folder,
                sublevel
            )

            records.append({
                "Artist_folder": artist_folder,
                "Album_folder": album_folder,
                "Sublevel_folders": sublevel,
                "Trackname": file,
                "Fullpath": fullpath,
                "Extension": ext,
                "Disc_no": disc_no or "1",
                "Disc_folder": disc_no is not None
            })

    columns = [
        "Artist_folder",
        "Album_folder",
        "Sublevel_folders",
        "Trackname",
        "Fullpath",
        "Extension",
        "Track_no",
        "Disc_no",
        "Disc_folder"
    ]

    df1 = pd.DataFrame(records)

    if df1.empty:
        return pd.DataFrame(columns=columns)

    df1["Track_no"] = df1["Trackname"].str.extract(
        r'^(?:\D*?)\b(?:track\s*)?[\[\(\-]*?(\d{1,2})(?!\d)\b',
        flags=re.IGNORECASE
    ).fillna("99")

    return df1[columns]


# ---------------------------------------------------------
# Artist names
# ---------------------------------------------------------

def process_artists(df1):
    df1 = df1.copy()

    def clean_artist(value):
        if pd.isna(value):
            return ""

        artist = unidecode(str(value)).strip()

        artist = re.sub(
            r'\s+-\s+(?:topic|official(?:\s+.*)?|channel)\s*$',
            '',
            artist,
            flags=re.IGNORECASE
        )

        return artist.strip()

    df1["Artist"] = df1["Artist_folder"].apply(clean_artist)

    df1 = df1[
        (df1["Artist"] != "") &
        (df1["Artist"].str.lower() != ".mediaartlocal")
    ].reset_index(drop=True)

    return df1


# ---------------------------------------------------------
# Album names
# ---------------------------------------------------------

def process_albums(df1):
    df1 = df1.copy()

    def clean_album(row):
        artist = str(row["Artist"]).strip()
        album = row["Album_folder"]

        if pd.isna(album):
            return "no_name"

        album = unidecode(str(album)).strip()

        # Remove trailing CD / Disc suffix.
        album = re.sub(
            r'\s*[-–—]?\s*[\(\[]?\s*(?:CD|Disc|Disk)\s*0*\d+\s*[\)\]]?\s*$',
            '',
            album,
            flags=re.IGNORECASE
        ).strip()

        # Remove matching Artist - Year prefix.
        prefix = (
            r'^\s*' + re.escape(artist) +
            r'\s+-\s+((?:19|20)\d{2}|9999)\s+-\s*'
        )

        album = re.sub(
            prefix,
            '',
            album,
            count=1,
            flags=re.IGNORECASE
        ).strip()

        album = re.sub(r'\s+', ' ', album).strip()

        return album if album else "no_name"

    df1["Album"] = df1.apply(clean_album, axis=1)

    return df1


# ---------------------------------------------------------
# Album years
# ---------------------------------------------------------

def process_year(df1):
    df1 = df1.copy()

    def extract_folder_year(value):
        if pd.isna(value):
            return "9999"

        folder = str(value).strip()

        match = re.match(
            r'^.+?\s+-\s+((?:19|20)\d{2}|9999)\s+-',
            folder
        )

        return match.group(1) if match else "9999"

    df1["Year"] = df1["Album_folder"].apply(
        extract_folder_year
    )

    return df1


# ---------------------------------------------------------
# Safe folder operations
# ---------------------------------------------------------

def _unique_destination(path):
    if not os.path.exists(path):
        return path

    folder, filename = os.path.split(path)
    name, extension = os.path.splitext(filename)
    counter = 2

    while True:
        candidate = os.path.join(
            folder,
            f"{name} ({counter}){extension}"
        )

        if not os.path.exists(candidate):
            return candidate

        counter += 1


def _merge_folder(source, destination):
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


# ---------------------------------------------------------
# Rename and standardize folders
# ---------------------------------------------------------

def rename_path(df1, music_folder):
    print("\n    Folder renaming started...")

    if df1.empty:
        print("    No files found.")
        return

    df1 = df1.copy()

    df1["new_alb"] = (
        df1["Artist"].astype(str) + " - " +
        df1["Year"].astype(str) + " - " +
        df1["Album"].astype(str)
    )

    # Rename artist folders.
    artist_map = df1[
        ["Artist_folder", "Artist"]
    ].drop_duplicates()

    for _, row in artist_map.iterrows():
        old = os.path.join(
            music_folder,
            row["Artist_folder"]
        )

        new = os.path.join(
            music_folder,
            row["Artist"]
        )

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
            else:
                os.rename(old, new)

            print(
                f"    Artist: {row['Artist_folder']} -> "
                f"{row['Artist']}"
            )

        except OSError as error:
            print(f"    Artist rename failed: {error}")

    # Rename or merge album folders.
    album_map = df1[
        ["Artist", "Album_folder", "Year", "Album", "new_alb"]
    ].drop_duplicates()

    for _, row in album_map.iterrows():
        artist_path = os.path.join(
            music_folder,
            row["Artist"]
        )

        old = os.path.join(
            artist_path,
            row["Album_folder"]
        )

        new = os.path.join(
            artist_path,
            row["new_alb"]
        )

        try:
            if not os.path.isdir(old) or old == new:
                continue

            if os.path.exists(new):
                _merge_folder(old, new)
            else:
                os.rename(old, new)

            print(
                f"    Album: {row['Album_folder']} -> "
                f"{row['new_alb']}"
            )

        except OSError as error:
            print(f"    Album rename failed: {error}")

    # Move tracks into standardized CD folders.
    for _, row in df1.iterrows():
        album_path = os.path.join(
            music_folder,
            row["Artist"],
            row["new_alb"]
        )

        source = os.path.join(
            album_path,
            row["Sublevel_folders"],
            row["Trackname"]
        )

        if not os.path.isfile(source):
            continue

        if row["Disc_folder"]:
            destination_folder = os.path.join(
                album_path,
                f"CD {row['Disc_no']}"
            )
        else:
            destination_folder = os.path.join(
                album_path,
                row["Sublevel_folders"]
            )

        os.makedirs(destination_folder, exist_ok=True)

        destination = os.path.join(
            destination_folder,
            row["Trackname"]
        )

        if os.path.normpath(source) == os.path.normpath(destination):
            continue

        if os.path.exists(destination):
            destination = _unique_destination(destination)

        try:
            shutil.move(source, destination)

        except OSError as error:
            print(
                f"    Track move failed: "
                f"{row['Trackname']}: {error}"
            )

    print("\n    Folder renaming completed.")
