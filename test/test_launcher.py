import contextlib
import io
import unittest
from unittest import mock

import dl_coursera_run
import dl_coursera_gui


class TestLauncher(unittest.TestCase):
    def test_gui_dispatch(self):
        with mock.patch('dl_coursera_gui.main', return_value=0) as gui_main:
            result = dl_coursera_run.main(
                ['--gui', '--no-browser', '--port', '8123', '--host', 'localhost']
            )
        self.assertEqual(result, 0)
        gui_main.assert_called_once_with(
            ['--host', 'localhost', '--port', '8123', '--no-browser']
        )

    def test_tui_flag_requires_tty(self):
        with (
            mock.patch('sys.stdin.isatty', return_value=False),
            mock.patch('sys.stdout.isatty', return_value=False),
        ):
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as ctx:
                    dl_coursera_run.main(['--tui'])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn('interactive terminal', stderr.getvalue())

    def test_tui_flag_with_tty(self):
        with (
            mock.patch('sys.stdin.isatty', return_value=True),
            mock.patch('sys.stdout.isatty', return_value=True),
            mock.patch('dl_coursera.tui.main', return_value=0) as tui_main,
        ):
            result = dl_coursera_run.main(['--tui'])
        self.assertEqual(result, 0)
        tui_main.assert_called_once_with()

    def test_no_args_interactive_starts_tui(self):
        with (
            mock.patch('sys.stdin.isatty', return_value=True),
            mock.patch('sys.stdout.isatty', return_value=True),
            mock.patch('dl_coursera.tui.main', return_value=0) as tui_main,
        ):
            result = dl_coursera_run.main([])
        self.assertEqual(result, 0)
        tui_main.assert_called_once_with()

    def test_no_args_non_interactive_shows_help(self):
        with (
            mock.patch('sys.stdin.isatty', return_value=False),
            mock.patch('sys.stdout.isatty', return_value=False),
        ):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    dl_coursera_run.main([])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn('usage', stdout.getvalue().lower())

    def test_tui_rejects_download_arguments(self):
        with (
            mock.patch('sys.stdin.isatty', return_value=True),
            mock.patch('sys.stdout.isatty', return_value=True),
        ):
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    dl_coursera_run.main(['--tui', '--cookies', 'x', 'slug'])
        self.assertEqual(ctx.exception.code, 2)

    def test_gui_version(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as ctx:
                dl_coursera_gui.main(['--version'])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn('dl_coursera_gui', stdout.getvalue())


if __name__ == '__main__':
    unittest.main()
