#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


import re
import unicodedata

import pandas as pd
from ytmusicapi import YTMusic


# ---------------------------------------------------------
# YouTube Music initialization
# ---------------------------------------------------------

def init_ytmusic():
    """Initialize and return a YouTube Music client."""

    return YTMusic()


# ---------------------------------------------------------
# Name normalization
# ---------------------------------------------------------

def normalize_name(value):
    """Normalize names for case-insensitive matching."""

    if value is None:
        return ""

    value = str(value).strip().lower()

    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = re.sub(r"[^\w\s]", "", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


# ---------------------------------------------------------
# Artist lookup
# ---------------------------------------------------------

def search_artist(ytmusic, artist_name):
    """
    Search YouTube Music for an artist.

    Returns the exact matching artist result, or None.
    """

    if not artist_name:
        return None

    try:
        results = ytmusic.search(
            artist_name,
            filter="artists"
        )

        target = normalize_name(artist_name)

        for result in results:
            if normalize_name(result.get("artist")) == target:
                if result.get("browseId"):
                    return result

        return None

    except Exception as exc:
        print(f"Artist search failed: {artist_name} - {exc}")
        return None


def get_artist(ytmusic, artist_id):
    """Retrieve full artist details using the artist browse ID."""

    if not artist_id:
        return None

    try:
        return ytmusic.get_artist(artist_id)

    except Exception as exc:
        print(f"Artist lookup failed: {artist_id} - {exc}")
        return None


def get_artist_albums(ytmusic, artist_id):
    """
    Retrieve an artist's albums.

    Uses the artist details to find the album browse ID and
    continuation parameters, then retrieves the album results.
    """

    if not artist_id:
        return []

    try:
        artist_data = get_artist(ytmusic, artist_id)

        if not artist_data:
            return []

        albums_data = artist_data.get("albums") or {}

        if isinstance(albums_data, list):
            return albums_data

        album_browse_id = albums_data.get("browseId")
        params = albums_data.get("params")

        if album_browse_id:
            results = ytmusic.get_artist_albums(
                album_browse_id,
                params
            )
            return results or []

        return albums_data.get("results", []) or []

    except Exception as exc:
        print(f"Artist albums lookup failed: {artist_id} - {exc}")
        return []


# ---------------------------------------------------------
# Album lookup
# ---------------------------------------------------------


def search_album(ytmusic, artist_name, album_name):
    """
    Return an exact album-title and artist match.
    Return None if the artist cannot be verified.
    """

    if not artist_name or not album_name:
        return None

    if normalize_name(album_name) in ("", "no name"):
        return None

    try:
        query = f"{artist_name} {album_name}"

        results = ytmusic.search(
            query,
            filter="albums"
        )

        target_album = normalize_name(album_name)
        target_artist = normalize_name(artist_name)

        for result in results:
            if not result.get("browseId"):
                continue

            if normalize_name(result.get("title")) != target_album:
                continue

            artists = result.get("artists") or []

            if any(
                normalize_name(artist.get("name")) == target_artist
                for artist in artists
            ):
                return result

        return None

    except Exception as exc:
        print(
            f"Album search failed: {artist_name} / "
            f"{album_name} - {exc}"
        )
        return None



def get_album(ytmusic, album_id):
    """Retrieve full album details using the album browse ID."""

    if not album_id:
        return None

    try:
        return ytmusic.get_album(album_id)

    except Exception as exc:
        print(f"Album lookup failed: {album_id} - {exc}")
        return None


# ---------------------------------------------------------
# Album year extraction
# ---------------------------------------------------------

def extract_year(album_data):
    """Extract a four-digit year from YouTube Music album data."""

    if not album_data:
        return None

    # YouTube Music may provide a direct year field.
    year = album_data.get("year")

    if year:
        match = re.search(r"\b(19\d{2}|20\d{2})\b", str(year))
        if match:
            return match.group(1)

    # Some album results provide a release date instead.
    release_date = album_data.get("releaseDate")

    if release_date:
        match = re.search(
            r"\b(19\d{2}|20\d{2})\b",
            str(release_date)
        )
        if match:
            return match.group(1)

    # Full album details may contain a different release field.
    for key in ("release_year", "releaseYear"):
        value = album_data.get(key)

        if value:
            match = re.search(
                r"\b(19\d{2}|20\d{2})\b",
                str(value)
            )
            if match:
                return match.group(1)

    return None


def get_album_year(ytmusic, artist_name, album_name):
    """
    Search for an album and return its release year.

    Returns a four-digit year string or None.
    """

    result = search_album(
        ytmusic,
        artist_name,
        album_name
    )

    if not result:
        return None

    album_id = result.get("browseId")

    if album_id:
        album_data = get_album(ytmusic, album_id)

        if album_data:
            year = extract_year(album_data)

            if year:
                return year

    return extract_year(result)


# ---------------------------------------------------------
# Add album years to DataFrame
# ---------------------------------------------------------


def add_album_year(df1, ytmusic=None):
    """
    Add an Album_year column using YouTube Music.

    Skips albums named 'no_name' and missing album names.
    """

    if df1 is None or df1.empty:
        return df1

    required = ["Artist", "Album"]

    missing = [
        column for column in required
        if column not in df1.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    if ytmusic is None:
        ytmusic = init_ytmusic()

    df1 = df1.copy()

    if "Album_year" not in df1.columns:
        df1["Album_year"] = None

    year_cache = {}

    for index, row in df1.iterrows():

        artist_name = row["Artist"]
        album_name = row["Album"]

        if pd.isna(artist_name) or pd.isna(album_name):
            continue

        artist_name = str(artist_name).strip()
        album_name = str(album_name).strip()

        if not artist_name or normalize_name(album_name) in (
            "",
            "no name"
        ):
            continue

        cache_key = (
            normalize_name(artist_name),
            normalize_name(album_name)
        )

        if cache_key not in year_cache:
            year_cache[cache_key] = get_album_year(
                ytmusic,
                artist_name,
                album_name
            )

        df1.at[index, "Album_year"] = year_cache[cache_key]

    return df1



# ---------------------------------------------------------
# Update Year column
# ---------------------------------------------------------

def update_years(df1):
    """
    Update Year from Album_year when the existing Year
    is missing or set to the local fallback value 9999.
    """

    if df1 is None or df1.empty:
        return df1

    df1 = df1.copy()

    if "Album_year" not in df1.columns:
        return df1

    if "Year" not in df1.columns:
        df1["Year"] = "9999"

    for index, row in df1.iterrows():
        album_year = row["Album_year"]
        current_year = row["Year"]

        if pd.isna(album_year):
            continue

        album_year = str(album_year).strip()

        if not re.fullmatch(r"(19\d{2}|20\d{2})", album_year):
            continue

        current_year = (
            str(current_year).strip()
            if pd.notna(current_year)
            else "9999"
        )

        if current_year in ("", "9999", "nan", "None"):
            df1.at[index, "Year"] = album_year

    return df1

