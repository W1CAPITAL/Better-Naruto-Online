"""Entry point for the independent development module only."""
import argparse
import sys
from pathlib import Path
from admin import menu
from player import main as player_main
from server import make_server
from world import World


def runtime_db_path(frozen=None, executable=None):
    if frozen is None:
        frozen = getattr(sys, 'frozen', False)
    base = Path(executable or sys.executable).resolve().parent if frozen else Path(__file__).resolve().parent
    return base / 'data' / 'world.sqlite3'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Independent local development module. Not a game patch.')
    parser.add_argument('mode', choices=['server', 'admin', 'player'], nargs='?')
    args = parser.parse_args(argv)
    mode = args.mode
    if not mode:
        parser.print_help()
        return 0
    if mode == 'player':
        player_main()
    elif mode == 'admin':
        menu(World(runtime_db_path()))
    else:
        with make_server(World(runtime_db_path())) as server:
            print('Local development server: http://127.0.0.1:8765', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
