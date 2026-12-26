## English UI and microphone messaging — Windows

Environment: Windows 10 x64, Python 3.12.1. No private recordings were used.

### Passed

- 24 Python unit/HTTP tests, `node --check` for `web/app.js` and `web/i18n.js`, and the optional jsdom integration check.
- Real browser: default English LTR interface, switch to Hebrew RTL and back, and a clearer microphone-blocked message after Start recording.
- Windows microphone privacy was Allow, and a Realtek microphone plus EarPods headset were present.

### Not validated

- A successful recording in the automation browser. That browser returned `NotAllowedError` / permission denied, and microphone permission could not be granted from the test tools.
- Spoken Hebrew accuracy, TXT download, print-to-PDF.

## M1 local model setup — Windows

Environment: Windows 10 x64, Python 3.12.1 in `.venv`, faster-whisper 1.2.1, av 16.0.1, huggingface_hub 2.8.0. No private recordings were used.

### Passed

- 24 Python unit/HTTP tests: original 12 checks plus path resolution, unauthorized setup rejection, allowlist rejection of arbitrary model/URL/path, simulated successful install, interrupted download preserving a previous model, retry after failure, cancel preserving a previous model, manual organize during setup, and recovery of an interrupted activation.
- `node --check web/app.js`.
- Optional jsdom + real API check: Hebrew sections, approval gate, edit invalidation, transcript invalidation, clear.
- Real `base` model download into a temporary `SHAMOR_HOME`, CPU INT8 load verification, then `tests/offline_smoke.py`: silent WAV produced no fabricated transcript while Python socket connections were blocked.
- Real browser on this Windows machine: first-run setup card, model choices, manual text organize without a model, explicit `base` install, measured download state, ready state, and the previous draft remaining on screen. Desktop and a 390px-wide layout were viewed.

### Not validated in this pass

- Microphone permission, recording, playback, TXT download and print-to-PDF in a real browser.
- macOS, Linux, ARM.
- Spoken Hebrew accuracy.
- Packaged installer.

An expired local Hugging Face token caused unauthenticated Hub calls to fail until setup passed `token=False` for the public Systran models. Setup does not upload recordings.

## Cursor handoff package

Added project rules, engineering handoff, roadmap, a starter prompt, Hebrew opening instructions, and ignore patterns. Runtime remains version 0.2; no new audio or packaging feature is claimed. Verified required handoff files and archive integrity. No runtime tests were repeated for these documentation/configuration-only changes.

# Validation record — Shamor 0.2

Rebranded the application for general private transcription. Replaced medical section names with general-purpose topics, ideas, decisions and tasks. Re-ran all 12 server tests, Node syntax validation and jsdom integration against the real API: passed. Audio inference was not rerun for this copy-only/product-scope update; the prior inference check below applies to the unchanged transcription engine.

# Validation record — prototype 0.1

Environment: Linux x86-64, Python 3.12.16. No real private content used.

## Passed

- 12 Python unit/HTTP integration tests: lossless section partition, preservation of negation and doses, repeated sections and prefix retention, empty input rejection, token enforcement, Origin enforcement, Host enforcement, no-store headers, missing-model failure, oversized requests, concurrent-request rejection, path traversal rejection.
- JavaScript syntax check with Node.
- DOM integration with jsdom and the actual Python HTTP API: Hebrew section generation, approval gate, approval reset after document edits, approval invalidation after transcript edits, visit clearing. Browser media and visual layout are not covered by this test.
- Actual faster-whisper base model downloaded and loaded in CPU INT8 mode. Three seconds of synthetic silent WAV were decoded and processed with VAD, yielding no fabricated transcript. Python socket connections were patched to fail throughout inference. This verifies basic model loading/audio processing, not all native networking paths or speech recognition quality.
- Found and fixed PyAV incompatibility: av 19.1.0 rejected the `metadata_errors` argument used by faster-whisper 1.2.1. The deliverable pins av 16.0.1, with which the smoke test passed.

## Not validated

- Actual spoken Hebrew or medical vocabulary accuracy, word error rate, medication/dose accuracy.
- Native microphone permissions, browser recording/playback, PDF printing and real browser downloads end to end.
- Visual layout in a real browser. Playwright Chromium download was unavailable (403); the system chromium launcher pointed to an absent executable. DOM checks were used and are not a substitute for rendering/media checks.
- Windows, macOS, ARM and low-memory computers. Launcher files are provided but cross-platform runtime support remains to be tested.
- Signed standalone executables, installers, auto-updates, encryption at rest, regulatory compliance, domain-specific readiness.

## Reproduce

```sh
python -m unittest discover -s tests -v
node --check web/app.js
# After installing the runtime and a model:
python tests/offline_smoke.py /absolute/path/to/model
# Optional development-only DOM check: install jsdom in tests first
python tests/run_dom.py
```

The model and Python runtime are not bundled in this archive. Initial setup needs Internet access and sufficient storage. The delivered document organization is deterministic, not generative summarization.
