# Y26P01_YTmusic_m_dwl/ 

  - mains

    - Main_ldwl.py

      - read text file

      - initiate dwld

      - wait for input (enter)

      - Read artist names in folder and create a table. Clean the names.       df1 = mod_lcl_ops.walk_folder(music_folder)       df1 = mod_lcl_ops.process_artists(df1)       df1 = mod_lcl_ops.process_albums(df1)       df1 = mod_lcl_ops.process_year(df1)

      - *NEW* Photo scrape & dwld

      - Send table to lastfm and write tags       df1 = mod_mbz.add_genres(df1)       df1 = mod_mbz.add_similar_artists(df1)

      - Rename artist tag and folder (core prog etc)       mod_lcl_ops.assg_genre(df1)       Write tags into files to_excel       mod_tagger.write_tags(df1)       Rename artist folder names       mod_lcl_ops.rename_path(df1, music_folder)

    - Main_tag.py

      - input music folder

      - df1 = mod_lcl_ops.walk_folder(music_folder)       df1 = mod_lcl_ops.process_artists(df1)       df1 = mod_lcl_ops.process_albums(df1)       df1 = mod_lcl_ops.process_year(df1)

      - Send table to lastfm and write tags       df1 = mod_mbz.add_genres(df1)       df1 = mod_mbz.add_album_year(df1)       mod_musicbrainz.update_years(df1)

      - mod_lcl_ops.assg_genre(df1)

      - df1.to_excel(Genre_lib)

      - mod_tagger.write_tags(df1)

      - Rename artist folder names       mod_lcl_ops.rename_path(df1, music_folder)

  - modules

    - mod_down.py

    - mod_lastfm.py

    - mod_lcl_ops.py

      - process_artists(df1): 

        - Filter out [text] or (text) from name         Remove "-" and "topic"          Delete blanks and .mediaartlocal folders         Convert to english chars

      - process_albums(df1)

        - Step 1: remove leading text + year + separators before album name         Step 2: remove any remaining digits attached to letters at start         Step 3: remove unwanted chars but keep letters, spaces, and parentheses         Step 4: collapse multiple spaces         Remove "-" and "topic"         Convert to english chars

      - process_year(df1)

      - assg_genre(df1)

        - Create df1['Assg_genre'] column

        - Create df1['"Assg_artist'"] (for now = artist)

    - mod_mbrainz.py

      - add_album_year

    - mod_scraper.py

      - scrape artist photo

      - scrape album photo

    - mod_tagger.py

      - mutagen >> write_tags

