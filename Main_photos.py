#!/usr/bin/env /home/caser/PyVEnv/Py313/bin/python3
# coding: utf-8


from pathlib import Path
from mod_photos import scrape_music_photos


def main():

    # Select genre folder
    path = input("Enter genre folder path: ").strip().strip('"')

    if not path:
        print("No folder specified.")
        return

    genre_path = Path(path)

    if not genre_path.is_dir():
        print(f"Folder does not exist: {genre_path}")
        return

    print(f"\nStarting photo scraper...\n")

    try:
        df = scrape_music_photos(
            genre_path=genre_path,
            skip_existing=True,
            export_excel=True
        )

        print("\nScraping completed.")
        print(f"Artists/albums processed: {len(df)}")
        print(f"Excel report: {genre_path / 'photo_report.xlsx'}")

    except Exception as exc:
        print(f"\nScraping failed: {exc}")


if __name__ == "__main__":
    main()
