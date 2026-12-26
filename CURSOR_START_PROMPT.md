# Paste this into Cursor Agent after opening the Shamor folder

Continue developing this existing repository into Shamor (שמור), a downloadable private recording and transcription product. The tagline is "הקול שלך. נשאר אצלך." Users want recordings and transcripts processed on their own computer without sending content to an external AI service.

Read AGENTS.md, docs/HANDOFF.md, docs/ROADMAP.md, VALIDATION.md and the actual implementation before changing code. This is an existing Python + vanilla JavaScript prototype. Preserve the working functionality and Hebrew RTL UI; do not start from a new SaaS template.

Start with M1 in docs/ROADMAP.md: robust local model setup through the application, explicit download initiation, useful setup status, centralized model paths, safe staging/activation, and recovery without losing a previously installed model. First run the existing lightweight tests and inspect the current setup/runtime boundary. Give me a short plan in Hebrew, then implement it; do not stop at the plan.

The long-term goal is a downloadable application for Windows, macOS and Linux without manual Python installation. That packaging work is M2, after setup is reliable. No GPU should be mandatory; do not promise every old computer is supported.

Keep audio and transcripts local. No external inference APIs, cloud fallbacks, analytics, hidden uploads or automatic content persistence. Do not read or upload real private recordings during development; use synthetic fixtures. The current section organizer is deterministic and must not be advertised as an LLM summary.

Make reasonable reversible implementation decisions yourself. Do not ask me to approve every library or file edit. If the environment prevents a required validation, report exactly what is blocked and complete the implementation and available checks. Never claim an installer, browser flow or OS was tested unless it actually was.

At completion, update the handoff, roadmap status and validation record. Tell me in Hebrew what changed, exactly how to run it, what you tested and what remains. Do not publish or deploy externally unless I ask.
