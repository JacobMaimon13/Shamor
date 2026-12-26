# Engineering handoff

## Snapshot

Runtime: Shamor prototype 0.2 plus M1 local model setup. Original predecessor was ClinicLocal 0.1. Product scope is now general private dictation, ideas, notes and meetings. Shamor is a working name, not a cleared trademark.

Goal: a nontechnical person downloads an OS-specific app, installs a model once, records or imports audio, receives a local transcript, reviews it and exports a document. No manual Python installation should be needed in the eventual release. Current prototype still requires it.

## Source map

| Path | Responsibility |
|---|---|
| app.py | stdlib HTTP server, API validation, local model loading, transcription, deterministic sections |
| paths.py | centralized data/model path resolution, including legacy ClinicLocal reuse |
| model_setup.py | allowlisted model catalog, staged download, load verification, activation, cancel/recovery |
| setup_model.py | terminal fallback for model choice, download and load validation |
| requirements.txt | faster-whisper 1.2.1, av 16.0.1 |
| web/index.html | English default UI with a Hebrew switch, including first-run model setup |
| web/i18n.js | English and Hebrew interface strings |
| web/app.js | browser recording, upload, processing, setup polling, approval, TXT export, print, language switch |
| web/style.css | styling, responsive rules, print stylesheet |
| Setup-*.bat / *.command | virtualenv and dependency installation |
| Start-*.bat / *.command | launch local server and browser |
| tests/test_app.py | original Python unit/HTTP integration checks |
| tests/test_setup.py | path resolution and M1 setup/recovery checks |
| tests/check_dom.cjs, tests/run_dom.py | optional jsdom/API integration |
| tests/offline_smoke.py | actual model load, WAV decoding and silence processing |
| README_HE.md | end-user setup, limitations, privacy explanation |
| VALIDATION.md | actual evidence and outstanding verification |

## Current data flow

Browser MediaRecorder or selected file -> authenticated POST on 127.0.0.1 -> in-memory PyAV decode -> faster-whisper CPU INT8 with Hebrew forced -> transcript/segments -> editable browser fields -> deterministic organizer -> reviewed TXT or print/PDF.

First-run setup: the UI lists base/small/medium, the user explicitly starts install, the server downloads only allowlisted public model files into `model.staging`, verifies a CPU INT8 load, then activates `model/`. A failed or cancelled install leaves any previous working model in place.

The backend selects an ephemeral loopback port. A per-process secret is delivered in the initial URL fragment and removed from the visible URL by the frontend. API calls carry `X-Shamor-Token`. POSTs require the exact local Origin and Host. This is a single-user local utility, not an internet service.

Model location: SHAMOR_HOME, else legacy CLINICLOCAL_HOME, else reuse ~/.cliniclocal if its installed model marker exists, otherwise ~/.shamor. Path resolution lives in `paths.py`. Model files are in model/, and ready.json marks successful setup. Preserve legacy model reuse when refactoring.

## Implemented

- Microphone recording flow, audio import and playback UI.
- Hebrew transcription through local faster-whisper; no external model API.
- Optional low-confidence segment timestamps, not calibrated accuracy scores.
- Editable transcript and document, deterministic section splitting.
- Explicit approval for export, invalidation after edits, TXT export and browser print.
- No automatic recording/transcript persistence; clear-session action.
- Separate online model setup and offline runtime model loading.
- In-app first-run model setup with real byte progress when measured, recoverable failure, and terminal fallback.

These are implemented code paths, not claims that all have been verified end to end.

## Limitations and concrete follow-ups

- Manual Python install remains. No packaged executable, app installer, code signing or update mechanism.
- Real browser microphone/export/printing and macOS have not been validated. Windows browser setup was checked; microphone recording was not.
- Real spoken Hebrew accuracy is unmeasured. Silence smoke test cannot establish transcription quality.
- Server performs inference synchronously per request with a global lock; no job progress or cancellation. Disconnecting the UI does not guarantee work stops.
- Browser recording limit: 10 minutes. Upload limit: 64 MB. Text limit: 50,000 characters.
- No diarization, speaker names, recording history, audio export or LLM summaries.
- No encryption of exported files or reliable memory erasure. Download folders can be cloud-synced by the OS or another app.
- Dependencies are only partially pinned. A fresh install currently pulls a recent huggingface_hub; setup talks to the Hub directly and does not send a user token. Verify platform wheels and build reproducibility before shipping.
- ThreadingHTTPServer is a prototype implementation: review body-read timeouts, admission limits and resource cleanup before wider distribution.
- MediaRecorder error/permission flows and concurrent user actions need actual browser tests; do not assume UI state handling is correct merely because the DOM test passed.
- Replacing an already installed model from the main UI is not exposed after a successful first install; use `setup_model.py` for a later replacement.

## Development entry points

Commands below run from the project root. Use the Python launcher/interpreter appropriate to your host.

```sh
python -m unittest discover -s tests -v
node --check web/app.js
python app.py
```

The UI and manual-text organizer can run without model dependencies. Transcription needs requirements and installed model files. On Windows use the supplied Setup/Start files; on Mac/Linux see README_HE.md.

Optional development-only DOM check:

```sh
npm install --prefix tests --no-save jsdom
python tests/run_dom.py
```

Do not commit node_modules or captured private media. Model inference test:

```sh
python tests/offline_smoke.py /absolute/path/to/model
```

## Working agreement

Implement the selected roadmap milestone, verify it, and update this handoff. Do not spend the first turn rebuilding the frontend or listing hypothetical features. If packaging cannot be built on the available OS, implement the reproducible build configuration and clearly distinguish it from an actually produced installer.
