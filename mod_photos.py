
#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

import logging
from pathlib import Path
from io import BytesIO

import pandas as pd
import requests
from PIL import Image, UnidentifiedImageError

import mod_lcl_ops
import mod_net_ops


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

    valid = [
        thumbnail for thumbnail in thumbnails
        if thumbnail.get("url")
    ]

    if not valid:
        return None

    valid.sort(
        key=lambda item: (
            item.get("width", 0) * item.get("height", 0)
        ),
        reverse=True
    )

    return valid[0]["url"]


def download_photo(url, destination):
    """Download an image, convert it to JPEG and save it."""

    if not url:
        return False

    destination = Path(destination)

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

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        image.save(
            destination,
            format="JPEG",
            quality=92,
            optimize=True
        )

        return True

    except (
        requests.RequestException,
        UnidentifiedImageError,
        OSError,
        ValueError
    ) as exc:
        logger.warning(
            "Image download failed: %s - %s",
            destination,
            exc
        )
        return False


# ---------------------------------------------------------
# Artist photo
# ---------------------------------------------------------

def scrape_artist_photo(
    ytmusic,
    artist_path,
    artist_name,
    skip_existing=True
):
    """Find and save one artist photo as folder.jpg."""

    artist_path = Path(artist_path)
    destination = artist_path / ARTIST_IMAGE

    if not artist_path.is_dir():
        return False, None

    existing = find_existing_photo(artist_path)

    if skip_existing and existing:
        logger.info("Artist photo exists: %s", artist_name)
        return True, str(existing)

    try:
        # Search through mod_net_ops
        data = mod_net_ops.search_artist(
            ytmusic,
            artist_name
        )

        if not data:
            return False, None

        artist_id = data.get("browseId")

        # Retrieve full artist details
        if artist_id:
            full_data = mod_net_ops.get_artist(
                ytmusic,
                artist_id
            )

            if full_data:
                data = full_data

        url = get_best_thumbnail(data)

        if not url:
            return False, None

        success = download_photo(url, destination)

        return (
            success,
            str(destination) if success else None
        )

    except Exception as exc:
        logger.warning(
            "Artist photo failed: %s - %s",
            artist_name,
            exc
        )
        return False, None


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
    """Find and save one album photo as cover.jpg."""

    album_path = Path(album_path)
    destination = album_path / ALBUM_IMAGE

    if not album_path.is_dir():
        return False, None

    existing = find_existing_photo(album_path)

    if skip_existing and existing:
        logger.info("Album photo exists: %s", album_name)
        return True, str(existing)

    try:
        # Search through mod_net_ops
        data = mod_net_ops.search_album(
            ytmusic,
            artist_name,
            album_name
        )

        if not data:
            return False, None

        album_id = data.get("browseId")

        # Retrieve full album details
        if album_id:
            full_data = mod_net_ops.get_album(
                ytmusic,
                album_id
            )

            if full_data:
                data = full_data

        url = get_best_thumbnail(data)

        if not url:
            return False, None

        success = download_photo(url, destination)

        return (
            success,
            str(destination) if success else None
        )

    except Exception as exc:
        logger.warning(
            "Album photo failed: %s / %s - %s",
            artist_name,
            album_name,
            exc
        )
        return False, None


# ---------------------------------------------------------
# Resolve original folder paths
# ---------------------------------------------------------

def get_folder_paths(music_folder, row):
    """
    Resolve original artist and album folder paths.

    Artist:
        Music_folder/Artist_folder

    Album:
        Music_folder/Artist_folder/Album_folder
    """

    artist_path = (
        Path(music_folder) /
        str(row["Artist_folder"])
    )

    album_folder = row["Album_folder"]

    if pd.isna(album_folder) or not str(album_folder).strip():
        return artist_path, None

    album_path = artist_path / str(album_folder)

    return artist_path, album_path


# ---------------------------------------------------------
# Export photo report
# ---------------------------------------------------------

def export_photo_report(df, music_folder):
    """Export photo status and paths to Excel."""

    report_path = Path(music_folder) / REPORT_FILE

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


# ---------------------------------------------------------
# Main scraper
# ---------------------------------------------------------

def scrape_music_photos(
    genre_path,
    skip_existing=SKIP_EXISTING,
    export_excel=True,
    ytmusic=None
):
    """
    Main photo scraper.

    1. Scan local music folders.
    2. Clean artist and album names.
    3. Search YouTube Music through mod_net_ops.
    4. Download artist and album photos.
    5. Cache processed folders.
    6. Export Excel report.
    """

    music_folder = Path(genre_path)

    if not music_folder.is_dir():
        raise NotADirectoryError(music_folder)

    # -----------------------------------------------------
    # 1. Scan folders
    # -----------------------------------------------------

    df1 = mod_lcl_ops.walk_folder(str(music_folder))

    if df1 is None or df1.empty:
        logger.warning("No MP3 files found.")
        return pd.DataFrame()

    # -----------------------------------------------------
    # 2. Clean artist and album names
    # -----------------------------------------------------

    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)

    if df1 is None or df1.empty:
        logger.warning("No valid records after processing.")
        return pd.DataFrame()

    # -----------------------------------------------------
    # 3. Validate required columns
    # -----------------------------------------------------

    required = [
        "Artist_folder",
        "Album_folder",
        "Artist",
        "Album",
        "Fullpath"
    ]

    missing = [
        column for column in required
        if column not in df1.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    # -----------------------------------------------------
    # 4. Create unique artist/album combinations
    # -----------------------------------------------------

    df = df1.drop_duplicates(
        subset=[
            "Artist_folder",
            "Album_folder"
        ]
    ).copy()

    df = df.reset_index(drop=True)

    df["Artist_Photo"] = False
    df["Artist_Photo_Path"] = None
    df["Album_Photo"] = False
    df["Album_Photo_Path"] = None

    # -----------------------------------------------------
    # 5. Initialize YouTube Music through mod_net_ops
    # -----------------------------------------------------

    if ytmusic is None:
        ytmusic = mod_net_ops.init_ytmusic()

    artist_cache = {}
    album_cache = {}

    # -----------------------------------------------------
    # 6. Process photos
    # -----------------------------------------------------

    for index, row in df.iterrows():

        artist_name = row["Artist"]
        album_name = row["Album"]

        artist_path, album_path = get_folder_paths(
            music_folder,
            row
        )

        # ---------------------------------------------
        # Artist photo - once per artist folder
        # ---------------------------------------------

        artist_key = str(artist_path)

        if artist_key not in artist_cache:

            artist_cache[artist_key] = scrape_artist_photo(
                ytmusic=ytmusic,
                artist_path=artist_path,
                artist_name=artist_name,
                skip_existing=skip_existing
            )

        artist_success, artist_photo_path = (
            artist_cache[artist_key]
        )

        df.at[index, "Artist_Photo"] = artist_success
        df.at[index, "Artist_Photo_Path"] = artist_photo_path

        # ---------------------------------------------
        # Album photo - once per album folder
        # ---------------------------------------------

        if album_path is None or not album_path.is_dir():
            continue

        album_key = str(album_path)

        if album_key not in album_cache:

            if pd.isna(album_name) or not str(album_name).strip():
                album_cache[album_key] = (False, None)

            else:
                album_cache[album_key] = scrape_album_photo(
                    ytmusic=ytmusic,
                    album_path=album_path,
                    artist_name=artist_name,
                    album_name=album_name,
                    skip_existing=skip_existing
                )

        album_success, album_photo_path = (
            album_cache[album_key]
        )

        df.at[index, "Album_Photo"] = album_success
        df.at[index, "Album_Photo_Path"] = album_photo_path

        logger.info(
            "Processed: %s / %s",
            artist_name,
            album_name
        )

    # -----------------------------------------------------
    # 7. Export Excel report
    # -----------------------------------------------------

    if export_excel:
        export_photo_report(df, music_folder)

    logger.info("Photo scraping completed.")

    return df
