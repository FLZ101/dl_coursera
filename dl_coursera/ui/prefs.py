import json
import os
import sys
import threading


def default_prefs_path():
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA') or os.path.expanduser('~\\AppData\\Roaming')
    elif sys.platform == 'darwin':
        base = os.path.expanduser('~/Library/Application Support')
    else:
        base = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    return os.path.join(base, 'dl_coursera', 'prefs.json')


class PrefsStore:
    """Small JSON-backed store for non-secret UI preferences."""

    def __init__(self, path=None):
        self._path = path or default_prefs_path()
        self._lock = threading.Lock()
        self._data = self._read()

    @property
    def path(self):
        return self._path

    def _read(self):
        try:
            with open(self._path, encoding='UTF-8') as ifs:
                data = json.load(ifs)
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
        return {}

    def load(self):
        with self._lock:
            return dict(self._data)

    def get(self, key, default=None):
        with self._lock:
            return self._data.get(key, default)

    def update(self, **values):
        with self._lock:
            self._data.update(values)
            self._write()

    def _write(self):
        directory = os.path.dirname(self._path)
        try:
            os.makedirs(directory, exist_ok=True)
            tmp_path = self._path + '.tmp'
            with open(tmp_path, 'w', encoding='UTF-8') as ofs:
                json.dump(self._data, ofs, indent=4)
            os.replace(tmp_path, self._path)
        except OSError:
            pass
