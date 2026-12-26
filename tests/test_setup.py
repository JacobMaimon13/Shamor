import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import model_setup
import paths


REQUIRED = ('model.bin', 'config.json', 'tokenizer.json')


def write_fake_model(directory, name='small', payload=b'old-model'):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for filename in REQUIRED:
        (directory / filename).write_bytes(payload if filename == 'model.bin' else b'{}')
    (directory / 'ready.json').write_text(json.dumps({'model': name}), encoding='utf-8')


def fake_download(model_name, destination, report_progress, cancel_event):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    if cancel_event.is_set():
        raise model_setup.SetupCancelled()
    write_fake_model(destination, model_name, payload=b'new-model')
    report_progress(model_setup.directory_size(destination), 32)


def interrupting_download(model_name, destination, report_progress, cancel_event):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'model.bin').write_bytes(b'partial')
    report_progress(7, None)
    raise RuntimeError('simulated interrupted download')


def fake_verify(model_path):
    if not paths.model_files_present(model_path):
        raise model_setup.SetupError('missing files')


class PathTests(unittest.TestCase):
    def test_prefers_shamor_home(self):
        env = {'SHAMOR_HOME': 'D:/data/shamor', 'CLINICLOCAL_HOME': 'D:/data/clinic'}
        self.assertEqual(paths.data_dir(env, home=Path('C:/Users/demo')), Path('D:/data/shamor'))

    def test_legacy_cliniclocal_home(self):
        env = {'CLINICLOCAL_HOME': 'D:/legacy'}
        self.assertEqual(paths.data_dir(env, home=Path('C:/Users/demo')), Path('D:/legacy'))

    def test_reuses_existing_cliniclocal_model(self):
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            write_fake_model(home / '.cliniclocal' / 'model', 'base')
            self.assertEqual(paths.data_dir({}, home=home), home / '.cliniclocal')

    def test_defaults_to_shamor_home(self):
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(paths.data_dir({}, home=home), home / '.shamor')


class SetupApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.make_server()
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.model = Path(self.temp.name) / 'model'
        self.original_model = app.MODEL
        app.MODEL = self.model
        self.download_patch = patch.object(model_setup, 'DOWNLOADER', fake_download)
        self.verify_patch = patch.object(model_setup, 'VERIFIER', fake_verify)
        self.download_patch.start()
        self.verify_patch.start()
        model_setup.reset_for_tests()

    def tearDown(self):
        model_setup.reset_for_tests()
        self.download_patch.stop()
        self.verify_patch.stop()
        app.MODEL = self.original_model
        self.temp.cleanup()

    def request(self, path, data=None, method=None, **headers):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        body = None
        if data is not None:
            body = data if isinstance(data, (bytes, bytearray)) else json.dumps(data).encode()
        verb = method or ('POST' if data is not None else 'GET')
        base = {'X-Shamor-Token': app.TOKEN, 'Origin': 'http://' + self.server.address_text}
        base.update(headers)
        connection.request(verb, path, body, base)
        response = connection.getresponse()
        result = (response.status, response.read(), dict(response.getheaders()))
        connection.close()
        return result

    def wait_for_setup(self, wanted, timeout=3):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            status, body, _ = self.request('/api/status')
            self.assertEqual(status, 200)
            last = json.loads(body)
            if last['setup']['state'] == wanted:
                return last
            time.sleep(0.05)
        self.fail('setup state %s not reached: %s' % (wanted, last))

    def test_status_reports_missing_model_without_ready_flag(self):
        status, body, _ = self.request('/api/status')
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertFalse(payload['ready'])
        self.assertEqual(payload['setup']['state'], 'not_installed')
        self.assertEqual([item['id'] for item in payload['setup']['models']], ['base', 'small', 'medium'])

    def test_unauthorized_install_rejected(self):
        self.assertEqual(self.request('/api/setup', {'model': 'small'}, **{'X-Shamor-Token': ''})[0], 403)
        self.assertEqual(self.request('/api/setup', {'model': 'small'}, Origin='https://foreign.example')[0], 403)
        self.assertFalse(self.model.exists())

    def test_rejects_arbitrary_model_url_and_path(self):
        self.assertEqual(self.request('/api/setup', {'model': 'large'})[0], 400)
        self.assertEqual(self.request('/api/setup', {'model': 'small', 'url': 'https://example.invalid/model'})[0], 400)
        self.assertEqual(self.request('/api/setup', {'model': 'small', 'path': 'C:/Windows'})[0], 400)
        self.assertFalse(paths.model_ready(self.model))

    def test_successful_install_activates_model(self):
        self.assertEqual(self.request('/api/setup', {'model': 'base'})[0], 202)
        payload = self.wait_for_setup('ready')
        self.assertTrue(payload['ready'])
        self.assertEqual(payload['setup']['installed_model'], 'base')
        self.assertEqual((self.model / 'model.bin').read_bytes(), b'new-model')
        self.assertFalse((Path(self.temp.name) / 'model.staging').exists())

    def test_failed_install_preserves_previous_model_and_allows_retry(self):
        write_fake_model(self.model, 'small', payload=b'keep-me')
        with patch.object(model_setup, 'DOWNLOADER', interrupting_download):
            self.assertEqual(self.request('/api/setup', {'model': 'medium'})[0], 202)
            payload = self.wait_for_setup('failed')
        self.assertTrue(payload['ready'])
        self.assertEqual(payload['setup']['state'], 'failed')
        self.assertEqual(payload['setup']['installed_model'], 'small')
        self.assertEqual((self.model / 'model.bin').read_bytes(), b'keep-me')
        self.assertFalse((Path(self.temp.name) / 'model.staging').exists())
        self.assertEqual(self.request('/api/setup', {'model': 'base'})[0], 202)
        payload = self.wait_for_setup('ready')
        self.assertEqual(payload['setup']['installed_model'], 'base')
        self.assertEqual((self.model / 'model.bin').read_bytes(), b'new-model')

    def test_cancel_preserves_previous_model(self):
        write_fake_model(self.model, 'small', payload=b'keep-me')
        started = threading.Event()

        def slow_download(model_name, destination, report_progress, cancel_event):
            Path(destination).mkdir(parents=True, exist_ok=True)
            (Path(destination) / 'model.bin').write_bytes(b'partial')
            report_progress(7, 100)
            started.set()
            while not cancel_event.is_set():
                time.sleep(0.02)
            raise model_setup.SetupCancelled()

        with patch.object(model_setup, 'DOWNLOADER', slow_download):
            self.assertEqual(self.request('/api/setup', {'model': 'medium'})[0], 202)
            self.assertTrue(started.wait(2))
            self.assertEqual(self.request('/api/setup/cancel', {})[0], 200)
            payload = self.wait_for_setup('failed')
        self.assertTrue(payload['ready'])
        self.assertEqual(payload['setup']['state'], 'failed')
        self.assertEqual((self.model / 'model.bin').read_bytes(), b'keep-me')
        self.assertIn('בוטלה', payload['setup']['error'])

    def test_manual_text_still_works_during_setup(self):
        started = threading.Event()

        def slow_download(model_name, destination, report_progress, cancel_event):
            Path(destination).mkdir(parents=True, exist_ok=True)
            started.set()
            while not cancel_event.is_set():
                time.sleep(0.02)
            raise model_setup.SetupCancelled()

        with patch.object(model_setup, 'DOWNLOADER', slow_download):
            self.assertEqual(self.request('/api/setup', {'model': 'small'})[0], 202)
            self.assertTrue(started.wait(2))
            status, body, _ = self.request('/api/organize', {'text': 'נושא: בדיקה ידנית.'})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['sections'][0]['text'], 'בדיקה ידנית.')
            self.assertEqual(self.request('/api/setup/cancel', {})[0], 200)
            self.wait_for_setup('failed')

    def test_recover_interrupted_activation_restores_previous_model(self):
        home = Path(self.temp.name)
        write_fake_model(home / 'model.previous', 'small', payload=b'keep-me')
        (home / 'model.staging').mkdir()
        (home / 'model.staging' / 'model.bin').write_bytes(b'partial')
        model_setup.recover_interrupted(self.model)
        self.assertTrue(paths.model_ready(self.model))
        self.assertEqual((self.model / 'model.bin').read_bytes(), b'keep-me')
        self.assertFalse((home / 'model.staging').exists())
        self.assertFalse((home / 'model.previous').exists())


if __name__ == '__main__':
    unittest.main()
