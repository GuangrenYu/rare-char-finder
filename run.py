"""Convenience script to download data and start the server."""

import subprocess
import sys
import os

BACKEND_DIR = os.path.join(os.path.dirname(__file__), "backend")


def main():
    # Download data if needed
    ids_path = os.path.join(BACKEND_DIR, "data", "ids.txt")
    if not os.path.exists(ids_path):
        print("Data files not found. Downloading...")
        subprocess.run(
            [sys.executable, os.path.join(BACKEND_DIR, "download_data.py")],
            check=True,
        )

    # Start server
    print("\nStarting server at http://localhost:8000\n")
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
