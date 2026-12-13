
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

def _disc_marker(value):
    """Detect disc numbers from common folder naming conventions."""

    text = str(value or "").strip()

    number_words = {
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "ten": "10"
    }

    patterns = [
        r'^(?:cd|disc|disk|volume|vol|part|pt)[\s._-]*0*(\d+)$',
        r'^0*(\d+)[\s._-]*(?:cd|disc|disk|volume|vol)$',
        r'^(?:cd|disc|disk|volume|vol|part|pt)[\s._-]*(one|two|three|four|five|six|seven|eight|nine|ten)$',
    ]

    for pattern in patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE)

        if match:
            value = match.group(1).lower()

            if value in number_words:
                return number_words[value]

            return str(int(value))

    return None


def _get_disc_number(album_folder, sublevel):
    """Detect disc numbers from album and sublevel folders."""

    album = str(album_folder or "").strip()

    match = re.search(
        r'[\s._-]+(cd|disc|disk|volume|vol|part|pt)[\s._-]*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*$',
        album,
        flags=re.IGNORECASE
    )

    if match:
        marker = _disc_marker(
            f"{match.group(1)} {match.group(2)}"
        )
        if marker:
            return marker

    for folder in str(sublevel or "").split(os.sep):
        disc_no = _disc_marker(folder)

        if disc_no:
            return disc_no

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

            disc_subfolders = []

            for folder in sublevel.split(os.sep):
                if not folder:
                    continue

                if _disc_marker(folder):
                    break

                disc_subfolders.append(folder)

            if disc_no:
                disc_folder_index = next(
                    (
                        i for i, folder in enumerate(
                            sublevel.split(os.sep)
                        )
                        if _disc_marker(folder)
                    ),
                    None
                )

                if disc_folder_index is not None:
                    disc_subfolders = sublevel.split(os.sep)[
                        disc_folder_index + 1:
                    ]

            records.append({
                "Artist_folder": artist_folder,
                "Album_folder": album_folder,
                "Sublevel_folders": sublevel,
                "Disc_subfolders": os.path.join(*disc_subfolders)
                if disc_subfolders else "",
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
        "Disc_subfolders",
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

        album = re.sub(
            r'\s*[-–—]?\s*[\(\[]?\s*(?:CD|Disc|Disk|Volume|Vol|Part|Pt)[\s._-]*(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*[\)\]]?\s*$',
            '',
            album,
            flags=re.IGNORECASE
        ).strip()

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


def _build_move_plan(df1, music_folder):
    df1 = df1.copy()

    df1["new_alb"] = (
        df1["Artist"].astype(str) + " - " +
        df1["Year"].astype(str) + " - " +
        df1["Album"].astype(str)
    )

    plan = []

    album_groups = df1.groupby(
        ["Artist", "new_alb"],
        dropna=False
    )

    multi_disc_albums = set()

    for (artist, album), group in album_groups:
        discs = set(group["Disc_no"].astype(str))

        if len(discs) > 1:
            multi_disc_albums.add((artist, album))

    for _, row in df1.iterrows():
        source = row["Fullpath"]

        if not isinstance(source, str):
            continue

        if not os.path.isfile(source):
            continue

        artist = str(row["Artist"]).strip()
        album = str(row["new_alb"]).strip()
        disc_no = str(row["Disc_no"]).strip() or "1"

        album_path = os.path.join(
            music_folder,
            artist,
            album
        )

        has_disc_folder = (
            bool(row["Disc_folder"]) or
            (artist, album) in multi_disc_albums
        )

        destination_folder = album_path

        if has_disc_folder:
            destination_folder = os.path.join(
                destination_folder,
                f"CD {disc_no}"
            )

        subfolders = row.get("Disc_subfolders", "")

        if isinstance(subfolders, str) and subfolders.strip():
            destination_folder = os.path.join(
                destination_folder,
                subfolders
            )

        destination = os.path.join(
            destination_folder,
            row["Trackname"]
        )

        plan.append({
            "source": source,
            "destination": destination
        })

    # Include artist and album images in the move plan.

    asset_sources = set()

    def add_asset(source, destination):
        if source in asset_sources:
            return

        if not os.path.isfile(source):
            return

        if os.path.splitext(source)[1].lower() == ".mp3":
            return

        asset_sources.add(source)

        plan.append({
            "source": source,
            "destination": destination
        })

    artist_groups = df1.groupby(
        ["Artist_folder", "Artist"],
        dropna=False
    )

    for (old_artist, new_artist), artist_group in artist_groups:

        old_artist_path = os.path.join(
            music_folder,
            str(old_artist)
        )

        new_artist_path = os.path.join(
            music_folder,
            str(new_artist)
        )

        if not os.path.isdir(old_artist_path):
            continue

        # Move files directly inside the artist folder.

        for filename in os.listdir(old_artist_path):
            source = os.path.join(
                old_artist_path,
                filename
            )

            if os.path.isfile(source):
                destination = os.path.join(
                    new_artist_path,
                    filename
                )

                add_asset(source, destination)

        # Move album images and other non-MP3 files.

        album_groups = artist_group.groupby(
            ["Album_folder", "new_alb"],
            dropna=False
        )

        for (old_album, new_album), _ in album_groups:

            old_album_path = os.path.join(
                old_artist_path,
                str(old_album)
            )

            new_album_path = os.path.join(
                new_artist_path,
                str(new_album)
            )

            if not os.path.isdir(old_album_path):
                continue

            for root, dirs, files in os.walk(old_album_path):

                relative_path = os.path.relpath(
                    root,
                    old_album_path
                )

                destination_folder = (
                    new_album_path
                    if relative_path == "."
                    else os.path.join(
                        new_album_path,
                        relative_path
                    )
                )

                for filename in files:

                    source = os.path.join(
                        root,
                        filename
                    )

                    destination = os.path.join(
                        destination_folder,
                        filename
                    )

                    add_asset(source, destination)

    return plan


# ---------------------------------------------------------
# Rename and standardize folders
# ---------------------------------------------------------

def rename_path(df1, music_folder):

    if df1.empty:
        print("    No files found.")
        return

    plan = _build_move_plan(df1, music_folder)

    print("\n    Folder renaming started...", flush=True)

    moved = 0
    failed = 0
    skipped = 0

    for item in plan:

        source = item["source"]
        destination = item["destination"]

        if not os.path.isfile(source):
            print(f"    File not found: {source}")
            failed += 1
            continue

        if os.path.normpath(source) == os.path.normpath(destination):
            skipped += 1
            continue

        try:
            os.makedirs(
                os.path.dirname(destination),
                exist_ok=True
            )

            if os.path.exists(destination):
                destination = _unique_destination(destination)

            shutil.move(source, destination)
            moved += 1

        except OSError as error:
            print(
                f"    File move failed: "
                f"{source}: {error}"
            )
            failed += 1

    # Remove empty directories after all files have been moved.

    for root, dirs, files in os.walk(
        music_folder,
        topdown=False
    ):
        if os.path.normpath(root) == os.path.normpath(music_folder):
            continue

        try:
            if not os.listdir(root):
                os.rmdir(root)

        except OSError:
            pass

    print(f"\n    Files moved: {moved}")
    print(f"    Files skipped: {skipped}")
    print(f"    Files not moved: {failed}")
    print("\n    Folder renaming completed.")


# ---------------------------------------------------------
# Rename and standardize folders
# ---------------------------------------------------------

def rename_path(df1, music_folder):
    """Rename and standardize music folders."""

    if df1.empty:
        print("    No files found.")
        return

    plan = _build_move_plan(df1, music_folder)

    print("\n    Folder renaming started...", flush=True)

    moved = 0
    failed = 0

    for item in plan:
        source = item["source"]
        destination = item["destination"]

        if not os.path.isfile(source):
            print(f"    File not found: {source}")
            failed += 1
            continue

        if os.path.normpath(source) == os.path.normpath(destination):
            continue

        try:
            os.makedirs(
                os.path.dirname(destination),
                exist_ok=True
            )

            if os.path.exists(destination):
                destination = _unique_destination(destination)

            shutil.move(source, destination)
            moved += 1

        except OSError as error:
            print(
                f"    Track move failed: "
                f"{source}: {error}"
            )
            failed += 1

    for root, dirs, files in os.walk(
        music_folder,
        topdown=False
    ):
        if root == music_folder:
            continue

        try:
            if not os.listdir(root):
                os.rmdir(root)
        except OSError:
            pass

    print(f"\n    Files moved: {moved}")
    print(f"    Files not moved: {failed}")
    print("\n    Folder renaming completed.")

