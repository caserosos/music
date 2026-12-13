#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
# mod_chck_new.py


import re
import unicodedata
import pandas as pd

from ytmusicapi import YTMusic
import mod_lcl_ops


# =========================================================
# 1. PREPARE LOCAL MUSIC COLLECTION
# =========================================================

def prepare_local_collection(music_folder):

    df1 = mod_lcl_ops.walk_folder(music_folder)

    if df1 is None or df1.empty:
        print("No local music files found.")
        return pd.DataFrame()

    # Correct artist names
    result = mod_lcl_ops.process_artists(df1)

    if isinstance(result, pd.DataFrame):
        df1 = result

    # Correct album names
    result = mod_lcl_ops.process_albums(df1)

    if isinstance(result, pd.DataFrame):
        df1 = result

    return df1


# =========================================================
# 2. CREATE DEDUPLICATED LOCAL ALBUM LIST
# =========================================================

def get_local_albums(df1):

    if df1 is None or df1.empty:
        return pd.DataFrame()

    required = [
        "Artist_folder",
        "Album_folder",
        "Artist",
        "Album"
    ]

    missing = [col for col in required if col not in df1.columns]

    if missing:
        raise ValueError(f"Missing columns in df1: {missing}")

    # One row per local artist/album folder combination
    df_albums = (
        df1[required]
        .drop_duplicates(
            subset=["Artist_folder", "Album_folder"]
        )
        .reset_index(drop=True)
    )

    return df_albums


# =========================================================
# 3. NORMALIZE ARTIST AND ALBUM NAMES
# =========================================================

def normalize_name(value):

    if pd.isna(value):
        return ""

    value = str(value).strip().lower()

    value = unicodedata.normalize("NFKD", value)

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = re.sub(r"[^\w\s]", "", value)

    value = re.sub(r"\s+", " ", value)

    return value.strip()


# =========================================================
# 4. SEARCH YOUTUBE MUSIC FOR ARTIST
# =========================================================


def search_artist(yt, artist_name):

    if not artist_name:
        return None

    try:

        results = yt.search(
            artist_name,
            filter="artists",
            limit=10
        )

        if not results:
            print(f"    NO SEARCH RESULTS: {artist_name}")
            return None

        target = normalize_name(artist_name)

        print("    Artist search candidates:")

        for item in results:

            result_name = (
                item.get("artist")
                or item.get("title", "")
            )

            artist_id = (
                item.get("browseId")
                or item.get("channelId")
            )

            print(
                f"      {result_name} | {artist_id}"
            )

            if normalize_name(result_name) == target:

                if artist_id:

                    print("    EXACT MATCH FOUND")

                    return {
                        "artist_name": result_name,
                        "artist_id": artist_id
                    }

        print(f"    NO EXACT MATCH: {artist_name}")

        return None

    except Exception as exc:

        print(f"    SEARCH ERROR: {repr(exc)}")

        return None


# =========================================================
# 5. RETRIEVE ARTIST ALBUMS
# =========================================================


def get_artist_albums(yt, artist_name):
    """
    Retrieve album records directly from the artist data.
    Excludes singles and music videos.
    """

    artist = search_artist(yt, artist_name)

    if not artist:
        print(f"Artist not found: {artist_name}")
        return []

    artist_id = artist["artist_id"]

    try:
        artist_data = yt.get_artist(artist_id)
    except Exception as exc:
        print(f"Error retrieving artist {artist_name}: {exc}")
        return []

    albums_section = artist_data.get("albums") or {}
    album_results = albums_section.get("results") or []

    if not album_results:
        print(f"No albums found for {artist_name}")
        return []

    records = []

    for album in album_results:

        album_title = album.get("title")
        album_id = album.get("browseId")

        if not album_title or not album_id:
            continue

        # Keep only records from the albums section.
        records.append({
            "Artist": artist_name,
            "Album": album_title,
            "Year": album.get("year"),
            "Album_type": "Album",
            "BrowseID": album_id,
            "Album_URL": (
                f"https://music.youtube.com/browse/{album_id}"
            )
        })

    print(f"    Albums returned: {len(records)}")

    return records

'''

def get_artist_albums(yt, artist_name):

    artist = search_artist(yt, artist_name)

    if artist is None:
        return []

    try:

        artist_data = yt.get_artist(
            artist["artist_id"]
        )

        print(f"\n--- ARTIST DATA: {artist_name} ---")

        print("Top-level keys:")
        print(artist_data.keys())

        print("\nAlbums section:")
        print(artist_data.get("albums"))

        print("\nArtist data:")
        print(artist_data)

        return []

    except Exception as exc:

        print(f"ERROR: {repr(exc)}")
        return []
'''
# =========================================================
# 6. BUILD ONLINE ALBUM DATABASE (df2)
# =========================================================


def build_online_collection(df1, yt=None):

    if df1 is None or df1.empty:
        return pd.DataFrame()

    if yt is None:
        yt = YTMusic()

    artists = (
        df1["Artist"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    artists = artists[artists != ""].drop_duplicates().tolist()

    print("\n====================================")
    print(f"TOTAL ARTISTS TO SEARCH: {len(artists)}")
    print("====================================")

    all_albums = []

    for index, artist in enumerate(artists, start=1):

        print(f"\n[{index}/{len(artists)}] SEARCHING: {artist}")

        try:

            albums = get_artist_albums(yt, artist)

            print(f"    Albums returned: {len(albums)}")

            if albums:
                all_albums.extend(albums)
            else:
                print(f"    WARNING: No albums found for {artist}")

        except Exception as exc:

            print(f"    ERROR: {artist}: {repr(exc)}")

    print("\n====================================")
    print(f"TOTAL ALBUMS COLLECTED: {len(all_albums)}")
    print("====================================")

    columns = [
        "Artist",
        "Album",
        "Year",
        "Album_type",
        "BrowseID",
        "Album_URL"
    ]

    df2 = pd.DataFrame(all_albums, columns=columns)

    if not df2.empty:

        print("\nARTISTS IN ONLINE RESULTS:")
        print(df2["Artist"].drop_duplicates().to_list())

        df2 = df2.drop_duplicates(
            subset=["BrowseID"]
        ).reset_index(drop=True)

    return df2



# =========================================================
# 7. COMPARE LOCAL AND ONLINE ALBUMS
# =========================================================

def compare_collections(df1, df2):

    if df1 is None or df1.empty:
        return df2.copy()

    if df2 is None or df2.empty:

        df2 = pd.DataFrame(columns=[
            "Artist",
            "Album",
            "Year",
            "Album_type",
            "BrowseID",
            "Album_URL"
        ])

        df2["Status"] = pd.Series(dtype="object")

        return df2

    # Create local artist/album lookup
    local_albums = set()

    for _, row in df1.iterrows():

        artist = normalize_name(row.get("Artist"))
        album = normalize_name(row.get("Album"))

        if artist and album:

            local_albums.add(
                (artist, album)
            )

    df2 = df2.copy()

    # Compare each online album with local collection
    df2["Status"] = df2.apply(

        lambda row: (

            "exists"

            if (

                normalize_name(row["Artist"]),

                normalize_name(row["Album"])

            ) in local_albums

            else "new"

        ),

        axis=1
    )

    return df2


# =========================================================
# 8. MAIN WORKFLOW
# =========================================================

def check_music_collection(music_folder, yt=None):

    print("\n--- LOCAL MUSIC SCAN ---")

    # Read all local MP3 files
    df1 = prepare_local_collection(music_folder)

    if df1.empty:

        print("Local collection is empty.")

        return df1, pd.DataFrame()

    print(f"Local tracks: {len(df1)}")

    # Create deduplicated local album list
    df_albums = get_local_albums(df1)

    print(f"Local albums: {len(df_albums)}")

    print("\n--- YOUTUBE MUSIC SEARCH ---")

    # Retrieve online albums
    df2 = build_online_collection(
        df1,
        yt=yt
    )
    df2.to_excel('trial.xlsx')
    print(f"Online albums: {len(df2)}")

    print("\n--- COLLECTION COMPARISON ---")

    # Compare online albums with local albums
    df2 = compare_collections(
        df_albums,
        df2
    )

    if not df2.empty:

        print("\nComparison summary:")

        print(
            df2["Status"].value_counts()
        )

    print("\n--- COMPLETE ---")

    return df1, df2
