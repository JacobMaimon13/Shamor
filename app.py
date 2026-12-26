"""Shamor: single-user, loopback-only dictation workbench."""
import argparse
import io
import json
import os
import re
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import model_setup
from paths import data_dir, model_ready as path_model_ready

ROOT = Path(__file__).resolve().parent
DATA = data_dir()
MODEL = DATA / 'model'
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
model_setup.ACTIVATE_LOCK = LOCK
ENGINE = None
ENGINE_MODEL = None
MAX_AUDIO = 64 * 1024 * 1024
MAX_SETUP = 2000
HEADINGS = ['נושא', 'רקע', 'רעיונות', 'נקודות חשובות', 'החלטות', 'משימות', 'שאלות פתוחות', 'המשך']

def organize(text):
    """Lossless partition of dictated text; never infer facts."""
    text = text.strip()
    if not text or len(text) > 50000:
        raise ValueError('יש להזין טקסט באורך של עד 50,000 תווים.')
    pattern = re.compile(r'(?<!\S)(' + '|'.join(map(re.escape, HEADINGS)) + r')\s*[:：]')
    matches = list(pattern.finditer(text))
    sections = []
    if not matches:
        return [{'title': 'סיכום ההכתבה', 'text': text}]
    prefix = text[:matches[0].start()].strip()
    if prefix:
        sections.append({'title': 'הכתבה כללית', 'text': prefix})
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        sections.append({'title': match.group(1), 'text': text[match.end():end].strip()})
    return sections

def model_ready():
    return path_model_ready(MODEL)

def reset_engine():
    global ENGINE, ENGINE_MODEL
    ENGINE = None
    ENGINE_MODEL = None

def transcribe(raw):
    global ENGINE, ENGINE_MODEL
    if not model_ready():
        raise ValueError('מודל התמלול אינו מותקן. התקינו מודל ממסך ההתקנה או הפעילו Setup.')
    # Do not permit implicit network/model downloads in the local runtime.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    os.environ['DO_NOT_TRACK'] = '1'
    from faster_whisper import WhisperModel
    model_path = str(MODEL)
    if ENGINE is None or ENGINE_MODEL != model_path:
        ENGINE = WhisperModel(model_path, device='cpu', compute_type='int8',
                              cpu_threads=min(os.cpu_count() or 2, 8), local_files_only=True)
        ENGINE_MODEL = model_path
    segments, info = ENGINE.transcribe(io.BytesIO(raw), language='he', beam_size=5,
                                      vad_filter=True, condition_on_previous_text=False)
    result = []
    for segment in segments:
        result.append({'start': round(segment.start, 2), 'end': round(segment.end, 2),
                       'text': segment.text.strip(),
                       'review': segment.avg_logprob < -0.8 or segment.no_speech_prob > 0.5})
    return {'text': '\n'.join(s['text'] for s in result), 'segments': result}

def status_payload():
    setup = model_setup.snapshot(MODEL)
    return {
        'ready': setup['ready'],
        'mode': 'CPU · INT8 · Offline',
        'setup': setup,
    }

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never write request bodies, tokens, transcripts or filenames to logs.

    def reply(self, status, value, mime='application/json; charset=utf-8'):
        body = json.dumps(value, ensure_ascii=False).encode() if isinstance(value, (dict, list)) else value
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src 'self' blob:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Permissions-Policy', 'microphone=(self)')
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        return self.headers.get('Host') == self.server.address_text

    def authenticated(self):
        return secrets.compare_digest(self.headers.get('X-Shamor-Token', ''), TOKEN)

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {'error': 'Host rejected'})
        if self.path == '/api/status':
            if not self.authenticated():
                return self.reply(401, {'error': 'Session token required'})
            return self.reply(200, status_payload())
        routes = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/i18n.js': ('i18n.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
        if self.path not in routes:
            return self.reply(404, {'error': 'Not found'})
        filename, mime = routes[self.path]
        self.reply(200, (ROOT / 'web' / filename).read_bytes(), mime)

    def read_body(self, limit):
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            self.reply(400, {'error': 'Invalid length'})
            return None
        if not 0 < size <= limit:
            self.reply(413, {'error': 'הקובץ גדול מדי או ריק. מגבלת ההקלטה היא 64 MB.'})
            return None
        self.connection.settimeout(60)
        raw = self.rfile.read(size)
        if len(raw) != size:
            self.reply(400, {'error': 'ההעלאה לא הושלמה.'})
            return None
        return raw

    def do_POST(self):
        if not self.allowed() or not self.authenticated() or self.headers.get('Origin') != 'http://' + self.server.address_text:
            return self.reply(403, {'error': 'גישה נדחתה. פתחו מחדש את החלון דרך קובץ ההפעלה.'})
        if self.path == '/api/setup':
            return self.start_setup()
        if self.path == '/api/setup/cancel':
            return self.cancel_setup()
        if self.path not in ['/api/transcribe', '/api/organize']:
            return self.reply(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            return self.reply(400, {'error': 'Invalid length'})
        limit = MAX_AUDIO if self.path == '/api/transcribe' else 200000
        if not 0 < size <= limit:
            return self.reply(413, {'error': 'הקובץ גדול מדי או ריק. מגבלת ההקלטה היא 64 MB.'})
        if self.path == '/api/transcribe' and model_setup.snapshot(MODEL)['state'] in ('downloading', 'verifying'):
            return self.reply(409, {'error': 'המודל עדיין בהתקנה. אפשר לערוך טקסט ידנית ולנסות לתמלל בסיום.'})
        if not LOCK.acquire(blocking=False):
            return self.reply(409, {'error': 'המערכת מעבדת בקשה אחרת. נסו שוב בסיום.'})
        try:
            self.connection.settimeout(60)
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError('ההעלאה לא הושלמה.')
            if self.path == '/api/transcribe':
                result = transcribe(raw)
            else:
                payload = json.loads(raw)
                if not isinstance(payload, dict) or not isinstance(payload.get('text'), str):
                    raise ValueError('פורמט טקסט לא תקין.')
                result = {'sections': organize(payload['text'])}
            self.reply(200, result)
        except (ValueError, json.JSONDecodeError):
            self.reply(400, {'error': 'לא ניתן לעבד את הקלט. ודאו שהמודל מותקן ושזה קובץ שמע תקין או טקסט לא ריק.'})
        except Exception:
            self.reply(500, {'error': 'העיבוד המקומי נכשל. ייתכן שחסר זיכרון או שקובץ השמע לא נתמך. נסו הקלטה קצרה יותר.'})
        finally:
            LOCK.release()

    def start_setup(self):
        raw = self.read_body(MAX_SETUP)
        if raw is None:
            return
        try:
            payload = json.loads(raw)
            model_name = model_setup.parse_install_request(payload)
        except (ValueError, json.JSONDecodeError, model_setup.SetupError) as exc:
            message = str(exc) if isinstance(exc, model_setup.SetupError) else 'פורמט בקשת ההתקנה אינו תקין.'
            return self.reply(400, {'error': message})
        if model_setup.snapshot(MODEL)['state'] in ('downloading', 'verifying'):
            return self.reply(409, {'error': 'התקנת מודל כבר רצה.'})
        if LOCK.locked():
            return self.reply(409, {'error': 'המערכת מעבדת בקשה אחרת. נסו שוב בסיום.'})

        def finished():
            reset_engine()

        try:
            model_setup.start_install(model_name, MODEL, on_finished=finished)
        except model_setup.SetupError as exc:
            return self.reply(409, {'error': str(exc)})
        except Exception:
            return self.reply(500, {'error': 'התקנת המודל נכשלה. אפשר לנסות שוב.'})
        self.reply(202, status_payload())

    def cancel_setup(self):
        raw = self.read_body(MAX_SETUP)
        if raw is None:
            return
        try:
            model_setup.cancel_install()
        except model_setup.SetupError as exc:
            return self.reply(409, {'error': str(exc)})
        self.reply(200, status_payload())


def make_server(port=0):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.address_text = '127.0.0.1:' + str(server.server_port)
    return server

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    model_setup.recover_interrupted(MODEL)
    server = make_server()
    url = 'http://' + server.address_text + '/#' + TOKEN
    print('Shamor is running locally. Close this terminal to stop.\n' + url, flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    main()
