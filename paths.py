"""Central data and model locations. No inference imports."""
import os
from pathlib import Path

REQUIRED_MODEL_FILES = ('model.bin', 'config.json', 'tokenizer.json')
READY_MARKER = 'ready.json'


def user_home():
    return Path.home()


def legacy_model_ready(home=None):
    root = Path(home) if home is not None else user_home()
    return (root / '.cliniclocal' / 'model' / READY_MARKER).is_file()


def data_dir(environ=None, home=None):
    """Resolve the writable data directory.

    SHAMOR_HOME wins, then legacy CLINICLOCAL_HOME, then an existing
    ~/.cliniclocal model, otherwise ~/.shamor.
    """
    env = os.environ if environ is None else environ
    if env.get('SHAMOR_HOME'):
        return Path(env['SHAMOR_HOME'])
    if env.get('CLINICLOCAL_HOME'):
        return Path(env['CLINICLOCAL_HOME'])
    root = Path(home) if home is not None else user_home()
    if legacy_model_ready(root):
        return root / '.cliniclocal'
    return root / '.shamor'


def model_dir(environ=None, home=None):
    return data_dir(environ, home) / 'model'


def staging_dir(model_path):
    return Path(model_path).parent / 'model.staging'


def backup_dir(model_path):
    return Path(model_path).parent / 'model.previous'


def model_files_present(model_path):
    path = Path(model_path)
    return all((path / name).is_file() for name in REQUIRED_MODEL_FILES)


def model_ready(model_path):
    path = Path(model_path)
    return model_files_present(path) and (path / READY_MARKER).is_file()


def installed_model_name(model_path):
    marker = Path(model_path) / READY_MARKER
    if not model_ready(model_path):
        return None
    try:
        import json
        payload = json.loads(marker.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    name = payload.get('model') if isinstance(payload, dict) else None
    return name if isinstance(name, str) and name else None
