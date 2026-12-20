import base64
import hmac
import json
import logging
import os
import posixpath
import secrets
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from .app import FinishedEvent, JobController
from .languages import ui_languages
from .resource import load_resource
from .ui import messages
from .ui.i18n import (
    DEFAULT_UI_LANGUAGE,
    get_strings,
    language_from_accept_header,
    normalize_ui_language,
    ui_languages as ui_language_options,
)
from .ui.model import FormState, ViewState
from .ui.prefs import PrefsStore

MAX_BODY_SIZE = 4 * 1024 * 1024

_CONTENT_TYPES = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.svg': 'image/svg+xml',
    '.json': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.ico': 'image/x-icon',
    '.woff2': 'font/woff2',
}

_SECURITY_HEADERS = {
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer',
    'Content-Security-Policy': (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
}


def _asset_content_type(path):
    _, ext = posixpath.splitext(path)
    return _CONTENT_TYPES.get(ext, 'application/octet-stream')


def _safe_asset_path(relative):
    relative = unquote(relative)
    if not relative or relative.startswith('/') or '\\' in relative:
        return None
    norm = posixpath.normpath(relative)
    if norm in ('.', '..') or norm.startswith('../') or '/../' in ('/' + norm + '/'):
        return None
    allowed = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/')
    if any(ch not in allowed for ch in norm):
        return None
    return norm


class _GuiHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address, handler_cls, gui_server):
        self.gui_server = gui_server
        super().__init__(server_address, handler_cls)


class _RequestHandler(BaseHTTPRequestHandler):
    server_version = 'dl_coursera_gui'

    def log_message(self, fmt, *args):
        logging.debug('[gui] ' + fmt, *args)

    @property
    def gui(self):
        return self.server.gui_server

    def _send_bytes(self, status, data, content_type, extra_headers=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        for key, value in _SECURITY_HEADERS.items():
            self.send_header(key, value)
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def _send_json(self, status, payload):
        data = json.dumps(payload).encode('UTF-8')
        self._send_bytes(status, data, 'application/json; charset=utf-8')

    def _check_token(self):
        token = self.headers.get('X-API-Token', '')
        if not hmac.compare_digest(token, self.gui.token):
            self._send_json(403, {'ok': False, 'error': 'Forbidden'})
            return False
        return True

    def _read_json(self):
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        if length > MAX_BODY_SIZE:
            raise ValueError('Request body too large')
        raw = self.rfile.read(length)
        if not raw:
            return {}
        data = json.loads(raw.decode('UTF-8'))
        if not isinstance(data, dict):
            raise ValueError('JSON object expected')
        return data

    def _serve_static(self, relative):
        safe = _safe_asset_path(relative)
        if safe is None:
            self._send_json(404, {'ok': False, 'error': 'Not found'})
            return
        try:
            data = load_resource('gui/' + safe)
        except (OSError, FileNotFoundError, ValueError):
            data = None
        if data is None:
            self._send_json(404, {'ok': False, 'error': 'Not found'})
            return
        self._send_bytes(200, data, _asset_content_type(safe))

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == '/':
                data = load_resource('gui/index.html')
                if data is None:
                    self._send_json(500, {'ok': False, 'error': 'Missing UI asset'})
                    return
                data = data.replace(b'__API_TOKEN__', self.gui.token.encode('UTF-8'))
                self._send_bytes(200, data, 'text/html; charset=utf-8')
            elif path.startswith('/static/'):
                self._serve_static(path[len('/static/') :])
            elif path == '/api/status':
                if not self._check_token():
                    return
                snapshot = self.gui.controller.snapshot()
                view = ViewState.from_snapshot(snapshot)
                self._send_json(200, {'ok': True, 'view': view.to_dict()})
            elif path == '/api/prefs':
                if not self._check_token():
                    return
                query_lang = parse_qs(parsed.query).get('lang', [None])[0]
                lang = (
                    normalize_ui_language(query_lang)
                    or language_from_accept_header(self.headers.get('Accept-Language'))
                    or DEFAULT_UI_LANGUAGE
                )
                strings = get_strings(lang)
                self._send_json(
                    200,
                    {
                        'ok': True,
                        'prefs': self.gui.prefs.load(),
                        'defaults': {'outdir': messages.default_outdir()},
                        'languages': ui_languages(),
                        'i18n': {
                            'language': lang,
                            'languages': ui_language_options(),
                            'strings': strings,
                        },
                        'messages': {
                            'quiz_warning': strings['quiz_warning'],
                            'quiz_confirm': strings['quiz_confirm'],
                            'subtitles_help': strings['subtitles_help'],
                            'cookies_help': strings['cookies_help'],
                            'troubleshooting_url': strings['troubleshooting_url'],
                        },
                    },
                )
            else:
                self._send_json(404, {'ok': False, 'error': 'Not found'})
        except Exception:
            logging.exception('[gui] GET failed')
            try:
                self._send_json(500, {'ok': False, 'error': 'Internal server error'})
            except Exception:
                pass

    def do_POST(self):
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            if path == '/api/start':
                if not self._check_token():
                    return
                self._handle_start()
            elif path == '/api/cancel':
                if not self._check_token():
                    return
                self.gui.controller.cancel()
                self._send_json(200, {'ok': True})
            elif path == '/api/open-folder':
                if not self._check_token():
                    return
                self._handle_open_folder()
            elif path == '/api/shutdown':
                if not self._check_token():
                    return
                self._send_json(200, {'ok': True})
                threading.Thread(
                    target=self.gui.shutdown, daemon=True, name='gui-shutdown'
                ).start()
            else:
                self._send_json(404, {'ok': False, 'error': 'Not found'})
        except Exception:
            logging.exception('[gui] POST failed')
            try:
                self._send_json(500, {'ok': False, 'error': 'Internal server error'})
            except Exception:
                pass

    def _handle_start(self):
        gui = self.gui
        try:
            payload = self._read_json()
        except (ValueError, UnicodeDecodeError) as exc:
            self._send_json(400, {'ok': False, 'error': str(exc)})
            return

        temp_path = None
        cookies_b64 = payload.get('cookies_content_base64')
        cookies_file = str(payload.get('cookies_file') or '').strip()
        if cookies_b64:
            try:
                cookie_bytes = base64.b64decode(cookies_b64, validate=True)
            except Exception:
                self._send_json(
                    400,
                    {'ok': False, 'errors': {'cookies_file': 'Invalid cookie file'}},
                )
                return
            if not cookie_bytes or len(cookie_bytes) > MAX_BODY_SIZE:
                self._send_json(
                    400,
                    {'ok': False, 'errors': {'cookies_file': 'Invalid cookie file'}},
                )
                return
            fd, temp_path = tempfile.mkstemp(
                prefix='dl_coursera_cookies_', suffix='.txt'
            )
            try:
                with os.fdopen(fd, 'wb') as ofs:
                    ofs.write(cookie_bytes)
            except Exception:
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
                raise
            cookies_file = temp_path

        form = FormState(
            cookies_file=cookies_file,
            slug=str(payload.get('slug') or ''),
            outdir=str(payload.get('outdir') or ''),
            is_spec=bool(payload.get('is_spec', False)),
            include_quiz=bool(payload.get('include_quiz', False)),
            subtitle_langs_text=str(payload.get('subtitle_langs_text') or ''),
            force=bool(payload.get('force', False)),
        )
        lang = (
            normalize_ui_language(payload.get('lang'))
            or language_from_accept_header(self.headers.get('Accept-Language'))
            or DEFAULT_UI_LANGUAGE
        )
        config = form.to_config(lang)
        if config is None:
            if temp_path is not None:
                _remove_file(temp_path)
            self._send_json(400, {'ok': False, 'errors': form.errors})
            return

        with gui.lock:
            if gui.controller.is_running:
                if temp_path is not None:
                    _remove_file(temp_path)
                self._send_json(
                    409, {'ok': False, 'error': 'A download is already running'}
                )
                return
            if temp_path is not None:
                gui.register_temp_cookie(temp_path)
            try:
                gui.prefs.update(**form.to_prefs())
            except Exception:
                logging.exception('[gui] failed to save preferences')
            gui.controller.start(config)

        self._send_json(200, {'ok': True})

    def _handle_open_folder(self):
        path = self.gui.last_output_dir
        if not path or not os.path.isdir(path):
            self._send_json(400, {'ok': False, 'error': 'Output folder not available'})
            return
        try:
            if sys.platform == 'win32':
                os.startfile(path)  # noqa: S606
            elif sys.platform == 'darwin':
                subprocess.Popen(
                    ['open', path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                subprocess.Popen(
                    ['xdg-open', path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        except OSError as exc:
            self._send_json(400, {'ok': False, 'error': str(exc)})
            return
        self._send_json(200, {'ok': True})


def _remove_file(path):
    try:
        os.remove(path)
    except OSError:
        pass


class GuiServer:
    def __init__(
        self,
        *,
        host='127.0.0.1',
        port=0,
        controller=None,
        prefs=None,
    ):
        if host not in ('127.0.0.1', 'localhost', '::1'):
            raise ValueError('GUI server must bind to a loopback address')
        self.host = host
        self.controller = controller or JobController()
        self.prefs = prefs or PrefsStore()
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.RLock()
        self.last_output_dir = None
        self._temp_cookies = set()
        self._temp_lock = threading.Lock()
        self._thread = None

        self._httpd = _GuiHTTPServer((host, port), _RequestHandler, self)
        self.port = self._httpd.server_address[1]
        self.controller.add_listener(self._on_event)

    @property
    def url(self):
        host = '127.0.0.1' if self.host == 'localhost' else self.host
        if ':' in host:
            host = '[%s]' % host
        return 'http://%s:%d/' % (host, self.port)

    def register_temp_cookie(self, path):
        with self._temp_lock:
            self._temp_cookies.add(path)

    def cleanup_temp_cookies(self):
        with self._temp_lock:
            paths = list(self._temp_cookies)
            self._temp_cookies.clear()
        for path in paths:
            _remove_file(path)

    def _on_event(self, event):
        if isinstance(event, FinishedEvent):
            if event.summary is not None:
                self.last_output_dir = event.summary.output_dir
            self.cleanup_temp_cookies()

    def serve_forever(self):
        self._httpd.serve_forever(poll_interval=0.05)

    def start_in_thread(self):
        self._thread = threading.Thread(
            target=self.serve_forever, daemon=True, name='dl-coursera-gui'
        )
        self._thread.start()
        return self._thread

    def shutdown(self):
        try:
            self.controller.cancel()
            self._httpd.shutdown()
            self._httpd.server_close()
        finally:
            self.cleanup_temp_cookies()
            self.controller.remove_listener(self._on_event)

    def close(self):
        self.cleanup_temp_cookies()
        self.controller.remove_listener(self._on_event)
        try:
            self._httpd.server_close()
        except Exception:
            pass

    def __enter__(self):
        self.start_in_thread()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.shutdown()
