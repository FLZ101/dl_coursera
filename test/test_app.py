import os
import tempfile
import threading
import unittest
from unittest import mock

from dl_coursera import app
from dl_coursera.app import (
    CookiesExpiredException,
    CourseNotExistException,
    CrawlFailedException,
    FieldError,
    FinishedEvent,
    JobConfig,
    JobController,
    JobSnapshot,
    JobSummary,
    PhaseEvent,
    SpecNotExistException,
    error_hint,
    parse_subtitles,
    validate_config,
)
from dl_coursera.Downloader import DownloadCancelled, DownloaderBuiltin
from dl_coursera.lib.TaskScheduler import TaskScheduler
from dl_coursera.ui.model import FormState, ViewState
from dl_coursera.ui.prefs import PrefsStore


class TestValidationAndModel(unittest.TestCase):
    def test_parse_subtitles(self):
        self.assertIsNone(parse_subtitles(''))
        self.assertIsNone(parse_subtitles('auto'))
        self.assertEqual(parse_subtitles('en,zh-CN'), ['en', 'zh-CN'])
        self.assertEqual(parse_subtitles('en, zh-CN'), ['en', 'zh-CN'])
        self.assertEqual(
            parse_subtitles('English, Chinese (Simplified)'), ['en', 'zh-CN']
        )
        self.assertEqual(parse_subtitles('Swedish; pt-br'), ['sv', 'pt-BR'])
        self.assertEqual(parse_subtitles('en, English'), ['en'])
        with self.assertRaises(ValueError):
            parse_subtitles('en, Klingon')

    def test_validate_config_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            cookies = os.path.join(tmp, 'cookies.txt')
            with open(cookies, 'w') as ofs:
                ofs.write('x')
            config = JobConfig(cookies_file=cookies, slug='course', outdir=tmp)
            self.assertEqual(validate_config(config), [])

            errors = validate_config(
                JobConfig(cookies_file='', slug='bad/slug', outdir='')
            )
            fields = {error.field for error in errors}
            self.assertEqual(fields, {'cookies_file', 'slug', 'outdir'})

            errors = validate_config(
                JobConfig(
                    cookies_file=cookies,
                    slug='course',
                    outdir=tmp,
                    subtitle_langs=['Klingon'],
                )
            )
            self.assertEqual([error.field for error in errors], ['subtitle_langs'])
            self.assertIn("Unknown subtitle language 'Klingon'", errors[0].message)

    def test_chinese_validation_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors = validate_config(
                JobConfig(cookies_file='', slug='', outdir=''),
                lang='zh-CN',
            )
            messages = {error.field: error.message for error in errors}
            self.assertEqual(messages['cookies_file'], '请选择 Cookies 文件')
            self.assertEqual(messages['slug'], '请输入课程或专项课程 slug')
            self.assertEqual(messages['outdir'], '请选择输出目录')

            form = FormState(
                cookies_file='',
                slug='',
                outdir=tmp,
                subtitle_langs_text='Klingon',
            )
            self.assertIsNone(form.to_config('zh-CN'))
            self.assertIn('未知字幕语言', form.errors['subtitle_langs'])

            hint = error_hint(CookiesExpiredException(), 'zh-CN')
            self.assertEqual(hint.title, 'Cookies 已过期')
            self.assertIn('Cookies', hint.detail)

    def test_form_state_to_config_and_prefs(self):
        with tempfile.TemporaryDirectory() as tmp:
            cookies = os.path.join(tmp, 'cookies.txt')
            with open(cookies, 'w') as ofs:
                ofs.write('x')
            form = FormState(
                cookies_file=cookies,
                slug='course',
                outdir=tmp,
                is_spec=True,
                include_quiz=True,
                subtitle_langs_text='en,zh-CN',
                force=True,
            )
            config = form.to_config()
            self.assertIsNotNone(config)
            self.assertTrue(config.is_spec)
            self.assertTrue(config.include_quiz)
            self.assertTrue(config.force)
            self.assertEqual(config.subtitle_langs, ['en', 'zh-CN'])
            self.assertTrue(form.show_quiz_warning)
            self.assertEqual(form.to_prefs()['subtitle_langs'], ['en', 'zh-CN'])

            bad = FormState(
                cookies_file='',
                slug='',
                outdir=tmp,
                subtitle_langs_text='en, Klingon',
            )
            self.assertIsNone(bad.to_config())
            self.assertIn('cookies_file', bad.errors)
            self.assertIn('slug', bad.errors)
            self.assertIn('subtitle_langs', bad.errors)

    def test_prefs_store_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'sub', 'prefs.json')
            prefs = PrefsStore(path=path)
            self.assertEqual(prefs.load(), {})
            prefs.update(slug='course', outdir=tmp, is_spec=True)
            self.assertTrue(os.path.exists(path))
            prefs2 = PrefsStore(path=path)
            self.assertEqual(prefs2.get('slug'), 'course')
            self.assertEqual(prefs2.get('outdir'), tmp)
            self.assertTrue(prefs2.get('is_spec'))

    def test_view_state_from_snapshot(self):
        snapshot = JobSnapshot(
            state='failed',
            phase='downloading',
            crawl_total=4,
            crawl_done=4,
            download_total=10,
            download_done=5,
            current_activity='task',
            logs=['line'],
            error=app.UserError('Download failed', 'detail', 'hint'),
            summary=JobSummary(
                output_dir='/tmp/out',
                total_downloads=10,
                completed_downloads=5,
                failures=[{'url': 'u', 'filename': '/tmp/f'}],
                elapsed=65.0,
            ),
            elapsed=65.0,
        )
        view = ViewState.from_snapshot(snapshot)
        self.assertEqual(view.state, 'failed')
        self.assertTrue(view.can_start)
        self.assertFalse(view.can_cancel)
        self.assertEqual(view.download_percent, 50)
        self.assertEqual(view.download_progress_text, '5 / 10 (50%)')
        self.assertEqual(view.elapsed_text, '01:05')
        self.assertEqual(view.error['title'], 'Download failed')
        self.assertEqual(view.summary['failed_downloads'][0]['filename'], '/tmp/f')
        data = view.to_dict()
        self.assertEqual(data['state'], 'failed')
        self.assertEqual(data['summary']['completed_downloads'], 5)


class TestErrorHint(unittest.TestCase):
    def test_mappings(self):
        self.assertEqual(error_hint(CookiesExpiredException()).title, 'Cookies expired')
        self.assertEqual(
            error_hint(SpecNotExistException('x')).title,
            'Specialization not found',
        )
        self.assertEqual(
            error_hint(CourseNotExistException('x')).title, 'Course not found'
        )
        self.assertEqual(
            error_hint(CrawlFailedException(2)).title, 'Crawling incomplete'
        )


class TestJobController(unittest.TestCase):
    def _run_with_mocks(self, *, crawl=None, gather=None, download=None):
        config = JobConfig(
            cookies_file='cookies.txt',
            slug='course',
            outdir='/tmp/out',
        )
        controller = JobController()
        events = []
        controller.add_listener(events.append)

        def _crawl(*args, **kwargs):
            if crawl is not None:
                return crawl(controller, *args, **kwargs)
            if kwargs.get('on_add'):
                kwargs['on_add']()
            if kwargs.get('on_done'):
                kwargs['on_done']()
            return {'type': 'Course'}

        def _gather(*args, **kwargs):
            if gather is not None:
                return gather(controller, *args, **kwargs)
            return [{'url': 'u1', 'filename': '/tmp/f1'}]

        def _download(dl_tasks, **kwargs):
            if download is not None:
                return download(controller, dl_tasks, **kwargs)
            if kwargs.get('on_done'):
                kwargs['on_done']()
            return []

        with (
            mock.patch.object(app, 'configure_logger'),
            mock.patch.object(app, 'refresh_cache'),
            mock.patch.object(app, 'crawl', side_effect=_crawl),
            mock.patch.object(app, 'gather_dl_tasks', side_effect=_gather),
            mock.patch.object(app, 'download', side_effect=_download),
            mock.patch.object(app.logging, 'error'),
            mock.patch.object(app.logging, 'exception'),
        ):
            controller.start(config)
            controller.wait(timeout=5)

        return controller.snapshot(), events

    def test_success(self):
        snapshot, events = self._run_with_mocks()
        self.assertEqual(snapshot.state, 'done')
        self.assertEqual(snapshot.crawl_total, 1)
        self.assertEqual(snapshot.crawl_done, 1)
        self.assertEqual(snapshot.download_total, 1)
        self.assertEqual(snapshot.download_done, 1)
        self.assertEqual(snapshot.summary.completed_downloads, 1)
        self.assertIsNotNone(snapshot.summary)
        phases = [event.phase for event in events if isinstance(event, PhaseEvent)]
        self.assertEqual(phases, ['crawling', 'downloading'])
        finished = [event for event in events if isinstance(event, FinishedEvent)]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0].state, 'done')

    def test_download_failures(self):
        def _download(controller, dl_tasks, **kwargs):
            return [{'url': 'u1', 'filename': '/tmp/f1'}]

        snapshot, _ = self._run_with_mocks(download=_download)
        self.assertEqual(snapshot.state, 'failed')
        self.assertEqual(snapshot.error.title, 'Download failed')
        self.assertEqual(len(snapshot.summary.failures), 1)
        self.assertEqual(snapshot.summary.completed_downloads, 0)

    def test_crawl_error(self):
        def _crawl(controller, *args, **kwargs):
            raise CookiesExpiredException()

        snapshot, _ = self._run_with_mocks(crawl=_crawl)
        self.assertEqual(snapshot.state, 'failed')
        self.assertEqual(snapshot.error.title, 'Cookies expired')
        self.assertIsNone(snapshot.summary)

    def test_cancel_during_crawl(self):
        def _crawl(controller, *args, **kwargs):
            controller.cancel()
            return {'type': 'Course'}

        snapshot, _ = self._run_with_mocks(crawl=_crawl)
        self.assertEqual(snapshot.state, 'cancelled')
        self.assertIsNone(snapshot.error)
        self.assertEqual(snapshot.summary.total_downloads, 0)


class _FakeSchedulerResponse:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass


class _CancelRaw:
    def __init__(self, cancel_event):
        self.cancel_event = cancel_event
        self.calls = 0

    def read(self, size):
        self.calls += 1
        if self.calls == 1:
            return b'data'
        self.cancel_event.set()
        return b'more'


class TestCancellation(unittest.TestCase):
    def test_scheduler_skips_tasks_when_cancelled(self):
        event = threading.Event()
        event.set()
        calls = []

        with TaskScheduler(retry_backoff=0, cancel_event=event) as ts:
            ts.start(n_worker=1)
            task = ts.register_task(ttl=1, func=lambda: calls.append(1))
            task()
            failures = ts.wait()
        self.assertEqual(calls, [])
        self.assertEqual(failures, [])

    def test_downloader_cleans_up_on_cancel(self):
        event = threading.Event()
        downloader = object.__new__(DownloaderBuiltin)
        downloader._cancel_event = event
        fake_response = _FakeSchedulerResponse(_CancelRaw(event))
        with tempfile.TemporaryDirectory() as tmp:
            filename = os.path.join(tmp, 'file.bin')
            with mock.patch(
                'dl_coursera.Downloader.requests.get',
                return_value=fake_response,
            ):
                with self.assertRaises(DownloadCancelled):
                    downloader._dl(url='https://example.com/f', filename=filename)
            self.assertFalse(os.path.exists(filename))
            self.assertFalse(os.path.exists(filename + '.part'))


if __name__ == '__main__':
    unittest.main()
