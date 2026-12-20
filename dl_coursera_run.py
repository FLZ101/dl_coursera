import argparse
import sys
import textwrap

from tqdm import tqdm

import dl_coursera

from dl_coursera.app import (
    CrawlProgressEvent,
    DownloadProgressEvent,
    FinishedEvent,
    JobConfig,
    JobController,
    PhaseEvent,
    RetryEvent,
    _CACHE_SCHEMA_VERSION,
    _dir_cache,
    _file_json_options,
    _file_log,
    _file_pkl_crawl,
    _options_for_cache,
    _refresh_cache,
    configure_logger as config_logger,
    crawl,
    download,
    gather_dl_tasks,
    parse_subtitles,
)
from dl_coursera.lib.misc import (
    get_latest_app_version,
    get_current_app_version,
)


def _parse_subtitles(value):
    try:
        return parse_subtitles(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc))


class _CliProgress:
    def __init__(self):
        self._crawl_bar = None
        self._download_bar = None

    def __call__(self, event):
        if isinstance(event, CrawlProgressEvent):
            if self._crawl_bar is None:
                self._crawl_bar = tqdm(
                    desc='Crawling...',
                    bar_format='{bar:31} [{percentage:3.0f}%] {n_fmt}/{total_fmt} {desc}',
                )
            self._crawl_bar.reset(total=max(event.total, 1))
            self._crawl_bar.update(event.done)
            self._crawl_bar.refresh()
        elif isinstance(event, DownloadProgressEvent):
            if self._download_bar is None and event.total > 0:
                self._download_bar = tqdm(
                    desc='Downloading...',
                    bar_format='{bar:31} [{percentage:3.0f}%] {n_fmt}/{total_fmt} {desc}',
                    total=event.total,
                )
            if self._download_bar is not None:
                if event.total != self._download_bar.total:
                    self._download_bar.reset(total=max(event.total, 1))
                if event.done > self._download_bar.n:
                    self._download_bar.update(event.done - self._download_bar.n)
                self._download_bar.refresh()
        elif isinstance(event, RetryEvent):
            for bar in (self._crawl_bar, self._download_bar):
                if bar is not None:
                    bar.refresh()
        elif isinstance(event, PhaseEvent):
            if event.phase == 'downloading' and self._crawl_bar is not None:
                self._crawl_bar.close()
                self._crawl_bar = None
        elif isinstance(event, FinishedEvent):
            for attr in ('_crawl_bar', '_download_bar'):
                bar = getattr(self, attr)
                if bar is not None:
                    bar.close()
                    setattr(self, attr, None)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog='dl_coursera',
        usage='%(prog)s [options] [slug]',
        allow_abbrev=False,
        add_help=True,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            'A simple, fast, and reliable Coursera downloader with CLI, TUI, '
            'and web GUI.'
        ),
        epilog=textwrap.dedent("""
            Examples:
              dl_coursera --cookies cookies.txt --outdir out learning-how-to-learn
              dl_coursera --cookies cookies.txt --outdir out --spec machine-learning
              dl_coursera --gui
              dl_coursera --tui

            Run without arguments in an interactive terminal to open the TUI.
            On success you will see `Done :-)`.

            Troubleshooting:
              https://github.com/FLZ101/dl_coursera#troubleshooting
            """),
    )
    parser.add_argument(
        '--gui',
        action='store_true',
        help='launch the local web GUI (alias: dl_coursera_gui)',
    )
    parser.add_argument(
        '--tui',
        action='store_true',
        help='launch the terminal UI (interactive terminal required)',
    )
    parser.add_argument(
        '--no-browser',
        action='store_true',
        help='with --gui, do not open the browser',
    )
    parser.add_argument(
        '--host',
        default='127.0.0.1',
        choices=['127.0.0.1', 'localhost', '::1'],
        help='with --gui, loopback address to bind (default: 127.0.0.1)',
    )
    parser.add_argument(
        '--port',
        type=int,
        default=0,
        help='with --gui, port to bind; 0 selects a free port (default: 0)',
    )
    parser.add_argument(
        '--cookies',
        required=False,
        metavar='COOKIES_FILE',
        help='path to the exported cookies file (required for CLI)',
    )
    parser.add_argument(
        '--outdir', default='.', help="output directory (default: current directory)"
    )
    parser.add_argument(
        '--spec',
        action='store_true',
        help='treat SLUG as a specialization instead of a course',
    )
    parser.add_argument(
        '--quiz',
        action='store_true',
        help='include quizzes',
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='re-download files even if they already exist',
    )
    parser.add_argument(
        '--subtitles',
        metavar='LANGUAGES',
        default=None,
        type=_parse_subtitles,
        help=(
            'comma-separated subtitle language names or codes, e.g. '
            '`en, zh-CN\' or `English, Chinese (Simplified)\'. '
            'Default: the only available language, or English if available.'
        ),
    )
    parser.add_argument(
        '--version', action='version', version='%%(prog)s %s' % dl_coursera.app_version
    )
    parser.add_argument('slug', nargs='?', help='course or specialization slug')

    args = vars(parser.parse_args(argv))

    if args['gui']:
        if args['tui']:
            parser.error('--gui and --tui cannot be used together')
        from dl_coursera_gui import main as gui_main

        gui_argv = ['--host', args['host'], '--port', str(args['port'])]
        if args['no_browser']:
            gui_argv.append('--no-browser')
        return gui_main(gui_argv)

    is_tty = sys.stdin.isatty() and sys.stdout.isatty()
    if args['tui'] or (not args['cookies'] and not args['slug'] and is_tty):
        if args['cookies'] or args['slug']:
            parser.error('--tui does not accept download arguments')
        if not is_tty:
            print('The TUI requires an interactive terminal.', file=sys.stderr)
            sys.exit(2)
        from dl_coursera.tui import main as tui_main

        return tui_main()

    if not args['cookies'] and not args['slug']:
        parser.print_help()
        sys.exit(2)
    if not args['cookies']:
        parser.error('the following arguments are required: --cookies')
    if not args['slug']:
        parser.error('the following arguments are required: slug')

    try:
        latest_version = get_latest_app_version()
    except Exception:
        latest_version = None
    current_version = get_current_app_version()
    if latest_version is not None and latest_version > current_version:
        msg = textwrap.dedent(
            f"A newer version {latest_version} is available.",
        )
        print(msg, file=sys.stderr, flush=True)

    config = JobConfig(
        cookies_file=args['cookies'],
        slug=args['slug'],
        outdir=args['outdir'],
        is_spec=args['spec'],
        include_quiz=args['quiz'],
        subtitle_langs=args['subtitles'],
        force=args['force'],
    )

    controller = JobController()
    progress = _CliProgress()
    controller.add_listener(progress)
    controller.start(config)
    try:
        controller.wait()
    except KeyboardInterrupt:
        controller.cancel()
        controller.wait()
        sys.stderr.flush()
        sys.exit(130)

    snapshot = controller.snapshot()
    sys.stderr.flush()
    if snapshot.state == 'done':
        print('Done :-)')
        return

    if snapshot.summary is not None and snapshot.summary.failures:
        for failure in snapshot.summary.failures:
            print(
                'Failed to download: %s' % failure.get('url', failure),
                file=sys.stderr,
            )
        print(
            '%d download(s) failed. See the log for details.'
            % len(snapshot.summary.failures),
            file=sys.stderr,
        )
    elif snapshot.state == 'cancelled':
        print('Cancelled.', file=sys.stderr)

    sys.stderr.flush()
    sys.exit(1)


if __name__ == '__main__':
    main()
