#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8
###!/usr/bin/env python3.12

# mod_folder
# Import libraries
# # import time
import pandas as pd
from mutagen.id3 import ID3, ID3NoHeaderError, TPE1, TPE2, TALB, TCON, COMM, TIT2, TRCK, TDRC

# Function to write ID3 tags

# Batch processing version
def write_tags(df1):
    """
    Writes ID3 tags for each track in df1 using full Mutagen API.
    Columns expected in df1: 'Fullpath', 'Artist', 'Album', 'Genres', 'Similar_Artists'
    """
    print('\n    Tagger is running. Preparing data...')
    tracks = []  # List to hold all modified audio objects

    for _, row in df1.iterrows():
        
        path = row['Fullpath']
        try:
            audio = ID3(path)
        except ID3NoHeaderError:
            audio = ID3()
        
        # Set standard tags
        audio.delall("TPE1")  # remove existing artist
        audio.add(TPE1(encoding=3, text=row['Artist']))       # Track artist

        audio.delall("TPE2")  # remove existing album artist
        audio.add(TPE2(encoding=3, text=row['Assg_artist']))       # Album artist

        audio.delall("TALB")  # remove existing album
        audio.add(TALB(encoding=3, text=row['Album']))  # Album 
        
        audio.delall("TRCK")  # remove existing track no
        audio.add(TRCK(encoding=3, text=str(row['Track_no'])))
        
        #audio.add(TIT2(encoding=3, text=row['Trackname']))      # Track title
        
        audio.delall("TDRC")  # remove existing year
        audio.add(TDRC(encoding=3, text=row['Year']))  # add new year in YYYY format
                
        if row['Genres']:
            audio.delall("TCON")  # remove existing genre
            audio.add(TCON(encoding=3, text=row['Genres']))

        # Set similar artists as comment
        similar_artists = row.get('Similar_Artists')
        if similar_artists:
            # Remove previous similar artist comments with this description
            audio.delall("COMM")
            try:
                audio.add(COMM(encoding=3, lang='eng', desc='Similar Artists', text=similar_artists))
            except:
                #print('No similar artist')
                continue


        # Collect the modified audio object
        tracks.append((audio, path))
        
    # After modifying all tracks, save them
    print(
        '    Will write tags into tracks, only errors will be shown.'
        'Might take some time...\n'
        )
    for audio, path in tracks:
        try:
            audio.save(path)
        except Exception as e:
            print(f"    Cannot write tags for {path}. Error: {e}")

    print("    Tag writing completed.")
    return


'''
# Old version
def write_tags(df1):
    """
    Writes ID3 tags for each track in df1 using full Mutagen API.
    Columns expected in df1: 'Fullpath', 'Artist', 'Album', 'Genres', 'Similar_Artists'
    """
    print('\n    Will write tags into tracks...\n')
    for _, row in df1.iterrows():
        path = row['Fullpath']
        try:
            audio = ID3(path)
        except ID3NoHeaderError:
            audio = ID3()
        
        # Set standard tags
        audio.delall("TPE1")  # remove existing artist
        audio.add(TPE1(encoding=3, text=row['Assg_artist']))       # Track artist

        audio.delall("TPE2")  # remove existing album artist
        audio.add(TPE2(encoding=3, text=row['Assg_artist']))       # Album artist

        audio.delall("TALB")  # remove existing album
        audio.add(TALB(encoding=3, text=row['Album']))
        
        if row['Genres']:
            audio.delall("TCON")  # remove existing genre
            audio.add(TCON(encoding=3, text=row['Genres']))

        # Set similar artists as comment
        similar_artists = row.get('Similar_Artists')
        if similar_artists:
            # Remove previous similar artist comments with this description
            audio.delall("COMM")
            audio.add(COMM(encoding=3, lang='eng', desc='Similar Artists', text=similar_artists))

        # Save changes
        try:
            audio.save(path)
        except:
            print(f"    Cannot write tags for \n{path}")
        
    return
'''
