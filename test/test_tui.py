import os
import tempfile
import unittest

from textual.widgets import SelectionList

from dl_coursera.app import JobController, JobSummary
from dl_coursera.tui import ConfirmScreen, TuiApp, HelpScreen
from dl_coursera.ui.prefs import PrefsStore


class FakeController(JobController):
    def __init__(self):
        super().__init__()
        self.started = []
        self.cancel_called = False

    def start(self, config):
        self.started.append(config)
        self._state = 'running'
        self._phase = 'crawling'

    def cancel(self):
        self.cancel_called = True
        super().cancel()

    @property
    def is_running(self):
        return self._state == 'running'


class TuiTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.prefs = PrefsStore(path=os.path.join(self.tmp.name, 'prefs.json'))
        self.controller = FakeController()
        self.app = TuiApp(controller=self.controller, prefs=self.prefs)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def _write_cookies(self):
        path = os.path.join(self.tmp.name, 'cookies.txt')
        with open(path, 'w', encoding='UTF-8') as ofs:
            ofs.write('# Netscape HTTP Cookie File\n')
        return path

    def _fill_valid_form(self):
        self.app.query_one('#cookies').value = self._write_cookies()
        self.app.query_one('#slug').value = 'learning-how-to-learn'
        self.app.query_one('#outdir').value = self.tmp.name
        subtitles = self.app.query_one('#subtitles-list', SelectionList)
        subtitles.select('en')
        subtitles.select('zh-CN')
        self.app.query_one('#mode').value = 'spec'

    async def test_validation_errors_on_empty_form(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await pilot.click('#start')
            await pilot.pause()
            errors = str(self.app.query_one('#form-errors').render())
            self.assertIn('Select a cookies file', errors)
            self.assertIn('Enter a course or specialization slug', errors)
            self.assertEqual(self.controller.started, [])

    async def test_start_job_saves_prefs_and_updates_controls(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            self._fill_valid_form()
            await pilot.click('#start')
            await pilot.pause()

            self.assertEqual(len(self.controller.started), 1)
            config = self.controller.started[0]
            self.assertEqual(config.slug, 'learning-how-to-learn')
            self.assertTrue(config.is_spec)
            self.assertEqual(config.subtitle_langs, ['en', 'zh-CN'])

            prefs = self.prefs.load()
            self.assertEqual(prefs['slug'], 'learning-how-to-learn')
            self.assertEqual(prefs['subtitle_langs'], ['en', 'zh-CN'])
            self.assertTrue(prefs['is_spec'])

            self.assertTrue(self.app.query_one('#cookies').disabled)
            self.assertTrue(self.app.query_one('#start').disabled)
            self.assertFalse(self.app.query_one('#cancel').disabled)

            self.controller._finish(
                'done',
                summary=JobSummary(
                    output_dir=self.tmp.name,
                    total_downloads=2,
                    completed_downloads=2,
                    elapsed=3.2,
                ),
            )
            await pilot.pause(0.4)
            self.assertTrue(self.app.query_one('#result-box').display)
            self.assertIn('Complete', str(self.app.query_one('#status-pill').render()))
            self.assertFalse(self.app.query_one('#start').disabled)

    async def test_custom_subtitle_names_are_resolved(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            self._fill_valid_form()
            self.app.query_one('#subtitles-list', SelectionList).deselect('en')
            self.app.query_one('#subtitles-list', SelectionList).deselect('zh-CN')
            self.app.query_one('#subtitles-custom').value = 'Swedish, Czech'
            await pilot.click('#start')
            await pilot.pause()
            config = self.controller.started[0]
            self.assertEqual(config.subtitle_langs, ['sv', 'cs'])

    async def test_cancel_button_sets_cancel_requested(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            self._fill_valid_form()
            await pilot.click('#start')
            await pilot.pause()
            await pilot.click('#cancel')
            await pilot.pause()
            self.assertTrue(self.controller.cancel_called)
            self.assertTrue(self.controller._cancel_event.is_set())

    async def test_quiz_warning_and_confirmation(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            self._fill_valid_form()
            self.app.query_one('#quiz').value = True
            await pilot.pause()
            warning = self.app.query_one('#quiz-warning')
            self.assertTrue(warning.display)

            await pilot.click('#start')
            await pilot.pause(0.4)
            self.assertIsInstance(self.app.screen, ConfirmScreen)
            self.assertEqual(self.controller.started, [])

            await pilot.click('#confirm-no')
            await pilot.pause()
            self.assertEqual(self.controller.started, [])

            await pilot.click('#start')
            await pilot.pause()
            await pilot.click('#confirm-yes')
            await pilot.pause()
            self.assertEqual(len(self.controller.started), 1)
            self.assertTrue(self.controller.started[0].include_quiz)

    async def test_help_screen_opens_and_closes(self):
        async with self.app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await pilot.press('f1')
            await pilot.pause(0.4)
            self.assertIsInstance(self.app.screen, HelpScreen)
            await pilot.press('escape')
            await pilot.pause()
            self.assertNotIsInstance(self.app.screen, HelpScreen)


if __name__ == '__main__':
    unittest.main()
