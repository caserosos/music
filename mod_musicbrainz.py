
#!/usr/bin/env python3
# coding: utf-8

import json
import re
import time
import urllib.parse
import urllib.request
import urllib.error

import pandas as pd


API_URL = "https://musicbrainz.org/ws/2/"
USER_AGENT = "MusicTagger/1.0 (https://github.com/caserosos/music)"

_last_request = 0.0
_artist_cache = {}
_release_cache = {}



def mb_request(endpoint, params=None, retries=1):
    global _last_request

    if params is None:
        params = {}

    params = params.copy()
    params["fmt"] = "json"

    url = API_URL + endpoint + "?" + urllib.parse.urlencode(params)

    for attempt in range(retries):
        elapsed = time.monotonic() - _last_request

        if elapsed < 1.1:
            time.sleep(1.1 - elapsed)

        request = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT}
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                _last_request = time.monotonic()
                return json.loads(response.read().decode("utf-8"))

        except urllib.error.HTTPError as error:
            _last_request = time.monotonic()

            if error.code not in (429, 500, 502, 503, 504):
                print(f"MusicBrainz HTTP error: {error.code}")
                return None

            wait = 0.5 ** (attempt + 1)

            print(
                f"MusicBrainz HTTP {error.code}. "
                f"Retrying in {wait}s ({attempt + 1}/{retries})"
            )

            time.sleep(wait)

        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            print(f"MusicBrainz request failed: {error}")
            time.sleep(2 ** (attempt + 1))

    print(f"MusicBrainz request abandoned: {endpoint}")
    return None



def search_artist(artist):
    if not artist:
        return None

    artist = str(artist).strip()

    if artist in _artist_cache:
        return _artist_cache[artist]

    print(f"Searching MusicBrainz artist: {artist}")

    result = mb_request(
        "artist/",
        {
            "query": f'artist:"{artist}"',
            "limit": 5
        }
    )

    if not result:
        _artist_cache[artist] = None
        return None

    artists = result.get("artists", [])

    if not artists:
        _artist_cache[artist] = None
        return None

    artist_data = max(
        artists,
        key=lambda item: item.get("score", 0)
    )

    if artist_data.get("score", 0) < 70:
        _artist_cache[artist] = None
        return None

    _artist_cache[artist] = artist_data

    return artist_data


def get_artist_tags(artist):
    artist_data = search_artist(artist)

    if not artist_data:
        return []

    tags = artist_data.get("tags", [])

    tags = sorted(
        tags,
        key=lambda item: item.get("count", 0),
        reverse=True
    )

    return [
        tag["name"]
        for tag in tags[:6]
        if tag.get("name")
    ]


def add_genres(df1):
    df1 = df1.copy()

    if "Genres" not in df1.columns:
        df1["Genres"] = None

    genre_cache = {}

    for idx, row in df1.iterrows():
        artist = row.get("Artist")

        if pd.isna(artist) or not str(artist).strip():
            continue

        artist = str(artist).strip()

        if artist not in genre_cache:
            try:
                genres = get_artist_tags(artist)
                genre_cache[artist] = genres or ["unkn_genre"]

            except Exception as error:
                print(f"Failed to get genres for {artist}: {error}")
                genre_cache[artist] = ["unkn_genre"]

        genres = genre_cache[artist]

        df1.at[idx, "Genres"] = ", ".join(genres)

    df1["Genres"] = df1["Genres"].fillna("unkn_genre")
    df1["Genres"] = " " + df1["Genres"].astype(str).str.strip()

    return df1.drop_duplicates()


def get_artist_releases(artist):
    artist_data = search_artist(artist)

    if not artist_data:
        return []

    artist_mbid = artist_data.get("id")

    result = mb_request(
        f"release-group",
        {
            "artist": artist_mbid,
            "type": "album",
            "limit": 100
        }
    )

    if not result:
        return []

    return result.get("release-groups", [])


def get_release_year(artist, album):
    if not artist or not album:
        return None

    cache_key = (str(artist).lower(), str(album).lower())

    if cache_key in _release_cache:
        return _release_cache[cache_key]

    artist_data = search_artist(artist)

    if not artist_data:
        _release_cache[cache_key] = None
        return None

    result = mb_request(
        "release-group",
        {
            "query": (
                f'artist:"{artist}" AND '
                f'releasegroup:"{album}"'
            ),
            "limit": 10
        }
    )

    if not result:
        _release_cache[cache_key] = None
        return None

    groups = result.get("release-groups", [])

    if not groups:
        _release_cache[cache_key] = None
        return None

    artist_mbid = artist_data.get("id")

    matching = [
        group for group in groups
        if any(
            credit.get("artist", {}).get("id") == artist_mbid
            for credit in group.get("artist-credit", [])
            if isinstance(credit, dict)
        )
    ]

    if not matching:
        matching = groups

    matching.sort(
        key=lambda group: group.get("score", 0),
        reverse=True
    )

    date = matching[0].get("first-release-date", "")

    year_match = re.match(r"^(\d{4})", date)

    year = int(year_match.group(1)) if year_match else None

    _release_cache[cache_key] = year

    return year


def add_album_year(df1):
    df1 = df1.copy()

    if "Year_musicbrainz" not in df1.columns:
        df1["Year_musicbrainz"] = None

    unique_albums = df1[["Artist", "Album"]].drop_duplicates()

    year_cache = {}

    for _, row in unique_albums.iterrows():
        artist = row["Artist"]
        album = row["Album"]

        if pd.isna(artist) or pd.isna(album):
            continue

        key = (str(artist).lower(), str(album).lower())

        if key not in year_cache:
            try:
                print(f"Fetching year: {artist} - {album}")
                year_cache[key] = get_release_year(artist, album)

            except Exception as error:
                print(f"Failed to get year for {artist} - {album}: {error}")
                year_cache[key] = None

    df1["Year_musicbrainz"] = df1.apply(
        lambda row: year_cache.get(
            (
                str(row["Artist"]).lower(),
                str(row["Album"]).lower()
            )
        ) if pd.notna(row["Artist"]) and pd.notna(row["Album"]) else None,
        axis=1
    )

    return df1


def add_albums(df1):
    rows = []

    artists = df1[["Artist_folder", "Artist"]].drop_duplicates()

    for _, row in artists.iterrows():
        artist = row["Artist"]

        if pd.isna(artist):
            continue

        print(f"Fetching albums: {artist}")

        for release in get_artist_releases(artist):
            rows.append({
                "Artist": artist,
                "lfm_album": release.get("title"),
                "lfm_tracks": None,
                "mbid": release.get("id"),
                "lfm_url": (
                    "https://musicbrainz.org/release-group/"
                    + release.get("id", "")
                ),
                "first_release_date": release.get("first-release-date")
            })

    return pd.DataFrame(rows)

def update_years(df1):
    df1 = df1.copy()

    if "Year_musicbrainz" in df1.columns:
        mask = (
            df1["Year"].isna()
            | (df1["Year"].astype(str) == "9999")
        )

        df1.loc[mask, "Year"] = (
            df1.loc[mask, "Year_musicbrainz"]
            .fillna(df1.loc[mask, "Year"])
        )

    df1["Year"] = df1["Year"].astype(str)

    return df1
