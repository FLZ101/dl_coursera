import argparse
import sys
import webbrowser

import dl_coursera
from dl_coursera.gui_server import GuiServer


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog='dl_coursera_gui',
        description='Local web GUI for dl_coursera',
    )
    parser.add_argument(
        '--host',
        default='127.0.0.1',
        choices=['127.0.0.1', 'localhost', '::1'],
        help='loopback address to bind (default: 127.0.0.1)',
    )
    parser.add_argument(
        '--port',
        type=int,
        default=0,
        help='port to bind; 0 picks a free port (default: 0)',
    )
    parser.add_argument(
        '--no-browser',
        action='store_true',
        help='do not open the default browser',
    )
    parser.add_argument(
        '--version',
        action='version',
        version='%%(prog)s %s' % dl_coursera.app_version,
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = _parse_args(argv)
    try:
        server = GuiServer(host=args.host, port=args.port)
    except (OSError, ValueError) as exc:
        print('Failed to start GUI server: %s' % exc, file=sys.stderr)
        sys.exit(1)

    url = server.url
    print('dl_coursera GUI running at %s' % url, flush=True)
    print('Press Ctrl+C to stop.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()
