"""Import validated media from local OSSIA, Kaguya and BNO resource archives."""
from argparse import ArgumentParser
from pathlib import Path
import json

from bno.source_import import import_archives


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--arte", type=Path, default=Path("Arte"),
                        help="Destination Arte folder (default: ./Arte)")
    parser.add_argument("archives", type=Path, nargs="+",
                        help="Local ZIPs containing Naruto Online assets")
    args = parser.parse_args()
    result = import_archives(args.archives, args.arte)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
