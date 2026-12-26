# Shamor delivery roadmap

Complete one milestone at a time. Target mainstream 64-bit Windows, macOS and Linux, validating exact architectures before advertising support.

## M1 — Robust local model setup (implemented in code; see VALIDATION.md)

Replace the terminal-only setup experience with an explicit first-run setup flow and make model installation recoverable. Keep manual Python setup as a development fallback until M2 is complete.

Deliver:

1. Centralize data/model paths and retain legacy model discovery.
2. Report local model availability without importing heavy inference dependencies unnecessarily.
3. Present base/small/medium choices and approximate download/storage requirements. Explain that setup downloads models but does not upload recordings.
4. Download only after an explicit install action, through an authorized local endpoint. Allowlist supported models: do not accept arbitrary URLs or destination paths from the browser.
5. Expose setup states: not installed, downloading, verifying, ready, failed. Report real progress where measurable; never display invented percentages.
6. Download into staging, validate by loading, then activate safely. Failure or cancellation must retain the previous working model. Protect setup and inference from races.
7. Keep the UI usable for manual text and display a recoverable error when setup fails. Inference must fail closed when no model is ready; never fall back to cloud.
8. Verify retry after an interrupted download, old-model preservation, unauthorized install rejection and offline inference after setup. Use simulated downloads for failure tests and at least one actual local-model check if possible.

Definition of done: a first-time user can choose and install a model through the app, understand whether it is ready and retry a failed install without losing an existing model. Record what was actually tested.

M1 code is in place. Remaining M1 caveats: macOS/Linux setup UI was not exercised; model replacement after a successful first install still uses the terminal fallback.

## M2 — Standalone distribution (next task)

Default first build target: Windows x64; then macOS Apple Silicon and Linux x64. This is sequencing, not a narrowed product goal. Verify other architectures separately.

- Evaluate bundling the existing Python service and static assets using PyInstaller or another justified packaging tool. Keep the current browser UI unless a concrete requirement warrants a desktop wrapper.
- Bundle the Python runtime and required libraries; the end user should not install Python, pip or Node.
- Keep large model download in the explicit setup flow. Include model files in an offline distribution only if separately requested and license/size constraints are handled.
- Add reproducible build scripts and an OS/architecture build matrix. Build on suitable hosts; do not pretend one host's artifact proves all platforms.
- Separate install/resource directories from writable user data. Check whitespace/non-ASCII user paths and read-only install directories.
- Verify on a clean machine without Python: first launch, model setup, record/import, transcript, edit, export, restart and offline inference.
- Document artifact size, minimum tested hardware, signing/notarization status and uninstall behavior. Signing credentials and releases require owner-provided credentials/authorization.

Definition of done: at least one actual runnable packaged artifact tested on its target OS, plus clearly labeled status for remaining platforms.

## M3 — Real audio and UI reliability

- Test microphone permission denied, missing mic, recording stop/error, maximum duration, invalid/empty files, insufficient RAM, server restart and tab closure.
- Add cancellable background transcription with truthful progress/status; clean up workers/resources without storing content in logs.
- Test Hebrew RTL, keyboard navigation, playback, TXT export and print-to-PDF in real browsers.
- Evaluate Hebrew with synthetic or explicitly approved non-sensitive speech. Include quiet/noisy audio, names, numbers, negation and mixed-language terms. Report WER/CER, timings and hardware; do not infer medical-grade accuracy.
- Verify application network behavior during inference; distinguish Python socket instrumentation from native-library/OS network observation.

## M4 — Optional local summarization

After transcription and packaging are reliable, add an optional separate local text model. It must be an explicit additional download, CPU-compatible where feasible, with measured hardware requirements. Keep transcription usable without it.

Show transcript and summary separately. Do not invent decisions, dates or tasks. Preserve uncertainty and user review. Link extracted claims to supporting transcript passages where practical. Evaluate quality with a documented dataset before advertising accuracy. Do not train a tiny model merely to satisfy a parameter-count target; useful local quality is the goal.

## Later, not implicit MVP scope

Explicit opt-in recording history, audio export, local search, speaker labels, encrypted local storage, licensing and signed updates. None should introduce silent content upload or persistence. Clarify retention/recovery behavior before implementing storage.
