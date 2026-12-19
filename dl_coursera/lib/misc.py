import os
import tempfile

import dl_coursera


def format_dict(d):
    return ', '.join(['%s=%s' % (k, v) for k, v in d.items()])


def change_ext(filename, ext):
    return os.path.splitext(filename)[0] + ('' if ext == '' else '.' + ext)


def url_basename(url, *, _d={}):
    import re
    from urllib.parse import urlparse

    if _d.get('pat') is None:
        _d['pat'] = re.compile(r'([^/]*)$')

    match = _d['pat'].search(urlparse(url).path)
    return match.group(1)


class TmpFile:
    def __init__(self, suffix=None, prefix=None, dir=None):
        self._suffix = suffix
        self._prefix = prefix
        self._dir = dir

    def __enter__(self):
        fd, filename = tempfile.mkstemp(self._suffix, self._prefix, self._dir)
        os.close(fd)

        self._filename = filename
        return filename

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            os.remove(self._filename)
        except FileNotFoundError:
            pass


def parse_version(s: str):
    return [int(_) for _ in s.split('.')]


def get_latest_app_version():
    import requests

    resp = requests.get('https://pypi.org/pypi/dl-coursera/json', timeout=5)
    resp.raise_for_status()
    d = resp.json()

    versions = []
    for key in d['releases']:
        try:
            versions.append(parse_version(key))
        except ValueError:
            continue

    if not versions:
        raise ValueError('No valid releases found on PyPI')

    return max(versions)


def get_current_app_version():
    return parse_version(dl_coursera.app_version)
