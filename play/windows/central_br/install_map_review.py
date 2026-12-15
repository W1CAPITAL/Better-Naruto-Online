"""Build an installable visual tile pack from a reviewed BNO map archive."""
from argparse import ArgumentParser
from pathlib import Path
import json

from .recover_maps import export_installable_tiles


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="BNO-Mapas-Revisao-07.zip")
    parser.add_argument("output", type=Path, help="BNO-Mapas-Revisao-07-Instalavel.zip")
    args = parser.parse_args()
    print(json.dumps(export_installable_tiles(args.review, args.output),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
