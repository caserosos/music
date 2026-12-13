#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import logging
from pathlib import Path
from io import BytesIO

import pandas as pd
import requests
from PIL import Image
from ytmusicapi import YTMusic

import mod_lcl_ops


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

ARTIST_IMAGE = "folder.jpg"
ALBUM_IMAGE = "cover.jpg"
REPORT_FILE = "photo_report.xlsx"

SKIP_EXISTING = True
IMAGE_TIMEOUT = 20

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# Image helpers
# ---------------------------------------------------------

def find_existing_photo(folder):
    """Find an existing image directly inside a folder."""

    folder = Path(folder)

    if not folder.is_dir():
        return None

    preferred = [
        "folder.jpg",
        "cover.jpg",
        "poster.jpg",
        "default.jpg",
        "folder.png",
        "cover.png"
    ]

    for name in preferred:
        candidate = folder / name
        if candidate.is_file():
            return candidate

    extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    for file in sorted(folder.iterdir()):
        if file.is_file() and file.suffix.lower() in extensions:
            return file

    return None


def get_best_thumbnail(data):
    """Select the largest available thumbnail URL."""

    if not data:
        return None

    thumbnails = data.get("thumbnails") or []

    valid = [t for t in thumbnails if t.get("url")]

    if not valid:
        return None

    valid.sort(
        key=lambda x: x.get("width", 0) * x.get("height", 0),
        reverse=True
    )

    return valid[0]["url"]


def download_photo(url, destination):
    """Download and convert an image to JPEG."""

    if not url:
        return False

    try:
        response = requests.get(
            url,
            timeout=IMAGE_TIMEOUT,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()

        image = Image.open(BytesIO(response.content))
        image.load()
        image = image.convert("RGB")

        image.save(
            destination,
            format="JPEG",
            quality=92,
            optimize=True
        )

        return True

    except Exception as exc:
        logger.warning(
            "Image download failed: %s - %s",
            destination, exc
        )
        return False


# ---------------------------------------------------------
# YouTube Music searches
# ---------------------------------------------------------

def search_artist(ytmusic, artist_name):
    """Search YouTube Music using the cleaned artist name."""

    try:
        results = ytmusic.search(
            artist_name,
            filter="artists",
            limit=10
        )

        if not results:
            return None

        return results[0]

    except Exception as exc:
        logger.warning("Artist search failed: %s - %s", artist_name, exc)
        return None


def search_album(ytmusic, artist_name, album_name):
    """Search YouTube Music using cleaned artist and album names."""

    try:
        results = ytmusic.search(
            f"{artist_name} {album_name}",
            filter="albums",
            limit=10
        )

        if not results:
            return None

        # Prefer exact album title
        target = album_name.casefold().strip()

        for result in results:
            if result.get("title", "").casefold().strip() == target:
                return result

        # Fallback to first result
        return results[0]

    except Exception as exc:
        logger.warning(
            "Album search failed: %s / %s - %s",
            artist_name, album_name, exc
        )
        return None


# ---------------------------------------------------------
# Artist photo
# ---------------------------------------------------------

def scrape_artist_photo(
    ytmusic,
    artist_path,
    artist_name,
    skip_existing=True
):
    """Download one artist image as folder.jpg."""

    artist_path = Path(artist_path)
    destination = artist_path / ARTIST_IMAGE

    existing = find_existing_photo(artist_path)

    if skip_existing and existing:
        logger.info("Artist photo exists: %s", artist_name)
        return True, str(existing)

    data = search_artist(ytmusic, artist_name)

    if not data:
        return False, None

    browse_id = data.get("browseId")

    if browse_id:
        try:
            full_data = ytmusic.get_artist(browse_id)
            if full_data:
                data = full_data
        except Exception as exc:
            logger.warning("Artist details failed: %s", exc)

    url = get_best_thumbnail(data)

    if not url:
        return False, None

    success = download_photo(url, destination)

    return success, str(destination) if success else None


# ---------------------------------------------------------
# Album photo
# ---------------------------------------------------------

def scrape_album_photo(
    ytmusic,
    album_path,
    artist_name,
    album_name,
    skip_existing=True
):
    """Download one album image as cover.jpg."""

    album_path = Path(album_path)
    destination = album_path / ALBUM_IMAGE

    existing = find_existing_photo(album_path)

    if skip_existing and existing:
        logger.info("Album photo exists: %s", album_name)
        return True, str(existing)

    data = search_album(
        ytmusic,
        artist_name,
        album_name
    )

    if not data:
        return False, None

    browse_id = data.get("browseId")

    if browse_id:
        try:
            full_data = ytmusic.get_album(browse_id)
            if full_data:
                data = full_data
        except Exception as exc:
            logger.warning("Album details failed: %s", exc)

    url = get_best_thumbnail(data)

    if not url:
        return False, None

    success = download_photo(url, destination)

    return success, str(destination) if success else None


# ---------------------------------------------------------
# Resolve actual folder paths
# ---------------------------------------------------------

def get_folder_paths(music_folder, row):
    """
    Use original folder names and sublevels.

    Artist folder:
        Genre/Artist_folder

    Album folder:
        Genre/Artist_folder/Album_folder/Sublevel_folders
    """

    artist_path = (
        Path(music_folder) /
        str(row["Artist_folder"])
    )

    album_folder = row["Album_folder"]

    if pd.isna(album_folder) or not str(album_folder).strip():
        return artist_path, None

    album_path = artist_path / str(album_folder)


    sublevels = row.get("Sublevel_folders", "")

    if pd.notna(sublevels) and str(sublevels).strip():
        album_path = album_path / str(sublevels)

    return artist_path, album_path


# ---------------------------------------------------------
# Main scraper
# ---------------------------------------------------------

def scrape_music_photos(
    genre_path,
    skip_existing=SKIP_EXISTING,
    export_excel=True
):
    """
    Main scraper.

    1. Walk folders using mod_lcl_ops.
    2. Clean artist and album names.
    3. Search YouTube Music.
    4. Download artist and album photos.
    5. Export Excel report.
    """

    music_folder = Path(genre_path)

    if not music_folder.is_dir():
        raise NotADirectoryError(music_folder)

    #logger.info("Scanning: %s", music_folder)

    # -----------------------------------------------------
    # 1. Walk folder
    # -----------------------------------------------------

    df1 = mod_lcl_ops.walk_folder(str(music_folder))

    if df1 is None or df1.empty:
        logger.warning("No MP3 files found.")
        return pd.DataFrame()

    # -----------------------------------------------------
    # 2. Apply local cleaning functions
    # -----------------------------------------------------

    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)

    if df1 is None or df1.empty:
        logger.warning("No valid records after processing.")
        return pd.DataFrame()

    # Validate columns
    required = [
        "Artist_folder",
        "Album_folder",
        "Artist",
        "Album",
        "Fullpath"
    ]

    missing = [col for col in required if col not in df1.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # -----------------------------------------------------
    # 3. Create unique artist/album combinations
    # -----------------------------------------------------

    df = df1.drop_duplicates(
        subset=[
            "Artist_folder",
            "Album_folder",
            "Sublevel_folders"
        ]
    ).copy()

    # Initialize report columns
    df["Artist_Photo"] = False
    df["Artist_Photo_Path"] = None
    df["Album_Photo"] = False
    df["Album_Photo_Path"] = None

    # -----------------------------------------------------
    # 4. Initialize YouTube Music
    # -----------------------------------------------------

    ytmusic = YTMusic()

    artist_cache = {}
    album_cache = {}

    # -----------------------------------------------------
    # 5. Process photos
    # -----------------------------------------------------

    for index, row in df.iterrows():

        # Cleaned names for YouTube Music
        artist_name = row["Artist"]
        album_name = row["Album"]

        # Original folder structure
        artist_path, album_path = get_folder_paths(
            music_folder,
            row
        )

        # ---------------------------------------------
        # Artist photo (once per artist)
        # ---------------------------------------------

        artist_key = str(artist_path)

        if artist_key not in artist_cache:

            success, photo_path = scrape_artist_photo(
                ytmusic=ytmusic,
                artist_path=artist_path,
                artist_name=artist_name,
                skip_existing=skip_existing
            )

            artist_cache[artist_key] = (success, photo_path)

        artist_success, artist_photo_path = artist_cache[artist_key]

        df.at[index, "Artist_Photo"] = artist_success
        df.at[index, "Artist_Photo_Path"] = artist_photo_path

        # ---------------------------------------------
        # Album photo (once per album folder)
        # ---------------------------------------------

        if album_path is None or not album_path.is_dir():
            continue

        album_key = str(album_path)

        if album_key not in album_cache:

            if pd.isna(album_name) or not str(album_name).strip():
                album_cache[album_key] = (False, None)
            else:
                success, photo_path = scrape_album_photo(
                    ytmusic=ytmusic,
                    album_path=album_path,
                    artist_name=artist_name,
                    album_name=album_name,
                    skip_existing=skip_existing
                )

                album_cache[album_key] = (success, photo_path)

        album_success, album_photo_path = album_cache[album_key]

        df.at[index, "Album_Photo"] = album_success
        df.at[index, "Album_Photo_Path"] = album_photo_path

        logger.info(
            "Processed: %s / %s",
            artist_name,
            album_name
        )

    # -----------------------------------------------------
    # 6. Export Excel
    # -----------------------------------------------------

    if export_excel:

        report_path = music_folder / REPORT_FILE

        with pd.ExcelWriter(
            report_path,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                sheet_name="Photo Report",
                index=False
            )

            ws = writer.sheets["Photo Report"]

            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions

            for cells in ws.columns:

                max_length = max(
                    len(str(cell.value or ""))
                    for cell in cells
                )

                ws.column_dimensions[
                    cells[0].column_letter
                ].width = min(max_length + 2, 60)

        logger.info("Excel report saved: %s", report_path)

    logger.info("Scraping completed.")

    return df



'''
I have an existing yt-dlp based python prj with various module files.
I ' d like to extend the features by downloding the artist photo from yt as well.
use ytmusicapi as library
have a mod_scraper.py module for photos
you can create functions in this module (do not use object oriented but function based)
1. walk given path variable with artist/album structure (path is genre folder)
if possible, this option: if existing photo found do not dwnld
2. write found artist and album data into a dataframe
3. find and dwnl artist and album photos (photo naming and format should be readable by jellyfin)
4. do not fill up many junk photos. I need 1 artist photo and 1 album photo for each.
5. in the excel file, mark if photo exists or not and export to genre folder as an excel file
do not descibe much, just the code. if possible verify once before finalizing
'''
'''
Function overview
Function	Explanation
scrape_music_photos()	Main entry point that coordinates scanning, image downloads, DataFrame updates and Excel export.
scan_music_folders()	Walks the genre folder and discovers all artist and album folders.
normalize_name()	Normalizes artist and album names to improve YouTube Music search matching.
find_existing_photo()	Checks a folder for an existing supported image file.
get_best_thumbnail()	Selects the largest available thumbnail URL from YouTube Music results.
download_photo()	Downloads an image, converts it to JPEG and saves it under the specified filename.
search_artist()	Searches YouTube Music for an artist and returns the best matching result.
search_album()	Searches YouTube Music for an album using artist and album names and returns the best match.
scrape_artist_photo()	Finds, retrieves and saves one artist image as folder.jpg, unless an existing image should be preserved.
scrape_album_photo()	Finds, retrieves and saves one album cover as cover.jpg, unless an existing image should be preserved.
'''
'''
Function call hierarchy
scrape_music_photos()
│
├── scan_music_folders()
│   └── find_existing_photo()
│
├── scrape_artist_photo()
│   ├── find_existing_photo()
│   ├── search_artist()
│   │   └── normalize_name()
│   ├── get_best_thumbnail()
│   └── download_photo()
│
├── scrape_album_photo()
│   ├── find_existing_photo()
│   ├── search_album()
│   │   └── normalize_name()
│   ├── get_best_thumbnail()
│   └── download_photo()
│
└── Export DataFrame to Excel
'''




