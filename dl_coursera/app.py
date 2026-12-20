"""Shared application service used by the CLI, TUI, and web GUI."""

import json
import logging
import os
import pickle
import threading
import time
from collections import deque
from dataclasses import dataclass, field

import requests

from .Crawler import Crawler, login
from .DLTaskGatherer import DLTaskGatherer
from .Downloader import DownloaderBuiltin
from .define import *
from .languages import parse_subtitle_languages
from .lib.misc import change_ext
from .lib.TaskScheduler import TaskScheduler
from .ui.i18n import normalize_ui_language, translate

# ---------------------------------------------------------------------------
# Cache paths and invalidation
# ---------------------------------------------------------------------------


def cache_dir(outdir, slug):
    return os.path.join(outdir, slug, '.cache')


def file_log(outdir, slug):
    return os.path.join(cache_dir(outdir, slug), 'main.log')


def file_pkl_crawl(outdir, slug):
    return os.path.join(cache_dir(outdir, slug), 'crawl.pkl')


def file_json_options(outdir, slug):
    return os.path.join(cache_dir(outdir, slug), 'options.json')


# Backward-compatible private aliases used by earlier code/tests.
_dir_cache = cache_dir
_file_log = file_log
_file_pkl_crawl = file_pkl_crawl
_file_json_options = file_json_options

_CACHE_SCHEMA_VERSION = 1


def options_for_cache(args):
    return {
        'cache_version': _CACHE_SCHEMA_VERSION,
        'quiz': args['quiz'],
        'spec': args['spec'],
    }


_options_for_cache = options_for_cache


def refresh_cache(outdir, slug, args):
    """Invalidate the crawl cache when crawl-affecting options change."""

    options = options_for_cache(args)
    options_file = file_json_options(outdir, slug)

    old_options = None
    if os.path.exists(options_file):
        try:
            with open(options_file, encoding='UTF-8') as ifs:
                old_options = json.load(ifs)
        except (OSError, ValueError):
            pass

    if old_options == options:
        return

    file_pkl = file_pkl_crawl(outdir, slug)
    cache_files = {file_pkl, change_ext(file_pkl, 'json')}

    for filename in cache_files:
        try:
            os.remove(filename)
        except FileNotFoundError:
            pass

    with open(options_file, 'w', encoding='UTF-8') as ofs:
        json.dump(options, ofs, indent=4)


_refresh_cache = refresh_cache


# ---------------------------------------------------------------------------
# Configuration, validation, errors, summaries
# ---------------------------------------------------------------------------


@dataclass
class JobConfig:
    cookies_file: str
    slug: str
    outdir: str = '.'
    is_spec: bool = False
    include_quiz: bool = False
    subtitle_langs: list[str] | None = None
    force: bool = False
    language: str = 'en'


@dataclass
class FieldError:
    field: str
    message: str


@dataclass
class UserError:
    title: str
    detail: str = ''
    hint: str = ''


@dataclass
class JobSummary:
    output_dir: str
    total_downloads: int = 0
    completed_downloads: int = 0
    failures: list[dict] = field(default_factory=list)
    elapsed: float = 0.0


@dataclass
class JobSnapshot:
    state: str = 'idle'
    phase: str | None = None
    crawl_total: int = 0
    crawl_done: int = 0
    download_total: int = 0
    download_done: int = 0
    current_activity: str = ''
    logs: list[str] = field(default_factory=list)
    error: UserError | None = None
    summary: JobSummary | None = None
    elapsed: float = 0.0


@dataclass
class Event:
    pass


@dataclass
class PhaseEvent(Event):
    phase: str


@dataclass
class CrawlProgressEvent(Event):
    total: int
    done: int


@dataclass
class DownloadProgressEvent(Event):
    total: int
    done: int


@dataclass
class RetryEvent(Event):
    pass


@dataclass
class ActivityEvent(Event):
    activity: str


@dataclass
class LogEvent(Event):
    line: str


@dataclass
class FinishedEvent(Event):
    state: str
    summary: JobSummary | None = None
    error: UserError | None = None


class JobCancelled(Exception):
    pass


def parse_subtitles(value):
    return parse_subtitle_languages(value)


def validate_config(config: JobConfig, lang='en') -> list[FieldError]:
    language = normalize_ui_language(lang) or 'en'
    errors = []

    if not config.cookies_file or not str(config.cookies_file).strip():
        errors.append(
            FieldError(
                'cookies_file',
                translate(language, 'validation.cookies_missing'),
            )
        )
    else:
        cookies_path = os.path.expanduser(str(config.cookies_file))
        if not os.path.isfile(cookies_path):
            errors.append(
                FieldError(
                    'cookies_file',
                    translate(language, 'validation.cookies_not_exist'),
                )
            )

    if not config.slug or not str(config.slug).strip():
        errors.append(
            FieldError('slug', translate(language, 'validation.slug_missing'))
        )
    elif '/' in config.slug or '\\' in config.slug:
        errors.append(
            FieldError('slug', translate(language, 'validation.slug_separator'))
        )

    if not config.outdir or not str(config.outdir).strip():
        errors.append(
            FieldError('outdir', translate(language, 'validation.outdir_missing'))
        )

    if config.subtitle_langs is not None:
        try:
            parse_subtitles(config.subtitle_langs)
        except ValueError as exc:
            token = getattr(exc, 'token', str(exc))
            errors.append(
                FieldError(
                    'subtitle_langs',
                    translate(
                        language,
                        'validation.subtitle_unknown',
                        language=token,
                    ),
                )
            )

    return errors


def error_hint(exc: BaseException, lang='en') -> UserError:
    language = normalize_ui_language(lang) or 'en'
    if isinstance(exc, CookiesExpiredException):
        return UserError(
            translate(language, 'errors.cookies.title'),
            translate(language, 'errors.cookies.detail'),
            translate(language, 'errors.cookies.hint'),
        )
    if isinstance(exc, SpecNotExistException):
        return UserError(
            translate(language, 'errors.spec.title'),
            translate(language, 'errors.spec.detail', slug=exc.slug),
            translate(language, 'errors.spec.hint'),
        )
    if isinstance(exc, CourseNotExistException):
        return UserError(
            translate(language, 'errors.course.title'),
            translate(language, 'errors.course.detail', slug=exc.slug),
            translate(language, 'errors.course.hint'),
        )
    if isinstance(exc, CrawlFailedException):
        return UserError(
            translate(language, 'errors.crawl.title'),
            translate(language, 'errors.crawl.detail', count=exc.count),
            translate(language, 'errors.crawl.hint'),
        )
    if isinstance(exc, requests.Timeout):
        return UserError(
            translate(language, 'errors.timeout.title'),
            str(exc),
            translate(language, 'errors.timeout.hint'),
        )
    if isinstance(exc, requests.RequestException):
        return UserError(
            translate(language, 'errors.network.title'),
            str(exc),
            translate(language, 'errors.network.hint'),
        )
    if isinstance(exc, DlCourseraException):
        return UserError(
            translate(language, 'errors.failed.title'),
            str(exc),
            translate(language, 'errors.failed.hint'),
        )
    return UserError(
        translate(language, 'errors.unexpected.title'),
        str(exc),
        translate(language, 'errors.unexpected.hint'),
    )


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
_LOG_DATEFMT = '%Y-%m-%d %H:%M:%S'


class _CaptureHandler(logging.Handler):
    def __init__(self, callback):
        super().__init__()
        self._callback = callback

    def emit(self, record):
        try:
            line = self.format(record)
            self._callback(line, record)
        except Exception:
            self.handleError(record)


def configure_logger(logfile: str, capture=None):
    logger = logging.getLogger()
    for _ in list(logger.handlers):
        logger.removeHandler(_)
    logger.setLevel(logging.NOTSET)

    stderr_handler = logging.StreamHandler()
    file_handler = logging.FileHandler(filename=logfile, encoding='UTF-8', mode='w')

    handlers = [stderr_handler, file_handler]
    if capture is not None:
        capture_handler = _CaptureHandler(capture)
        handlers.append(capture_handler)
    else:
        capture_handler = None

    for handler in handlers:
        logger.addHandler(handler)

    formatter = logging.Formatter(
        fmt=_LOG_FORMAT,
        style='%',
        datefmt=_LOG_DATEFMT,
    )

    def _config_handler(h: logging.Handler, name: str, level: int):
        h.set_name(name)
        h.setFormatter(formatter)
        h.setLevel(level)

    _config_handler(stderr_handler, 'stderr', logging.ERROR)
    _config_handler(file_handler, 'file', logging.INFO)
    if capture_handler is not None:
        _config_handler(capture_handler, 'capture', logging.INFO)


# ---------------------------------------------------------------------------
# Crawl / gather / download operations
# ---------------------------------------------------------------------------


def crawl(
    cookies_file,
    slug,
    outdir,
    is_spec,
    include_quiz=False,
    *,
    on_add=None,
    on_done=None,
    on_retry=None,
    cancel_event=None,
):
    file_pkl = file_pkl_crawl(outdir, slug)
    if os.path.exists(file_pkl):
        with open(file_pkl, 'rb') as ifs:
            return pickle.load(ifs)

    with requests.Session() as sess:
        login(sess, cookies_file=cookies_file)

        # Check whether the specialization/course exists

        if is_spec:
            resp = sess.get(URL_SPEC(slug), timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            if 'elements' not in resp.json():
                raise SpecNotExistException(slug)
        else:
            resp = sess.get(URL_COURSE_1(slug), timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            if 'elements' not in resp.json():
                raise CourseNotExistException(slug)

        # Check whether the cookies_file expires

        course = Course(slug=COURSE_0)
        resp = sess.get(URL_COURSE_1(course['slug']), timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        d = resp.json()
        course['id'] = d['elements'][0]['id']

        resp = sess.get(URL_COURSE_REFERENCES(course['id']), timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        d = resp.json()
        if d.get('errorCode') == 'Not Authorized':
            raise CookiesExpiredException()
        assert 'errorCode' not in d

    with TaskScheduler(cancel_event=cancel_event) as ts, requests.Session() as sess:
        ts.start(
            n_worker=1,
            hook_add=on_add,
            hook_done=on_done,
            hook_retry=on_retry,
        )
        crawler = Crawler(
            ts=ts,
            sess=sess,
            cookies_file=cookies_file,
            include_quiz=include_quiz,
        )
        soc = crawler.crawl(slug=slug, is_spec=is_spec)
        if cancel_event is not None and cancel_event.is_set():
            raise JobCancelled()

    with open(file_pkl, 'wb') as ofs:
        pickle.dump(soc, ofs)

    file_json = change_ext(file_pkl, 'json')
    with open(file_json, 'w', encoding='UTF-8') as ofs:
        ofs.write(soc.to_json())

    return soc


def gather_dl_tasks(outdir, soc, subtitle_langs=None, force=False):
    return DLTaskGatherer(
        soc=soc, outdir=outdir, subtitle_langs=subtitle_langs, force=force
    ).gather()


def download(
    dl_tasks,
    *,
    on_done=None,
    on_retry=None,
    cancel_event=None,
):
    if len(dl_tasks) == 0:
        return []

    with TaskScheduler(cancel_event=cancel_event) as ts:
        ts.start(n_worker=1, hook_done=on_done, hook_retry=on_retry)
        return DownloaderBuiltin(
            dl_tasks=dl_tasks, ts=ts, cancel_event=cancel_event
        ).download()


# ---------------------------------------------------------------------------
# Job controller
# ---------------------------------------------------------------------------


class JobController:
    """Runs a download job in a background thread and exposes snapshots/events."""

    def __init__(self, *, log_ring_size=500):
        self._lock = threading.RLock()
        self._listeners = []

        self._state = 'idle'
        self._phase = None
        self._crawl_total = 0
        self._crawl_done = 0
        self._download_total = 0
        self._download_done = 0
        self._current_activity = ''
        self._logs = deque(maxlen=log_ring_size)
        self._error = None
        self._summary = None
        self._started_at = None
        self._finished_at = None

        self._cancel_event = threading.Event()
        self._thread = None

    def add_listener(self, listener):
        with self._lock:
            self._listeners.append(listener)

    def remove_listener(self, listener):
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def _emit(self, event):
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(event)
            except Exception:
                logging.exception('Job event listener failed')

    def _handle_log(self, line, record):
        with self._lock:
            self._logs.append(line)
            message = record.getMessage()
            if message.startswith('[.....] '):
                self._current_activity = message[len('[.....] ') :].strip()
                activity = self._current_activity
            else:
                activity = None
        self._emit(LogEvent(line))
        if activity is not None:
            self._emit(ActivityEvent(activity))

    def _on_crawl_add(self):
        with self._lock:
            self._crawl_total += 1
            total, done = self._crawl_total, self._crawl_done
        self._emit(CrawlProgressEvent(total=total, done=done))

    def _on_crawl_done(self):
        with self._lock:
            self._crawl_done += 1
            total, done = self._crawl_total, self._crawl_done
        self._emit(CrawlProgressEvent(total=total, done=done))

    def _on_download_done(self):
        with self._lock:
            self._download_done += 1
            total, done = self._download_total, self._download_done
        self._emit(DownloadProgressEvent(total=total, done=done))

    def _on_retry(self):
        self._emit(RetryEvent())

    def start(self, config: JobConfig):
        with self._lock:
            if self._state == 'running':
                raise RuntimeError('A job is already running')
            self._state = 'running'
            self._phase = 'crawling'
            self._crawl_total = 0
            self._crawl_done = 0
            self._download_total = 0
            self._download_done = 0
            self._current_activity = ''
            self._logs.clear()
            self._error = None
            self._summary = None
            self._started_at = time.monotonic()
            self._finished_at = None
            self._cancel_event.clear()

            thread = threading.Thread(
                target=self._run, args=(config,), daemon=True, name='dl-coursera-job'
            )
            self._thread = thread
        thread.start()

    def cancel(self):
        self._cancel_event.set()

    def wait(self, timeout=None):
        thread = self._thread
        if thread is not None:
            thread.join(timeout)

    @property
    def is_running(self):
        with self._lock:
            return self._state == 'running'

    def snapshot(self) -> JobSnapshot:
        with self._lock:
            now = time.monotonic()
            if self._started_at is None:
                elapsed = 0.0
            elif self._finished_at is not None:
                elapsed = self._finished_at - self._started_at
            else:
                elapsed = now - self._started_at
            return JobSnapshot(
                state=self._state,
                phase=self._phase,
                crawl_total=self._crawl_total,
                crawl_done=self._crawl_done,
                download_total=self._download_total,
                download_done=self._download_done,
                current_activity=self._current_activity,
                logs=list(self._logs),
                error=self._error,
                summary=self._summary,
                elapsed=elapsed,
            )

    def _set_phase(self, phase):
        with self._lock:
            self._phase = phase
        self._emit(PhaseEvent(phase))

    def _finish(self, state, *, summary=None, error=None):
        with self._lock:
            self._state = state
            self._finished_at = time.monotonic()
            self._summary = summary
            self._error = error
        self._emit(FinishedEvent(state=state, summary=summary, error=error))

    def _run(self, config: JobConfig):
        language = normalize_ui_language(getattr(config, 'language', 'en')) or 'en'
        try:
            os.makedirs(cache_dir(config.outdir, config.slug), exist_ok=True)
            configure_logger(
                file_log(config.outdir, config.slug), capture=self._handle_log
            )
            refresh_cache(
                config.outdir,
                config.slug,
                {'quiz': config.include_quiz, 'spec': config.is_spec},
            )

            if self._cancel_event.is_set():
                raise JobCancelled()

            self._set_phase('crawling')
            soc = crawl(
                config.cookies_file,
                config.slug,
                config.outdir,
                config.is_spec,
                config.include_quiz,
                on_add=self._on_crawl_add,
                on_done=self._on_crawl_done,
                on_retry=self._on_retry,
                cancel_event=self._cancel_event,
            )

            if self._cancel_event.is_set():
                raise JobCancelled()

            dl_tasks = gather_dl_tasks(
                config.outdir,
                soc,
                config.subtitle_langs,
                config.force,
            )

            with self._lock:
                self._download_total = len(dl_tasks)
                self._download_done = 0
                total = self._download_total
            self._set_phase('downloading')
            if total > 0:
                self._emit(DownloadProgressEvent(total=total, done=0))

            failures = download(
                dl_tasks,
                on_done=self._on_download_done,
                on_retry=self._on_retry,
                cancel_event=self._cancel_event,
            )

            elapsed = time.monotonic() - self._started_at
            summary = JobSummary(
                output_dir=os.path.abspath(config.outdir),
                total_downloads=len(dl_tasks),
                completed_downloads=len(dl_tasks) - len(failures),
                failures=failures,
                elapsed=elapsed,
            )

            if self._cancel_event.is_set():
                self._finish('cancelled', summary=summary)
            elif failures:
                error = UserError(
                    translate(language, 'errors.failed.title'),
                    translate(
                        language,
                        'errors.download_detail',
                        count=len(failures),
                    ),
                    translate(language, 'errors.download_hint'),
                )
                self._finish('failed', summary=summary, error=error)
            else:
                self._finish('done', summary=summary)

        except JobCancelled:
            elapsed = time.monotonic() - self._started_at
            self._finish(
                'cancelled',
                summary=JobSummary(
                    output_dir=os.path.abspath(config.outdir), elapsed=elapsed
                ),
            )
        except (DlCourseraException, requests.RequestException) as exc:
            logging.error(str(exc))
            self._finish('failed', error=error_hint(exc, language))
        except Exception as exc:
            logging.exception('Unexpected error during job')
            self._finish('failed', error=error_hint(exc, language))
