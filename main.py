"""Vstupní bod MZI – spustí lokální server."""
import argparse

from src.ui.app import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MZI – lokální nástroj")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run(port=args.port)
