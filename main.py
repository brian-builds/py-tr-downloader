"""
Simple libtorrent magnet downloader with stdout progress.

Usage:
    python libtorrent_downloader.py <MAGNET_URI> [SAVE_PATH]
"""

import os
import sys
import time

import libtorrent as lt


def download_magnet(magnet_uri: str, save_path: str = ".") -> None:
    """Download a magnet link using libtorrent and print progress."""
    if not magnet_uri or not magnet_uri.startswith("magnet:"):
        raise ValueError("A valid magnet URI is required")

    absolute_save_path = os.path.abspath(save_path)
    os.makedirs(absolute_save_path, exist_ok=True)

    session = lt.session()
    session.listen_on(6881, 6891)

    # Enable DHT for trackerless magnets
    try:
        session.add_dht_router("router.bittorrent.com", 6881)
        session.add_dht_router("router.utorrent.com", 6881)
        session.add_dht_router("dht.transmissionbt.com", 6881)
        session.start_dht()
    except Exception:
        # If DHT isn't available, continue without it
        pass

    add_params = {
        "save_path": absolute_save_path,
    }
    handle = lt.add_magnet_uri(session, magnet_uri, add_params)

    state_labels = [
        "queued",
        "checking",
        "downloading metadata",
        "downloading",
        "finished",
        "seeding",
        "allocating",
        "checking fastresume",
    ]

    print("Fetching metadata...")
    while not handle.has_metadata():
        status = handle.status()
        print(
            f"state={state_labels[status.state]} "
            f"down_rate={int(status.download_rate/1024)} KiB/s "
            f"peers={status.num_peers}",
            end="\r",
            flush=True,
        )
        time.sleep(1)
    print("\nMetadata acquired. Starting download...")

    while not handle.is_seed():
        status = handle.status()
        progress_pct = int(status.progress * 100)
        print(
            f"{handle.name()} - {progress_pct}% "
            f"down={int(status.download_rate/1024)} KiB/s "
            f"up={int(status.upload_rate/1024)} KiB/s "
            f"peers={status.num_peers} "
            f"state={state_labels[status.state]}",
            end="\r",
            flush=True,
        )
        time.sleep(1)

    print(f"\nComplete: {handle.name()} -> {absolute_save_path}")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python libtorrent_downloader.py <MAGNET_URI> [SAVE_PATH]")
        sys.exit(1)

    magnet_uri = sys.argv[1]
    save_path = sys.argv[2] if len(sys.argv) > 2 else "."

    try:
        download_magnet(magnet_uri, save_path)
    except Exception as exc:
        print(f"Error: {exc}")
        sys.exit(2)


if __name__ == "__main__":
    main()


