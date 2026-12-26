# Shamor: instructions for coding agents

## Product

Shamor (שמור), tagline: "הקול שלך. נשאר אצלך."
A downloadable, private, local recording and Hebrew transcription application for personal notes, ideas and meetings. This is a general-purpose product, not a medical product. Continue the existing implementation; do not replace it with a generic SaaS scaffold.

Read `docs/HANDOFF.md`, `docs/ROADMAP.md` and `VALIDATION.md` before implementation. Read the source too: documentation may become stale. The current user request determines scope. The default next implementation task is M2 in the roadmap.

## Invariants

- Audio and transcripts must not be sent to external inference APIs. No cloud fallback, analytics, remote fonts or remote frontend dependencies.
- Initial dependency/model downloads may use the network. Keep installation separate from content processing. Do not silently download models when transcribing.
- Use existing local models; training or fine-tuning is not required for the MVP.
- No automatic content persistence. Any future recording history must be explicit and accurately described. Never store content in logs, exception messages, telemetry or test artifacts.
- Preserve loopback binding, token authorization, strict Host/Origin validation and CSP. Do not expose the server to the LAN for convenience.
- Preserve review-before-export and invalidate approval when text changes.
- The existing section organizer is deterministic, not an LLM summarizer. Do not label it as generative summarization.
- No claims of universal device support, absolute privacy, secure deletion or validated transcription accuracy without evidence.
- Test only with synthetic or explicitly approved non-sensitive fixtures. Do not read real user recordings or transcripts using an AI coding agent.

## Engineering

Python backend, vanilla HTML/CSS/JavaScript frontend, faster-whisper CPU INT8 inference. Keep the Hebrew RTL interface and cross-platform intent. Prefer small changes, existing dependencies and explicit error states. Refactor when necessary for the selected milestone; avoid framework rewrites without a concrete need.

Keep public UI simple; setup details belong in setup screens and documentation. Communicate with the owner in Hebrew; write code and engineering documentation in English.

Before changing dependencies, inspect `requirements.txt` and the PyAV compatibility note in `VALIDATION.md`. Preserve compatibility with Python 3.10–3.12 until deliberately revised and verified.

## Verification and completion

Run relevant tests for behavior you change. Baseline:

```sh
python -m unittest discover -s tests -v
node --check web/app.js
```

Use `python tests/run_dom.py` only after installing jsdom for that optional test. It is not a real-browser test. Use `tests/offline_smoke.py` only with an installed local model; silence handling is not a speech-accuracy evaluation.

Never report unrun tests or unbuilt installers as passing. Record platform, model, evidence and unresolved blockers in `VALIDATION.md`. Update the handoff and milestone status after significant changes. End with what changed, how to run it, what was tested and what remains. Do not publish releases, upload recordings or introduce paid services without explicit authorization.
