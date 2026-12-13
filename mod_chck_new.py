
import pandas as pd

import mod_lcl_ops
import mod_net_ops
from openpyxl import load_workbook


# ---------------------------------------------------------
# Prepare local music collection
# ---------------------------------------------------------

def prepare_local_collection(music_folder):
    """
    Scan and process the local music collection.

    Returns:
        df1: Processed track-level DataFrame.
    """

    df1 = mod_lcl_ops.walk_folder(music_folder)

    if df1 is None or df1.empty:
        return pd.DataFrame()

    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)

    return df1


# ---------------------------------------------------------
# Extract unique local albums
# ---------------------------------------------------------

def get_local_albums(df1):
    """
    Create a unique list of local artist/album combinations.
    """

    if df1 is None or df1.empty:
        return pd.DataFrame(columns=["Artist", "Album"])

    required = ["Artist", "Album"]

    missing = [
        column for column in required
        if column not in df1.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df_local = df1[["Artist", "Album"]].copy()

    df_local = df_local.dropna(
        subset=["Artist", "Album"]
    )

    df_local["Artist"] = df_local["Artist"].astype(str).str.strip()
    df_local["Album"] = df_local["Album"].astype(str).str.strip()

    df_local = df_local[
        (df_local["Artist"] != "") &
        (df_local["Album"] != "")
    ]

    df_local = df_local.drop_duplicates().reset_index(drop=True)

    return df_local


# ---------------------------------------------------------
# Artist lookup
# ---------------------------------------------------------

def search_artist(ytmusic, artist_name):
    """
    Find an artist using mod_net_ops.

    Returns:
        Artist search result or None.
    """

    return mod_net_ops.search_artist(
        ytmusic,
        artist_name
    )


# ---------------------------------------------------------
# Retrieve artist albums
# ---------------------------------------------------------

def get_artist_albums(ytmusic, artist_name):
    """
    Search for an artist and retrieve their albums.

    Returns:
        List of album dictionaries.
    """

    artist_data = search_artist(
        ytmusic,
        artist_name
    )

    if not artist_data:
        return []

    artist_id = artist_data.get("browseId")

    if not artist_id:
        return []

    albums = mod_net_ops.get_artist_albums(
        ytmusic,
        artist_id
    )

    return albums or []


# ---------------------------------------------------------
# Build online collection
# ---------------------------------------------------------


def build_online_collection(df1, ytmusic=None):
    """
    Retrieve online albums for all unique local artists.

    Returns:
        DataFrame with Artist, Album, Year and Album_ID.
    """

    columns = [
        "Artist",
        "Album",
        "Year",
        "Album_ID"
    ]

    if df1 is None or df1.empty:
        return pd.DataFrame(columns=columns)

    if ytmusic is None:
        ytmusic = mod_net_ops.init_ytmusic()

    local_artists = (
        df1["Artist"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
    )

    records = []

    for artist_name in local_artists:

        if not artist_name:
            continue

        albums = get_artist_albums(
            ytmusic,
            artist_name
        )

        for album in albums:

            album_name = album.get("title")

            if not album_name:
                continue

            album_id = album.get("browseId")
            album_year = mod_net_ops.extract_year(album)

            # Retrieve full album details if the year is missing.
            if not album_year:
                album_year = mod_net_ops.get_album_year(
                    ytmusic,
                    artist_name,
                    album_name
                )

            records.append({
                "Artist": artist_name,
                "Album": album_name,
                "Year": album_year,
                "Album_ID": album_id
            })

    df_online = pd.DataFrame(
        records,
        columns=columns
    )

    if not df_online.empty:
        df_online = df_online.drop_duplicates(
            subset=["Artist", "Album"]
        ).reset_index(drop=True)

    return df_online



# ---------------------------------------------------------
# Compare local and online collections
# ---------------------------------------------------------

def compare_collections(df1, df2):
    """
    Compare online albums against the local collection.

    Status:
        Existing - album already exists locally.
        New      - album is missing locally.

    Returns:
        Online album DataFrame with comparison columns.
    """

    if df2 is None or df2.empty:
        return pd.DataFrame(
            columns=[
                "Artist",
                "Album",
                "Year",
                "Album_ID",
                "Status",
                "Is_New"
            ]
        )

    df_online = df2.copy()

    if df1 is None or df1.empty:
        df_online["Status"] = "New"
        df_online["Is_New"] = True
        return df_online

    df_local = get_local_albums(df1)

    local_album_keys = set()

    for _, row in df_local.iterrows():

        key = (
            mod_net_ops.normalize_name(row["Artist"]),
            mod_net_ops.normalize_name(row["Album"])
        )

        local_album_keys.add(key)

    statuses = []

    for _, row in df_online.iterrows():

        key = (
            mod_net_ops.normalize_name(row["Artist"]),
            mod_net_ops.normalize_name(row["Album"])
        )

        if key in local_album_keys:
            statuses.append("Existing")
        else:
            statuses.append("New")

    df_online["Status"] = statuses
    df_online["Is_New"] = df_online["Status"] == "New"

    return df_online


# ---------------------------------------------------------
# Main collection check
# ---------------------------------------------------------

def check_music_collection(music_folder, ytmusic=None):
    """
    Main workflow.

    1. Scan local music collection.
    2. Extract unique local albums.
    3. Retrieve online albums from YouTube Music.
    4. Compare online and local collections.

    Returns:
        df1: Processed local track collection.
        df2: Online albums with Existing/New status.
    """

    # 1. Prepare local collection
    df1 = prepare_local_collection(music_folder)

    if df1.empty:
        return df1, pd.DataFrame()

    # 2. Extract local albums
    df_local = get_local_albums(df1)

    # 3. Retrieve online collection
    df_online = build_online_collection(
        df_local,
        ytmusic=ytmusic
    )

    # 4. Compare collections
    df2 = compare_collections(
        df_local,
        df_online
    )

    return df1, df2


# =========================================================
# 9. EXPORT ALBUMS TO EXCEL WITH CLICKABLE LINKS
# =========================================================


# ---------------------------------------------------------
# Export albums to Excel with clickable YouTube Music links
# ---------------------------------------------------------

def export_to_excel(df, output_file):
    """
    Export album collection to Excel with clickable YouTube Music links.
    """

    from openpyxl import load_workbook

    df_export = df.copy()

    if "Album_ID" not in df_export.columns:
        raise ValueError(
            "Missing required column: Album_ID"
        )

    df_export["Album_URL"] = df_export["Album_ID"].apply(
        lambda album_id:
            f"https://music.youtube.com/browse/{str(album_id).strip()}"
            if pd.notna(album_id) and str(album_id).strip()
            else ""
    )

    df_export.to_excel(
        output_file,
        index=False
    )

    wb = load_workbook(output_file)
    ws = wb.active

    headers = {
        cell.value: cell.column
        for cell in ws[1]
    }

    link_column = headers["Album_URL"]

    for row in range(2, ws.max_row + 1):

        cell = ws.cell(
            row=row,
            column=link_column
        )

        if cell.value:
            cell.hyperlink = cell.value
            cell.style = "Hyperlink"

    wb.save(output_file)

    print(f"Excel file exported: {output_file}")

    return output_file

