"""Explicit local model setup. Downloads weights only; never reads recordings."""
import gc
import json
import os
import shutil
import threading
from pathlib import Path

from paths import (
    READY_MARKER,
    backup_dir,
    installed_model_name,
    model_files_present,
    model_ready,
    staging_dir,
)

ALLOWED_MODELS = {
    'base': {
        'id': 'base',
        'repo_id': 'Systran/faster-whisper-base',
        'download_mb': 150,
        'label': 'base',
        'summary': 'הורדה קטנה יותר, דיוק מוגבל',
    },
    'small': {
        'id': 'small',
        'repo_id': 'Systran/faster-whisper-small',
        'download_mb': 500,
        'label': 'small',
        'summary': 'נקודת פתיחה מומלצת לניסוי',
    },
    'medium': {
        'id': 'medium',
        'repo_id': 'Systran/faster-whisper-medium',
        'download_mb': 1500,
        'label': 'medium',
        'summary': 'איטי יותר ודורש יותר זיכרון',
    },
}
ALLOW_PATTERNS = [
    'config.json',
    'preprocessor_config.json',
    'model.bin',
    'tokenizer.json',
    'vocabulary.*',
]


class SetupCancelled(Exception):
    """Raised when the user cancels an in-progress install."""


class SetupError(ValueError):
    """Recoverable setup failure with a Hebrew message."""


STATE_LOCK = threading.Lock()
CANCEL = threading.Event()
WORKER = None
STATE = {
    'state': 'not_installed',
    'requested_model': None,
    'error': None,
    'bytes_done': None,
    'bytes_total': None,
}


def catalog():
    return [
        {
            'id': item['id'],
            'label': item['label'],
            'summary': item['summary'],
            'download_mb': item['download_mb'],
        }
        for item in ALLOWED_MODELS.values()
    ]


def parse_install_request(payload):
    if not isinstance(payload, dict):
        raise SetupError('פורמט בקשת ההתקנה אינו תקין.')
    extra = set(payload) - {'model'}
    if extra:
        raise SetupError('בקשת ההתקנה נדחתה.')
    name = payload.get('model')
    if name not in ALLOWED_MODELS:
        raise SetupError('יש לבחור מודל נתמך: base, small או medium.')
    return name


def directory_size(path):
    total = 0
    root = Path(path)
    if not root.exists():
        return 0
    for dirpath, _, filenames in os.walk(root):
        for filename in filenames:
            try:
                total += (Path(dirpath) / filename).stat().st_size
            except OSError:
                pass
    return total


def _set_state(**changes):
    with STATE_LOCK:
        STATE.update(changes)


def snapshot(model_path):
    recover_interrupted(model_path)
    ready = model_ready(model_path)
    with STATE_LOCK:
        current = dict(STATE)
    if current['state'] in ('downloading', 'verifying', 'failed'):
        state = current['state']
    elif ready:
        state = 'ready'
    else:
        state = 'not_installed'
    progress = None
    if current['bytes_done'] is not None:
        progress = {'bytes_done': current['bytes_done']}
        if current['bytes_total']:
            progress['bytes_total'] = current['bytes_total']
    return {
        'state': state,
        'ready': ready,
        'installed_model': installed_model_name(model_path),
        'requested_model': current['requested_model'],
        'error': current['error'] if state == 'failed' else None,
        'progress': progress,
        'models': catalog(),
        'setup_downloads_model_only': True,
    }


def _rmtree(path):
    target = Path(path)
    if target.exists():
        shutil.rmtree(target)


def recover_interrupted(model_path):
    """Keep a previously working model if activation was interrupted."""
    model_path = Path(model_path)
    staging = staging_dir(model_path)
    backup = backup_dir(model_path)
    with STATE_LOCK:
        busy = STATE['state'] in ('downloading', 'verifying')
    if busy:
        return
    if not model_ready(model_path) and model_ready(backup):
        if model_path.exists():
            _rmtree(model_path)
        backup.rename(model_path)
    if staging.exists():
        _rmtree(staging)
    if backup.exists() and model_ready(model_path):
        _rmtree(backup)


def _activate(staging, model_path):
    model_path = Path(model_path)
    staging = Path(staging)
    backup = backup_dir(model_path)
    _rmtree(backup)
    moved_existing = False
    if model_path.exists():
        model_path.rename(backup)
        moved_existing = True
    try:
        staging.rename(model_path)
    except Exception:
        if moved_existing and backup.exists() and not model_path.exists():
            backup.rename(model_path)
        raise
    if backup.exists():
        _rmtree(backup)


def default_download(model_name, destination, report_progress, cancel_event):
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    os.environ['HF_HUB_DISABLE_PROGRESS_BARS'] = '1'
    os.environ['DO_NOT_TRACK'] = '1'
    try:
        from huggingface_hub import hf_hub_download, snapshot_download
    except ImportError as exc:
        raise SetupError('חסרות ספריות ההתקנה. הפעילו את קובץ Setup ואז נסו שוב.') from exc

    repo_id = ALLOWED_MODELS[model_name]['repo_id']
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)

    files = snapshot_download(
        repo_id,
        allow_patterns=ALLOW_PATTERNS,
        dry_run=True,
        token=False,
    )
    total = 0
    planned = []
    for item in files:
        size = getattr(item, 'file_size', None) or 0
        planned.append(item.filename)
        total += size
    report_progress(directory_size(destination), total or None)

    class ProgressBar:
        def __init__(self, *args, **kwargs):
            self.total = kwargs.get('total')
            self.n = kwargs.get('initial', 0) or 0
            self.disable = kwargs.get('disable', False)

        def update(self, n=1):
            if cancel_event.is_set():
                raise SetupCancelled()
            self.n += n or 0
            report_progress(directory_size(destination), total or None)

        def update_transfer(self, n=1):
            self.update(n)

        def close(self):
            report_progress(directory_size(destination), total or None)

        def set_description(self, *args, **kwargs):
            return None

        def set_postfix(self, *args, **kwargs):
            return None

        def set_postfix_str(self, *args, **kwargs):
            return None

        def set_transfer_postfix_str(self, *args, **kwargs):
            return None

        def refresh(self):
            return None

        def clear(self):
            return None

        def reset(self, total=None):
            if total is not None:
                self.total = total

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

        def __iter__(self):
            return iter(())

    for filename in planned:
        if cancel_event.is_set():
            raise SetupCancelled()
        hf_hub_download(
            repo_id,
            filename,
            local_dir=str(destination),
            tqdm_class=ProgressBar,
            token=False,
        )
        report_progress(directory_size(destination), total or None)

    if not model_files_present(destination):
        raise SetupError('הורדת המודל לא הושלמה. אפשר לנסות שוב.')


def default_verify(model_path):
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    os.environ['DO_NOT_TRACK'] = '1'
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SetupError('חסרות ספריות התמלול. הפעילו את קובץ Setup ואז נסו שוב.') from exc
    engine = WhisperModel(
        str(model_path),
        device='cpu',
        compute_type='int8',
        local_files_only=True,
    )
    del engine
    gc.collect()


DOWNLOADER = default_download
VERIFIER = default_verify
ACTIVATE_LOCK = None


def _write_ready(model_path, model_name):
    marker = Path(model_path) / READY_MARKER
    marker.write_text(json.dumps({'model': model_name}), encoding='utf-8')


def run_install(model_name, model_path, download=None, verify=None):
    model_path = Path(model_path)
    download = DOWNLOADER if download is None else download
    verify = VERIFIER if verify is None else verify
    staging = staging_dir(model_path)
    CANCEL.clear()
    recover_interrupted(model_path)
    _rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)
    _set_state(
        state='downloading',
        requested_model=model_name,
        error=None,
        bytes_done=0,
        bytes_total=None,
    )

    def report_progress(done, total):
        _set_state(bytes_done=done, bytes_total=total)

    try:
        download(model_name, staging, report_progress, CANCEL)
        if CANCEL.is_set():
            raise SetupCancelled()
        if not model_files_present(staging):
            raise SetupError('הורדת המודל לא הושלמה. אפשר לנסות שוב.')
        _set_state(state='verifying', bytes_done=directory_size(staging))
        verify(staging)
        if CANCEL.is_set():
            raise SetupCancelled()
        _write_ready(staging, model_name)
        activate_lock = ACTIVATE_LOCK
        if activate_lock is not None:
            activate_lock.acquire()
        try:
            _activate(staging, model_path)
        finally:
            if activate_lock is not None:
                activate_lock.release()
        _set_state(
            state='ready',
            requested_model=model_name,
            error=None,
            bytes_done=None,
            bytes_total=None,
        )
    except SetupCancelled:
        _rmtree(staging)
        recover_interrupted(model_path)
        _set_state(
            state='failed',
            error='ההתקנה בוטלה. מודל קודם, אם היה מותקן, נשמר.',
            bytes_done=None,
            bytes_total=None,
        )
        raise
    except Exception as exc:
        _rmtree(staging)
        recover_interrupted(model_path)
        message = str(exc) if isinstance(exc, SetupError) else 'התקנת המודל נכשלה. אפשר לנסות שוב. מודל קודם, אם היה מותקן, נשמר.'
        _set_state(
            state='failed',
            error=message,
            bytes_done=None,
            bytes_total=None,
        )
        if isinstance(exc, SetupError):
            raise
        raise SetupError(message) from exc


def start_install(model_name, model_path, on_finished=None):
    global WORKER
    with STATE_LOCK:
        if STATE['state'] in ('downloading', 'verifying') or (WORKER is not None and WORKER.is_alive()):
            raise SetupError('התקנת מודל כבר רצה.')
        STATE.update({
            'state': 'downloading',
            'requested_model': model_name,
            'error': None,
            'bytes_done': 0,
            'bytes_total': None,
        })

    def worker():
        try:
            run_install(model_name, model_path)
        except (SetupCancelled, SetupError):
            pass
        finally:
            if on_finished:
                on_finished()

    WORKER = threading.Thread(target=worker, daemon=True)
    WORKER.start()


def cancel_install():
    with STATE_LOCK:
        active = STATE['state'] in ('downloading', 'verifying')
    if not active:
        raise SetupError('אין התקנה פעילה לביטול.')
    CANCEL.set()


def reset_for_tests():
    global WORKER
    CANCEL.set()
    worker = WORKER
    if worker is not None and worker.is_alive():
        worker.join(timeout=2)
    WORKER = None
    CANCEL.clear()
    _set_state(
        state='not_installed',
        requested_model=None,
        error=None,
        bytes_done=None,
        bytes_total=None,
    )
