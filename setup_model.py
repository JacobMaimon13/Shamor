"""Explicit online setup fallback. Never accepts private content."""
from pathlib import Path

import model_setup
from paths import data_dir, model_dir

root = data_dir()
root.mkdir(parents=True, exist_ok=True)
target = model_dir()
print('Choose Hebrew transcription model:')
print('1. base: smaller download, lower accuracy (about 150 MB)')
print('2. small: better starting point (about 500 MB)')
print('3. medium: slower, more memory (about 1.5 GB)')
choice = input('Model [2]: ').strip() or '2'
name = {'1': 'base', '2': 'small', '3': 'medium'}.get(choice)
if name is None:
    raise SystemExit('Invalid choice. Run setup again.')
print('Downloading model only. No private content is read or uploaded.')
print('The previous model stays available until the new one is verified.')
try:
    model_setup.run_install(name, Path(target))
except model_setup.SetupError as exc:
    raise SystemExit(str(exc)) from exc
print('Ready. You can disconnect from the Internet and run Start.')
