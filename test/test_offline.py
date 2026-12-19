import io
import json
import os
import tempfile
import unittest
from unittest import mock

import dl_coursera_run
from dl_coursera.DLTaskGatherer import (
    DLTaskGatherer,
    _sanitize_filename,
)
from dl_coursera.Downloader import DownloaderBuiltin
from dl_coursera.lib.TaskScheduler import TaskScheduler
from dl_coursera.lib.misc import TmpFile, url_basename
from dl_coursera.markup import CML, render_supplement


class TestSanitizeFilename(unittest.TestCase):
    def test_invalid_chars(self):
        result = _sanitize_filename('a<b>:"/\\|?*c')
        for ch in '<>:"/\\|?*':
            self.assertNotIn(ch, result)
        self.assertTrue(result.startswith('a'))
        self.assertTrue(result.endswith('c'))

    def test_control_chars_and_trailing(self):
        self.assertEqual(_sanitize_filename('name\x00\x1f... '), 'name__')

    def test_empty(self):
        self.assertEqual(_sanitize_filename('... '), '_')
        self.assertEqual(_sanitize_filename(''), '_')

    def test_reserved_names(self):
        self.assertEqual(_sanitize_filename('CON.txt'), '_CON.txt')
        self.assertEqual(_sanitize_filename('aux'), '_aux')
        self.assertEqual(_sanitize_filename('com1'), '_com1')

    def test_max_length_keeps_extension(self):
        result = _sanitize_filename('a' * 300 + '.txt')
        self.assertLessEqual(len(result), 200)
        self.assertTrue(result.endswith('.txt'))

        result = _sanitize_filename('a' * 300)
        self.assertEqual(len(result), 200)


class TestCML(unittest.TestCase):
    def test_basic_rendering(self):
        doc = (
            '<co-content>'
            '<heading level="2">Title</heading>'
            '<text>Hello $$x$$ world</text>'
            '<list bulletType="bullets"><li>one</li></list>'
            '</co-content>'
        )
        cml = CML(doc)
        assets, asset_ids, refids = cml.get_resources()
        self.assertEqual(assets, [])
        self.assertEqual(asset_ids, [])
        self.assertEqual(refids, [])

        html = cml.to_html(assets=assets)
        self.assertIn('<h2>Title</h2>', html)
        self.assertIn('<ul>', html)
        self.assertIn('<li>one</li>', html)
        self.assertNotIn('$$', html)
        self.assertIn('hasMath="true"', html)

    def test_img_asset(self):
        cml = CML('<co-content><img src="https://example.com/img.png"/></co-content>')
        assets, asset_ids, refids = cml.get_resources()
        self.assertEqual(len(assets), 1)
        self.assertEqual(assets[0]['name'], 'img.png')
        html = cml.to_html(assets=assets)
        self.assertIn('img.png', html)

    def test_render_supplement(self):
        html = render_supplement(
            content='<p>hi</p>', resource_path='resource', title='Title'
        )
        self.assertIn('<p>hi</p>', html)
        self.assertIn('Title', html)


class TestSubtitleSelection(unittest.TestCase):
    def test_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            soc = {'type': 'Course', 'slug': 'course'}
            gatherer = DLTaskGatherer(soc=soc, outdir=tmp)

            self.assertEqual(gatherer._select_subtitles({}), [])
            self.assertEqual(
                gatherer._select_subtitles({'fr': 'u1'}),
                [('fr', 'u1')],
            )
            self.assertEqual(
                gatherer._select_subtitles({'fr': 'u1', 'en': 'u2'}),
                [('en', 'u2')],
            )
            self.assertEqual(
                gatherer._select_subtitles({'fr': 'u1', 'de': 'u2'}),
                [],
            )

            gatherer = DLTaskGatherer(
                soc=soc, outdir=tmp, subtitle_langs=['zh-CN', 'en']
            )
            self.assertEqual(
                gatherer._select_subtitles({'zh_CN': 'u1', 'en': 'u2'}),
                [('zh_CN', 'u1'), ('en', 'u2')],
            )

            gatherer = DLTaskGatherer(
                soc=soc,
                outdir=tmp,
                subtitle_langs=['Chinese (Simplified)', 'English'],
            )
            self.assertEqual(
                gatherer._select_subtitles({'zh_CN': 'u1', 'en': 'u2'}),
                [('zh_CN', 'u1'), ('en', 'u2')],
            )

    def test_skip_existing_downloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            soc = {'type': 'Course', 'slug': 'course'}
            gatherer = DLTaskGatherer(soc=soc, outdir=tmp)
            filename = os.path.join(tmp, 'file.mp4')

            with open(filename, 'wb') as ofs:
                ofs.write(b'data')
            gatherer._add_dl_task('https://example.com/a', 'file.mp4')
            self.assertEqual(gatherer._dl_tasks, [])

            with open(filename, 'wb'):
                pass
            gatherer._add_dl_task('https://example.com/a', 'file.mp4')
            self.assertEqual(len(gatherer._dl_tasks), 1)

            gatherer = DLTaskGatherer(soc=soc, outdir=tmp, force=True)
            with open(filename, 'wb') as ofs:
                ofs.write(b'data')
            gatherer._add_dl_task('https://example.com/a', 'file.mp4')
            self.assertEqual(len(gatherer._dl_tasks), 1)


class TestCacheRefresh(unittest.TestCase):
    def test_invalidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            slug = 'course'
            cache_dir = dl_coursera_run._dir_cache(tmp, slug)
            os.makedirs(cache_dir)

            pkl = dl_coursera_run._file_pkl_crawl(tmp, slug)
            js = os.path.splitext(pkl)[0] + '.json'
            options_file = dl_coursera_run._file_json_options(tmp, slug)

            args = {'quiz': False, 'spec': False}
            for filename in [pkl, js]:
                with open(filename, 'w') as ofs:
                    ofs.write('x')

            dl_coursera_run._refresh_cache(tmp, slug, args)
            self.assertFalse(os.path.exists(pkl))
            self.assertFalse(os.path.exists(js))
            with open(options_file) as ifs:
                self.assertEqual(
                    json.load(ifs), dl_coursera_run._options_for_cache(args)
                )

            for filename in [pkl, js]:
                with open(filename, 'w') as ofs:
                    ofs.write('x')

            dl_coursera_run._refresh_cache(tmp, slug, args)
            self.assertTrue(os.path.exists(pkl))
            self.assertTrue(os.path.exists(js))

            dl_coursera_run._refresh_cache(tmp, slug, {'quiz': True, 'spec': False})
            self.assertFalse(os.path.exists(pkl))
            self.assertFalse(os.path.exists(js))


class TestTaskScheduler(unittest.TestCase):
    def test_retry_then_success(self):
        calls = []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError('fail')

        with TaskScheduler(retry_backoff=0) as ts:
            ts.start(n_worker=1)
            task = ts.register_task(ttl=3, func=flaky)
            task()
            failures = ts.wait()

        self.assertEqual(len(calls), 3)
        self.assertEqual(failures, [])

    def test_failure_reported(self):
        def always_fail():
            raise RuntimeError('fail')

        with TaskScheduler(retry_backoff=0) as ts:
            ts.start(n_worker=1)
            task = ts.register_task(ttl=2, func=always_fail)
            task()
            failures = ts.wait()

        self.assertEqual(len(failures), 1)
        self.assertTrue(failures[0][0].should_run() is False)


class _FakeResponse:
    def __init__(self, data=b'', error=None):
        self.raw = io.BytesIO(data)
        self._error = error

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        if self._error is not None:
            raise self._error


class TestDownloader(unittest.TestCase):
    def test_atomic_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            filename = os.path.join(tmp, 'sub', 'file.bin')
            with mock.patch(
                'dl_coursera.Downloader.requests.get',
                return_value=_FakeResponse(b'hello'),
            ):
                DownloaderBuiltin._dl(
                    None, url='https://example.com/f', filename=filename
                )

            self.assertFalse(os.path.exists(filename + '.part'))
            with open(filename, 'rb') as ifs:
                self.assertEqual(ifs.read(), b'hello')

    def test_failed_download_cleans_part(self):
        with tempfile.TemporaryDirectory() as tmp:
            filename = os.path.join(tmp, 'file.bin')
            with mock.patch(
                'dl_coursera.Downloader.requests.get',
                return_value=_FakeResponse(error=RuntimeError('boom')),
            ):
                with self.assertRaises(RuntimeError):
                    DownloaderBuiltin._dl(
                        None, url='https://example.com/f', filename=filename
                    )

            self.assertFalse(os.path.exists(filename))
            self.assertFalse(os.path.exists(filename + '.part'))


class TestMisc(unittest.TestCase):
    def test_tmpfile_removed(self):
        with TmpFile() as filename:
            self.assertTrue(os.path.exists(filename))
        self.assertFalse(os.path.exists(filename))

    def test_url_basename(self):
        self.assertEqual(url_basename('https://example.com/a/b.txt?x=1'), 'b.txt')


if __name__ == '__main__':
    unittest.main()
