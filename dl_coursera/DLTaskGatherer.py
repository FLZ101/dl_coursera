import os
import zipfile
import io
import logging
import re

from .lib.ExploringTree import ExploringTree

from .languages import normalize_subtitle_key
from .markup import render_supplement

from .resource import load_resource
from .define import *

_WINDOWS_RESERVED_NAMES = {
    'CON',
    'PRN',
    'AUX',
    'NUL',
    *(f'COM{i}' for i in range(1, 10)),
    *(f'LPT{i}' for i in range(1, 10)),
}


def _sanitize_filename(s, *, max_length=200):
    s = re.sub(r'[\x00-\x1f\x7f<>:"/\\|?*]', '_', s)
    s = s.rstrip('. ')
    if not s:
        s = '_'

    if len(s) > max_length:
        root, dot, ext = s.rpartition('.')
        if dot and root and 0 < len(ext) <= 16:
            keep = max(1, max_length - len(ext) - 1)
            s = root[:keep] + '.' + ext
        else:
            s = s[:max_length]
        s = s.rstrip('. ') or '_'

    if s.split('.', 1)[0].upper() in _WINDOWS_RESERVED_NAMES:
        s = '_' + s

    return s


def _shorten_slug(x):
    if len(x['slug']) > 40:
        x['slug'] = x['slug'][:40]


def _normalize_subtitle_lang(lang):
    return normalize_subtitle_key(lang)


class DLTaskGatherer:
    def __init__(self, *, soc, outdir, subtitle_langs=None, force=False):
        # "soc" means "spec or course"
        assert soc['type'] in ['Spec', 'Course']

        self._soc = soc
        self._outdir = outdir
        self._subtitle_langs = subtitle_langs
        self._force = force
        self._seen_subtitle_langs = set()

        self._et = ExploringTree()
        self._resource_node = self._et.see('%s/resource' % self._soc['slug'])

        self._dl_tasks = []
        self._file_tasks = []
        self._playlist_entries = []

    def gather(self):
        (self._gather_spec if self._soc['type'] == 'Spec' else self._gather_course)(
            self._soc
        )

        _dir = self._path(self._resource_node.abspath()[1:])
        if not os.path.exists(_dir):
            with zipfile.ZipFile(io.BytesIO(load_resource('bundle.zip'))) as zf:
                zf.extractall(_dir)
            logging.info('new directory tree: %s' % _dir)

        for _ in self._file_tasks:
            data = _['data']
            filename = _['filename']
            exists = os.path.exists(filename)
            if exists:
                with open(filename, 'rb') as ifs:
                    if ifs.read() == data:
                        continue
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            with open(filename, 'wb') as ofs:
                ofs.write(data)
            logging.info(
                '%s: %s' % ('updated file' if exists else 'new file', filename)
            )

        return self._dl_tasks

    def _resource_path(self):
        return self._et.relpathTo(self._resource_node)

    def _path(self, s):
        return os.path.abspath(os.path.join(self._outdir, s))

    def _add_dl_task(self, url, s):
        filename = self._path(s)
        if (
            not self._force
            and os.path.exists(filename)
            and os.path.getsize(filename) > 0
        ):
            return
        self._dl_tasks.append({'url': url, 'filename': filename})

    def _add_file_task(self, data, s):
        self._file_tasks.append({'data': data, 'filename': self._path(s)})

    def _down(self, s, i=None):
        if i is not None:
            s = '%02d@%s' % (i + 1, s)
        self._et.down(_sanitize_filename(s))

    def _see(self, s):
        return self._et.see(_sanitize_filename(s)).abspath()[1:]

    def _gather_spec(self, spec):
        with self._et:
            self._down(spec['slug'])

            for _i, course in enumerate(spec['courses']):
                self._gather_course(course, _i)

    def _gather_course(self, course, i=None):
        with self._et:
            self._down(course['slug'], i)

            self._playlist_entries = []
            self._seen_subtitle_langs = set()
            self._gather_course_references(course)

            for _i, module in enumerate(course['modules']):
                self._gather_module(module, _i)

            self._gather_playlist()

            if self._subtitle_langs:
                requested = {}
                for lang in self._subtitle_langs:
                    requested.setdefault(_normalize_subtitle_lang(lang), lang)
                missing = [
                    original
                    for key, original in requested.items()
                    if key not in self._seen_subtitle_langs
                ]
                if missing:
                    available = ', '.join(sorted(self._seen_subtitle_langs))
                    logging.warning(
                        'Requested subtitle language(s) not available for %s: %s. '
                        'Available: %s'
                        % (
                            course['slug'],
                            ', '.join(missing),
                            available or '(none)',
                        )
                    )

    def _gather_course_references(self, course):
        with self._et:
            self._down('references')

            refid2node = {}
            for i, ref in enumerate(course['references']):
                item = ref['item']
                if item['type'] == 'CML':
                    refid2node[ref['id']] = self._et.see(
                        '%02d@%s.html' % (i + 1, ref['slug'])
                    )

            def fn_a(a):
                _refid = a.get('refid')
                if not _refid:
                    return

                _node = refid2node.get(_refid)
                if not _node:
                    logging.warning(
                        '[fn_a] unknown _refid=%s\n%s'
                        % (_refid, {_1: _2.abspath() for _1, _2 in refid2node.items()})
                    )
                else:
                    a['href'] = self._et.relpathTo(_node)

            self._fn_a = fn_a

            for i, ref in enumerate(course['references']):
                item = ref['item']
                if item['type'] == 'CML':
                    self._gather_cml(item, i, ref)

    def _gather_module(self, module, i):
        _shorten_slug(module)

        with self._et:
            self._down(module['slug'], i)

            for _i, lesson in enumerate(module['lessons']):
                self._gather_lesson(lesson, _i)

    def _gather_lesson(self, lesson, i):
        _shorten_slug(lesson)

        with self._et:
            self._down(lesson['slug'], i)

            for _i, item in enumerate(lesson['items']):
                if item['type'] == 'Lecture':
                    self._gather_lecture(item, _i)
                elif item['type'] == 'Supplement':
                    self._gather_supplement(item, _i)
                elif item['type'] == 'Quiz':
                    self._gather_quiz(item, _i)

    def _gather_lecture(self, lecture, i):
        _shorten_slug(lecture)

        with self._et:
            self._down(lecture['slug'], i)

            for _i, video in enumerate(lecture['videos']):
                self._gather_video(video, _i, lecture['name'])

            for asset in lecture['assets']:
                self._gather_asset(asset)

    def _gather_video(self, video, i, title=None):
        video_node = self._et.see('%02d@.mp4' % (i + 1))
        self._add_dl_task(video['url_video'], video_node.abspath()[1:])
        self._playlist_entries.append((video_node, title))

        subtitles = video.get('subtitles')
        if not subtitles and video.get('url_subtitle') is not None:
            subtitles = {'en': video['url_subtitle']}

        selected = self._select_subtitles(subtitles or {})
        for lang, url in selected:
            if len(selected) == 1:
                filename = '%02d@.srt' % (i + 1)
            else:
                filename = '%02d@.%s.srt' % (i + 1, lang)
            self._add_dl_task(url, self._see(filename))

    def _gather_playlist(self):
        if not self._playlist_entries:
            return

        lines = ['#EXTM3U']
        for node, title in self._playlist_entries:
            if title:
                title = ' '.join(str(title).split())
                lines.append('#EXTINF:-1,%s' % title)
            lines.append(self._et.relpathTo(node))

        data = ('\n'.join(lines) + '\n').encode('UTF-8')
        self._add_file_task(data, self._see('playlist.m3u'))

    def _select_subtitles(self, subtitles):
        if not subtitles:
            return []

        for lang in subtitles:
            self._seen_subtitle_langs.add(_normalize_subtitle_lang(lang))

        if self._subtitle_langs is None:
            if len(subtitles) == 1:
                return list(subtitles.items())
            for lang in subtitles:
                key = _normalize_subtitle_lang(lang)
                if key == 'en' or key.startswith('en-'):
                    return [(lang, subtitles[lang])]
            return []

        available = {}
        for lang, url in subtitles.items():
            key = _normalize_subtitle_lang(lang)
            available.setdefault(key, (lang, url))

        selected = []
        seen = set()
        for lang in self._subtitle_langs:
            key = _normalize_subtitle_lang(lang)
            if key in available and key not in seen:
                selected.append(available[key])
                seen.add(key)

        return selected

    def _gather_supplement(self, supplement, i):
        _shorten_slug(supplement)

        with self._et:
            self._down(supplement['slug'], i)

            for _i, item in enumerate(supplement['items']):
                if item['type'] == 'CML':
                    self._gather_cml(item, _i, supplement)

    def _gather_quiz(self, quiz, i):
        self._gather_supplement(quiz, i)

    def _gather_cml(self, cml, i, supplement):
        import bs4

        html = cml['html']
        html = bs4.BeautifulSoup(html, 'html.parser')
        for a in html.find_all('a'):
            self._fn_a(a)
        html = str(html)

        data = render_supplement(
            content=html,
            resource_path=self._resource_path(),
            title='%s' % supplement['name'],
        ).encode('UTF-8')
        self._add_file_task(
            data, self._see('%02d@%s.html' % (i + 1, supplement['slug']))
        )

        for asset in cml['assets']:
            self._gather_asset(asset)

    def _gather_asset(self, asset):
        self._add_dl_task(asset['url'], self._see(_sanitize_filename(asset['name'])))
