#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12

# mod_lastfm
# Import libraries
# # import time
import pandas as pd
import pylast


### Sign in to lastfm
API_KEY = "my key"  # this is a sample key
API_SECRET = "my secret"
username = "ameteat"
password_hash = pylast.md5("Q577211616.")

try:
    network = pylast.LastFMNetwork(api_key=API_KEY, api_secret=API_SECRET,
                               username=username, password_hash=password_hash)
    print('conn successful')
except:
    print('conn not successful') 


### artist tag and similar artist download
def add_genres(df1):
    """
    Takes a DataFrame df1, reads artist names from `artist_column`,
    queries Last.fm for top genres, writes genres in a new column,
    and returns the updated DataFrame.
    """
    df2 = df1.copy()
    
    if "Genres" not in df1.columns:
        df1["Genres"] = None

    # Optional: cache to avoid repeated API calls for same artist
    genre_cache = {}

    for idx, row in df1.iterrows():
        artist = row["Artist"]
        if not artist:
            continue

        if artist in genre_cache:
            genres = genre_cache[artist]
        else:
            try:
                print('Scraping genre for: ' + str(artist))
                artist_obj = network.get_artist(artist)
                tags = artist_obj.get_top_tags(limit=6)
                genres = [tag.item.get_name() for tag in tags]
            except Exception as e:
                print(f"Failed to get genres for {artist}: {e}")
                genres = ['unkn_genre']
            genre_cache[artist] = genres

        df1.at[idx, "Genres"] = ", ".join(genres) if genres else None


    # Correction for blank genres
    df1.loc[df1['Genres'].isna(), 'Genres'] = 'unkn_genre'

    # add a space in front to have same structure for all genres
    df1['Genres'] = ' ' +  df1['Genres']
    #merge new data onto old
    df1 = df2.merge(df1[['Artist', 'Genres']].drop_duplicates(), how='left', on=['Artist'])
    return df1.drop_duplicates()


def add_albums(df1):
    """
    Takes a DataFrame df1, reads artist names from `artist_column`,
    queries Last.fm for top albums, writes lastfm_albums in a new column,
    and returns the updated DataFrame.
    """
    #df2 = df1.copy()
    df1 = df1[['Artist_folder', 'Artist']].drop_duplicates()
    #df1["Lastfm_albums"] = None
    df_lfm = pd.DataFrame()
    # Optional: cache to avoid repeated API calls for same artist
    #album_cache = {}
    # Create a new list to store the expanded rows
    #expanded_rows = []
    
    for artist in df1['Artist']:
        if not artist:
            continue
        try:
            print('Scraping albums for: ' + str(artist))
            artist_obj = network.get_artist(artist)
            top_albums = artist_obj.get_top_albums(limit=10)
            #print(type(top_albums))
            #print(top_albums)
        except Exception as e:
            print(f"Failed to get albums for {artist}: {e}")
            continue
        for album_entry in top_albums:
            album = album_entry.item
            name = album.get_name()
            mbid = album.get_mbid()
            url = album.get_url()
            try:
                track_count = len(album.get_tracks())
            except pylast.WSError:
                track_count = None
            # Append row: [Artist, Album, Year] (drop out singles)
            if track_count < 1 or track_count > 3:
                _ = pd.DataFrame({
                    'Artist': [artist], 
                    'lfm_album': [name],
                    'lfm_tracks': [track_count],
                    'mbid': [mbid],
                    'lfm_url': [url]
                    })
                df_lfm = pd.concat([df_lfm, _], ignore_index=True)
    return df_lfm
            
            

    

def add_similar_artists(df1):
    """
    Takes a DataFrame df1 with 'Artist' column,
    queries Last.fm for similar artists for each artist,
    writes them as comma-separated strings in a new column 'Similar_Artists',
    and returns the updated DataFrame.
    """
    df2 = df1.copy()
    
    if "Similar_Artists" not in df1.columns:
        df1["Similar_Artists"] = None

    # Cache to avoid repeated API calls for the same artist
    similar_cache = {}

    for idx, row in df1.iterrows():
        artist = row["Artist"]
        if not artist:
            continue

        if artist in similar_cache:
            similar_artists = similar_cache[artist]
        else:
            try:
                print(f"Scraping similar artists for : {artist}")
                artist_obj = network.get_artist(artist)
                similar = artist_obj.get_similar(limit=5)  # limit top 5 similar artists
                similar_artists = [a.item.name for a in similar]
                similar_cache[artist] = similar_artists
            except Exception as e:
                print(f"Failed to get similar artists for {artist}: {e}")
                similar_artists = []

        df1.at[idx, "Similar_Artists"] = ", ".join(similar_artists) if similar_artists else None

    # Merge back to original DataFrame to preserve other columns
    df1 = df2.merge(df1[['Artist', 'Similar_Artists']].drop_duplicates(), 
                    how='left', on='Artist')
    return df1.drop_duplicates()




# Get years for each album (will replace 9999 ones)
def add_album_year(df1):
    """
    Adds a 'Year_lastfm' column to df1 by querying Last.fm for album release years.
    Each unique artist-album is queried only once for efficiency.
    """
    df1 = df1.copy()
    
    if "Year_lastfm" not in df1.columns:
        df1["Year_lastfm"] = None

    # Extract unique artist-album pairs
    unique_albums = df1[['Artist', 'Album']].drop_duplicates()

    # Cache for years
    year_cache = {}

    for idx, row in unique_albums.iterrows():
        artist = row['Artist']
        album = row['Album']
        if not artist or not album:
            continue

        key = (artist, album)
        if key not in year_cache:
            try:
                print(f"Fetching year for: {artist} - {album}")
                album_obj = network.get_album(artist, album)
                release_date = album_obj.get_info()  # Fetch album info
                release_date_str = info.get('releasedate', '').strip()
                
                # Extract the year if possible
                if release_date_str:
                    year = release_date_str[-4:]  # Last 4 chars are usually the year
                    year_cache[key] = int(year) if year.isdigit() else None
                else:
                    year_cache[key] = None
            except Exception as e:
                print(f"Failed to get year for {artist} - {album}: {e}")
                year_cache[key] = None

    # Assign the cached year to all matching rows in df1
    df1['Year_lastfm'] = df1.apply(lambda row: year_cache.get((row['Artist'], row['Album'])), axis=1)

    return df1

'''

def add_album_year(df1):
    """
    Adds album release year to a DataFrame using pylast (Last.fm).
    Parameters: df1 : pandas.DataFrame with 'Artist' and 'Album' columns
    Returns: df1 : pandas.DataFrame with new 'Year' column
    """
    df2 = df1.copy()
    album_cache = {}  # cache for (artist, album) -> year
    years = []

    for _, row in df1.iterrows():
        print('entering loop')
        artist = row['Artist']
        album = row['Album']
        cache_key = (artist.lower(), album.lower())  # normalize for case-insensitive caching
        print(str(cache_key))

        try:
            print(f"Scraping year for: {artist} - {album}")
            album_obj = network.get_album(artist, album)
            print('album_obj defined')
            print(type(album_obj))
            print(album_obj.get_release_date)
            help(album_obj.get_release_date)
            release_date = album_obj.get_release_date()  # "YYYY-MM-DD" or None
            print('release_date defined')
            if release_date and release_date.strip():
                year = int(release_date.split("-")[0])
                print('aa122')
            else:
                year = None
                print('aa12121')
        except pylast.WSError:
            print("pylast error")
            year = None
        except Exception:
            print("blank error")
            year = None
        break
        album_cache[cache_key] = year

        
        years.append(year)
        
    df1['Year'] = years
    df1 = df2.merge(df1[['Artist', 'Album', 'Year']].drop_duplicates(), how='left', on=['Artist', 'Album'])
    return df1.drop_duplicates()
'''







