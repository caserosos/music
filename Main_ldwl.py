#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8

import os
import threading
from queue import Queue

import mod_down
import mod_lcl_ops
import mod_net_ops
import mod_tagger
import mod_photos


music_folder = "/home/caser/Music/YTmusic/"
link_file = "/home/caser/Documents/110_Shared2a/Dwnl music links.txt"
NUM_WORKERS = 3


def validate_paths():
    """Validate required folders and files."""

    if not os.path.isdir(music_folder):
        raise FileNotFoundError(music_folder)

    if not os.path.isfile(link_file):
        raise FileNotFoundError(link_file)


def download_music():
    """Download music using multiple workers."""

    links = mod_lcl_ops.read_links(link_file)

    if not links:
        print("    No download links found.")
        return

    q = Queue()

    for link in links:
        q.put(link)

    threads = []

    try:
        for _ in range(NUM_WORKERS):
            thread = threading.Thread(
                target=mod_down.worker,
                args=(q, music_folder),
                daemon=True
            )
            thread.start()
            threads.append(thread)

        q.join()

    except KeyboardInterrupt:
        print("\n    Download interrupted.")

    finally:
        for _ in threads:
            q.put(None)

        for thread in threads:
            thread.join()


def scrape_photos():
    """Scrape artist and album photos."""

    print("    Scraping photos...", flush=True)

    mod_photos.scrape_music_photos(
        genre_path=music_folder,
        skip_existing=True,
        export_excel=True
    )


def process_music():
    """Scan, process, tag and rename music."""

    print("    Scanning music...", flush=True)

    df1 = mod_lcl_ops.walk_folder(music_folder)

    if df1.empty:
        print("    No MP3 files found.")
        return

    print("    Processing names...", flush=True)

    df1 = mod_lcl_ops.process_artists(df1)
    df1 = mod_lcl_ops.process_albums(df1)
    df1 = mod_lcl_ops.process_year(df1)

    print("    YouTube Music lookup...", flush=True)

    ytmusic = mod_net_ops.init_ytmusic()
    df1 = mod_net_ops.add_album_year(df1, ytmusic)
    df1 = mod_net_ops.update_years(df1)
    _ = input('press enter to revise tags and folder names')
    print("    Writing tags...", flush=True)

    mod_tagger.write_tags(df1)

    print("    Renaming folders...", flush=True)

    mod_lcl_ops.rename_path(df1, music_folder)


def main():
    """Run the complete music processing workflow."""

    print("\n    Downloader started...", flush=True)

    validate_paths()

    download_music()

    input("\n    Press Enter to continue...")

    scrape_photos()

    process_music()

    print("\n    Finished.", flush=True)


if __name__ == "__main__":
    main()
