import http.client
import io
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

class ClinicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.make_server()
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, path, data=None, **headers):
        c = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        body = json.dumps(data).encode() if data is not None else None
        base = {'X-Shamor-Token': app.TOKEN, 'Origin': 'http://' + self.server.address_text}
        base.update(headers)
        c.request('POST' if data is not None else 'GET', path, body, base)
        response = c.getresponse()
        result = (response.status, response.read(), dict(response.getheaders()))
        c.close()
        return result

    def test_preserves_negation_numbers_and_unknowns(self):
        text = 'נושא: לא הוחלט לשתף את הקובץ. משימות: המועד לא סוכם; אין לנחש תאריך.'
        result = app.organize(text)
        self.assertEqual(result, [{'title':'נושא','text':'לא הוחלט לשתף את הקובץ.'},{'title':'משימות','text':'המועד לא סוכם; אין לנחש תאריך.'}])
    def test_unstructured_text_not_summarized_or_lost(self):
        text = 'אין אישור. העלות 2.5 שקלים. הבירור לא הושלם.'
        self.assertEqual(app.organize(text)[0]['text'], text)
    def test_preserves_prefix_and_repeated_sections(self):
        self.assertEqual(len(app.organize('פתיחה אישית. החלטות: אושרה. החלטות: החלטה נוספת.')), 3)
    def test_empty_rejected(self):
        self.assertEqual(self.request('/api/organize', {'text':' '})[0], 400)
    def test_missing_token_rejected(self):
        self.assertEqual(self.request('/api/status', **{'X-Shamor-Token':''})[0], 401)
    def test_foreign_origin_rejected(self):
        self.assertEqual(self.request('/api/organize', {'text':'x'}, Origin='https://foreign.example')[0], 403)
    def test_rebinding_host_rejected(self):
        self.assertEqual(self.request('/', Host='foreign.example')[0], 403)
    def test_success_and_no_store(self):
        status, data, headers = self.request('/api/organize', {'text':'ללא תלונות.'})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)['sections'][0]['text'], 'ללא תלונות.')
        self.assertEqual(headers['Cache-Control'], 'no-store')
    def test_missing_model_fails_closed(self):
        with patch.object(app, 'MODEL', Path('/definitely-missing-clinic-model')):
            with self.assertRaises(ValueError):
                app.transcribe(b'not audio')
    def test_oversized_body_rejected_before_read(self):
        self.assertEqual(self.request('/api/organize', {}, **{'Content-Length':'999999'})[0], 413)
    def test_busy_rejected(self):
        with app.LOCK:
            self.assertEqual(self.request('/api/organize', {'text':'x'})[0],409)
    def test_no_path_traversal(self):
        self.assertEqual(self.request('/../app.py')[0],404)

if __name__ == '__main__':
    unittest.main()
