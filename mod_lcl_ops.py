#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12

# mod_folder
# Import libraries
# # import time
import os
import shutil
import re
import pandas as pd
from unidecode import unidecode


def read_links(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def walk_folder(music_folder):
    _ = []
    for root, dirs, files in os.walk(music_folder):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext != '.mp3':
                continue  # Skip non-audio files
            
            fullpath = os.path.join(root, file)
            rel_path = os.path.relpath(fullpath, music_folder)
            parts = rel_path.split(os.sep)

            # Artist = level 1
            artist = parts[0] if len(parts) > 0 else None
            # Album = level 2
            album = parts[1] if len(parts) > 1 else None
            # Sublevels = level 3+ (after level 2)
            sublevels = "/".join(parts[2:-1]) if len(parts) > 3 else ""
            
            trackname = file  # include extension
            extension = ext   # only extension
            #track_no = file[:2] if file[:2].isdigit() else None

            _.append({
                "Artist_folder": artist,
                "Album_folder": album,
                "Sublevel_folders": sublevels,
                #"Track_no": track_no,
                "Trackname": trackname,
                "Fullpath": fullpath,
                "Extension": extension
            })

    df1 = pd.DataFrame(_)
    #df1.to_excel('trial.xlsx')
    # Track no creation
    df1["Track_no"] = df1["Trackname"].str.extract(
        r'^(?:\D*?)\b(?:track\s*)?[\[\(\-]*?(\d{1,2})(?!\d)\b',
        flags=re.IGNORECASE
    )
    df1.loc[df1["Track_no"].isna(),"Track_no"] = '99' #Fill in na
    #df["track_no"] = df["track_no"].astype("Int64")
    '''
    examples
                        file  track_no
    0        01 song.mp3         1
    1   12 track name          12
    2       4 asdasd           4
    3       abc song          NaN
    4     123 invalid         NaN
    5         3. asda           3
    6        03-Title          3
    7       [03] Title         3
    8   (7) Another song       7
    9  Track 9 - example       9
    '''
    return df1

def process_artists(df1): 
    df1["Artist"] = df1["Artist_folder"].copy()
    ### Drop duplic. and sort
    #df1 = df1.drop_duplicates(subset='Artist').sort_values(by=['Artist'])

    ### Filter out [genre] or (genre) from name
    df1['Artist'] = (
    df1['Artist']
    .str.replace(r'[\[\(].*?[\]\)]', '', regex=True)
    .str.strip()
    )
    
    # Remove "-" and "topic" (case-insensitive)
    df1["Artist"] = df1["Artist"].str.replace(r"-|topic|official|band|channel", "", flags=re.IGNORECASE, regex=True)
    # Optional: strip leading/trailing spaces
    df1["Artist"] = df1["Artist"].str.strip()

    '''
    # filter out specific words
    df1 = df1[
        ~df1['Artist'].str.contains(
            r'disc',
            case=False,
            regex=True,
            na=False,
        )
    ]    
    df1 = df1[
        ~df1['Artist'].str.contains(
            r'CD',
            regex=True,
            na=False,
        )
    ]
    '''
    ### Keep only non-blanks and non-.mediaartlocal folders
    df1 = df1[(df1['Artist'] != '') & (df1['Artist'] != '.mediaartlocal')].reset_index(drop=True)
    # Convert to english chars
    df1['Artist'] = df1['Artist'].apply(unidecode)
    df1["Artist"] = df1["Artist"].str.title()

    return df1

def process_albums(df1):
    df1['Album'] = df1['Album_folder'].copy()
    
    ### Check if album names include 4 digits and require correction
    df1['Album'] = (
        df1['Album']
        .apply(unidecode)  # Convert to english chars
        # Step 1: remove leading text + year + separators before album name
        .str.replace(r'^.*?(?:\b\d{4}\b)[\s\-\.\)]*', '', regex=True)
        # Step 2: remove any remaining digits attached to letters at start
        .str.replace(r'^([A-Za-z]+)\d+', r'\1', regex=True)
        # Step 3: remove unwanted chars but keep letters, spaces, and parentheses
        .str.replace(r'[^\w\s\(\)]', '', regex=True)
        #.str.replace(r'[^A-Za-z\s\(\)]', '', regex=True) #deletes tr chars
        # Step 4: collapse multiple spaces
        .str.replace(r'\s+', ' ', regex=True)
        .str.strip()
    )
    
    ### Drop blanks and .mediaartlocal folders
    #df1 = df1[(df1['Album'] != '') & (df1['Album'] != '.mediaartlocal')].reset_index(drop=True)
    # Remove "-" and "topic" (case-insensitive)
    df1["Album"] = df1["Album"].str.replace(r"topic|official|band", "", flags=re.IGNORECASE, regex=True)

    # Convert to english chars
    df1['Album'] = df1['Album'].apply(unidecode)
    df1["Album"] = df1["Album"].str.title()
    return df1


def process_year(df1): 
    df1["Year"] = df1["Album_folder"].copy()
    # Use regex to extract 4-digit numbers that look like years
    df1["Year"] = df1["Album_folder"].str.extract(r'(\b\d{4}\b)', expand=False)
    # Replace missing or 9999 ones with last fm data
    #df1.loc[df1['Year'].isna(), 'Year'] = df1.loc[df1['Year'].isna(), 'Year_lastfm'].copy()
    #df1.loc[df1['Year'] == '9999', 'Year'] = df1.loc[df1['Year'] == '9999', 'Year_lastfm'].copy()
    # Replace missing values with '9999'
    df1["Year"] = df1["Year"].fillna('9999')
    # Rewrite year so that each artist+album will have a unique one
    df1['Year'] = df1.groupby(['Artist', 'Album'])['Year'].transform('first')
    return df1


genre_keywords = {
    'core': [' metalcore', ' deathcore', ' hardcore'],
    'prog': [' math', ' djent', ' progressive'],
    'folk': [' folk', ' viking', ' pagan', ' celtic', ' oriental'],
    'indstr': [' industrial'],
    'doom': [' doom'],
    'gothic': [' gothic', ' symphonic'],
    'death': [' death'],
    'nu': [' nu'],
    'heavy': [' heavy', ' thrash', ' power metal', ' speed metal'],
    'hardR': ['hard rock'],
    'instr': [' instrumental'],
    'psych': [' psychedelic', 'stoner'],
    'atmsph': ['post-metal', 'post-rock', 'atmospheric', ' dream', 'melancholic'],
    'sgaze': ['shoegaze', 'nu-gaze', 'nugaze'],
    'indie': ['indie'],
    'black': [' black'],
    'melo': [' melodic'],
    'punk': [' punk'],
    'grunge': [' grunge'],
    'turksR': ['turkish rock', 'anatolian rock'],
    'altR': [' alternative rock'],
    'rap': [' rap', ' rapcore', 'hip hop', 'hip-hop'],
    'pop': ['pop'],
    'jazz': ['jazz', 'soul'],
    'bossa': ['bossa nova'],
    'elctrn': ['electronic', 'dance'],
    'ska': [' ska'],
    'dubstep': ['dubstep', 'drum&bass', 'drum and bass'],
    'chiptune': ['chiptune'],
    'edm': ['edm'],
    'electroclash': ['electroclash'],
    'electropop': ['electropop'],
    'house': ['house'],
    'synth': ['synth', 'synthwave']
}

def assg_genre(df1):
    '''
    Read genre column, 
    follow dict above to minimize genre variation. 
    Write assg genre in new col.
    (Genre order should be kept)
    '''
    assg_list = []

    for genre_str in df1['Genres']:
        found = []
                
        for group, keywords in genre_keywords.items():
            if isinstance(genre_str, str) and genre_str:
                # ensures genre_str is a string and not empty
                # find earliest position of any keyword in this group
                positions = [
                    genre_str.lower().find(kw)
                    for kw in keywords
                    if kw in genre_str.lower()
                ]
                if positions:
                    found.append((min(positions), group))

        # sort by first appearance in Genres
        found.sort(key=lambda x: x[0])

        assg_list.append(', '.join(group for _, group in found))

    df1['Assg_genre'] = pd.Series(assg_list).str.strip()
    df1['Assg_artist'] = df1['Artist']
    #+ ' (' + df1['Assg_genre'] + ')'
    #Remove paranthesis for artist w/o assg_genre
    df1['Assg_artist'] = (
        df1['Assg_artist']
        .str.replace(r'\s*\(\s*\)', '', regex=True)
        .str.strip()
    )
    return df1


def rename_path(df1, music_folder):
    print('\n\n    Folder renaming started...')
    ### will rename artist folders
    #try:
    #    input("\n\n    Press enter to rename artist folder names...\n")
    #except SyntaxError:
    #    pass
    
    # drop dupl artist&album names.
    df1["new_alb"] = df1["Artist"] + ' - ' + df1["Year"] + ' - ' + df1["Album"]
    df3 = df1.drop_duplicates(subset=['Artist_folder']).copy()
    #df3.to_excel('df3.xlsx')
    
    df2 = df1.drop_duplicates(
        subset=['Artist_folder', 'Album_folder', 'Year', 'Album']
        ).copy().sort_values(['Artist', 'Album', 'Year']).reset_index()
    #df2.to_excel('df2.xlsx')
    
    old_artst = 'Artist_folder'
    old_alb = 'Album_folder'
    new_artst = 'Assg_artist'
    new_alb = 'new_alb'
    
    # Rename artists
    for i in df3.index:
        try:
            old = os.path.join(music_folder, df3.loc[i, old_artst]).strip()
            new = os.path.join(music_folder, df3.loc[i, new_artst]).strip()
            os.rename(old, new)
            print('    Renamed '+ str(df3.loc[i, old_artst]) + '\n         to ' + str(df3.loc[i, new_artst]))
        except:
            print('Problem artist item: ', old)
            continue

        
    # Rename albums
    for i in df2.index:
        try:
            old = os.path.join(
                music_folder, df2.loc[i, new_artst], df2.loc[i, old_alb]
                ).strip()
            new = os.path.join(
                music_folder, df2.loc[i, new_artst], df2.loc[i, new_alb]
                ).strip()
            
            if i>0 and df2.loc[i,'new_alb'] == df2.loc[(i-1),'new_alb']:
                for item in os.listdir(old):
                    src_path = os.path.join(old, item)
                    dst_path = os.path.join(new, item)
                    shutil.move(src_path, dst_path)
                os.rmdir(old)
                print('    Moved and deleted '+ str(df2.loc[i, old_alb]) + '\n')
            else:
                os.rename(old, new)
                print('    Renamed '+ str(df2.loc[i, old_alb]) + '\n         to ' + str(df2.loc[i, new_alb]))
        except:
            print('\n  Problem album item: ', old)
            continue
    print('\n    Renaming finished successfully.')
    return

#def create_names(df1):
    
