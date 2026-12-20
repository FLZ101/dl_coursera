import base64
import json
import os
import re
import tempfile
import unittest
import urllib.error
import urllib.request

from dl_coursera.app import JobConfig, JobController
from dl_coursera.gui_server import GuiServer
from dl_coursera.ui.prefs import PrefsStore


class FakeController(JobController):
    def __init__(self):
        super().__init__()
        self.started = []
        self.cancel_called = False

    def start(self, config):
        self.started.append(config)

    def cancel(self):
        self.cancel_called = True
        super().cancel()

    @property
    def is_running(self):
        return False


class GuiServerTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.prefs = PrefsStore(path=os.path.join(self.tmp.name, 'prefs.json'))
        self.controller = FakeController()
        self.server = GuiServer(port=0, controller=self.controller, prefs=self.prefs)
        self.server.start_in_thread()
        self.addCleanup(self.server.shutdown)
        self.base = self.server.url

    def _url(self, path):
        return self.base.rstrip('/') + path

    def _request(self, path, *, method='GET', body=None, token=True):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode('UTF-8')
            headers['Content-Type'] = 'application/json'
        if token:
            headers['X-API-Token'] = self.server.token
        req = urllib.request.Request(
            self._url(path), data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read()

    def _json(self, path, **kwargs):
        status, headers, raw = self._request(path, **kwargs)
        return status, json.loads(raw.decode('UTF-8'))

    def test_index_and_token_injected(self):
        status, headers, raw = self._request('/')
        html = raw.decode('UTF-8')
        self.assertEqual(status, 200)
        self.assertIn(self.server.token, html)
        self.assertNotIn('__API_TOKEN__', html)
        self.assertIn('Content-Security-Policy', headers)

    def test_static_assets_and_bundled_refs(self):
        status, headers, raw = self._request('/')
        self.assertEqual(status, 200)
        html = raw.decode('UTF-8')
        refs = re.findall(r'(?:src|href)="/static/([^"]+)"', html)
        self.assertTrue(refs)
        for ref in refs:
            status, headers, asset = self._request('/static/' + ref)
            self.assertEqual(status, 200, ref)
            self.assertTrue(asset, ref)

        for ref in refs:
            status, _, asset = self._request('/static/' + ref)
            text = asset.decode('UTF-8', errors='ignore')
            self.assertNotIn('http://', text)
            self.assertNotIn('https://', text)

    def test_missing_asset_and_path_traversal(self):
        status, _, _ = self._request('/static/nope.js')
        self.assertEqual(status, 404)

        status, _, _ = self._request('/static/%2e%2e/app.py')
        self.assertEqual(status, 404)

    def test_api_requires_token(self):
        status, _ = self._json('/api/status', token=False)
        self.assertEqual(status, 403)

        req = urllib.request.Request(
            self._url('/api/status'), headers={'X-API-Token': 'wrong'}
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 403)

    def test_prefs_includes_messages_and_defaults(self):
        status, data = self._json('/api/prefs')
        self.assertEqual(status, 200)
        self.assertTrue(data['ok'])
        self.assertTrue(data['defaults']['outdir'])
        self.assertIn('quiz_warning', data['messages'])
        self.assertTrue(data['languages'])
        codes = {language['code'] for language in data['languages']}
        self.assertIn('en', codes)
        self.assertIn('zh-CN', codes)
        self.assertEqual(data['i18n']['language'], 'en')
        self.assertEqual(
            [item['code'] for item in data['i18n']['languages']],
            ['en', 'zh-CN'],
        )
        self.assertIn('quiz_warning', data['i18n']['strings'])

    def test_prefs_chinese_translation(self):
        status, data = self._json('/api/prefs?lang=zh-CN')
        self.assertEqual(status, 200)
        self.assertEqual(data['i18n']['language'], 'zh-CN')
        self.assertIn('测验', data['i18n']['strings']['quiz_warning'])
        self.assertIn('测验', data['messages']['quiz_warning'])
        self.assertEqual(data['i18n']['strings']['language.zh-CN'], '中文（简体）')

    def test_start_validation_errors_in_chinese(self):
        status, data = self._json(
            '/api/start',
            method='POST',
            body={'slug': '', 'outdir': '.', 'lang': 'zh-CN'},
        )
        self.assertEqual(status, 400)
        self.assertFalse(data['ok'])
        self.assertEqual(data['errors']['cookies_file'], '请选择 Cookies 文件')
        self.assertEqual(data['errors']['slug'], '请输入课程或专项课程 slug')
        self.assertEqual(self.controller.started, [])

    def test_status_returns_view_state(self):
        status, data = self._json('/api/status')
        self.assertEqual(status, 200)
        self.assertEqual(data['view']['state'], 'idle')
        self.assertTrue(data['view']['can_start'])
        self.assertFalse(data['view']['can_cancel'])

    def test_start_validation_errors(self):
        status, data = self._json(
            '/api/start', method='POST', body={'slug': '', 'outdir': '.'}
        )
        self.assertEqual(status, 400)
        self.assertFalse(data['ok'])
        self.assertIn('cookies_file', data['errors'])
        self.assertIn('slug', data['errors'])
        self.assertEqual(self.controller.started, [])

    def test_start_with_cookies_path_and_prefs_saved(self):
        cookies = os.path.join(self.tmp.name, 'cookies.txt')
        with open(cookies, 'w', encoding='UTF-8') as ofs:
            ofs.write('# Netscape HTTP Cookie File\n')
        outdir = os.path.join(self.tmp.name, 'out')
        body = {
            'cookies_file': cookies,
            'slug': 'learning-how-to-learn',
            'outdir': outdir,
            'is_spec': False,
            'include_quiz': True,
            'subtitle_langs_text': 'English, Chinese (Simplified)',
            'force': True,
        }
        status, data = self._json('/api/start', method='POST', body=body)
        self.assertEqual(status, 200)
        self.assertTrue(data['ok'])
        self.assertEqual(len(self.controller.started), 1)
        config = self.controller.started[0]
        self.assertIsInstance(config, JobConfig)
        self.assertEqual(config.slug, 'learning-how-to-learn')
        self.assertEqual(config.subtitle_langs, ['en', 'zh-CN'])
        self.assertTrue(config.include_quiz)
        self.assertTrue(config.force)

        prefs = self.prefs.load()
        self.assertEqual(prefs['slug'], 'learning-how-to-learn')
        self.assertEqual(prefs['subtitle_langs'], ['en', 'zh-CN'])
        self.assertEqual(prefs['outdir'], outdir)
        self.assertFalse(prefs['is_spec'])
        self.assertNotIn('cookies_file', prefs)

    def test_start_with_uploaded_cookies_and_cleanup(self):
        cookie_data = (
            b'# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tFALSE\t0\tA\tB\n'
        )
        body = {
            'cookies_file': '',
            'cookies_content_base64': base64.b64encode(cookie_data).decode('ascii'),
            'cookies_filename': 'cookies.txt',
            'slug': 'learning-how-to-learn',
            'outdir': self.tmp.name,
            'is_spec': False,
            'include_quiz': False,
            'subtitle_langs_text': '',
            'force': False,
        }
        status, data = self._json('/api/start', method='POST', body=body)
        self.assertEqual(status, 200)
        config = self.controller.started[0]
        temp_path = config.cookies_file
        self.assertTrue(os.path.exists(temp_path))
        with open(temp_path, 'rb') as ifs:
            self.assertEqual(ifs.read(), cookie_data)

        self.controller._finish('done')
        self.assertFalse(os.path.exists(temp_path))

    def test_start_rejects_bad_upload(self):
        body = {
            'cookies_content_base64': 'not base64!',
            'slug': 'x',
            'outdir': self.tmp.name,
        }
        status, data = self._json('/api/start', method='POST', body=body)
        self.assertEqual(status, 400)
        self.assertIn('cookies_file', data['errors'])

    def test_cancel(self):
        status, data = self._json('/api/cancel', method='POST', body={})
        self.assertEqual(status, 200)
        self.assertTrue(self.controller.cancel_called)

    def test_open_folder_without_output(self):
        status, data = self._json('/api/open-folder', method='POST', body={})
        self.assertEqual(status, 400)
        self.assertFalse(data['ok'])


if __name__ == '__main__':
    unittest.main()
