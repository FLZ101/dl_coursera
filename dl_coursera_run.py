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


def main():
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        add_help=True,
        description='A simple, fast, and reliable Coursera crawling & downloading tool',
        epilog=textwrap.dedent("""
            If the command succeeds, you shall see `Done :-)`.
            If errors occur, visit `https://github.com/FLZ101/dl_coursera`
            for the troubleshooting guide.
            """),
    )
    parser.add_argument(
        '--cookies',
        required=True,
        metavar='COOKIES_FILE',
        help='path of the cookies file',
    )
    parser.add_argument(
        '--outdir', default='.', help="the output directory. Default: `.'"
    )
    parser.add_argument(
        '--spec', action='store_true', help='indicate that @slug is of a specialization'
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
            'comma-separated subtitle language codes without spaces, e.g. `en,zh-CN\'. '
            'Typical codes: en, zh-CN, es, fr, de, pt-BR, ja, ko, ru, it, ar, hi. '
            'Default: download the only available language; otherwise English if available.'
        ),
    )
    parser.add_argument(
        '--version', action='version', version='%%(prog)s %s' % dl_coursera.app_version
    )
    parser.add_argument('slug', help='slug of the specialization/course')

    args = vars(parser.parse_args())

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
