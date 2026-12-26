# Shamor

**Your voice. Stays with you.**

Shamor is a local recording and transcription app. You record or import audio, transcribe it on your own computer, review the text, and export a document. Recordings and transcripts are not sent to an external AI service.

The interface opens in English, with a Hebrew switch in the window. Transcription is currently forced to Hebrew.

Hebrew documentation: [README_HE.md](README_HE.md)

## What it does

1. Record from the microphone, or choose an audio file.
2. Transcribe locally with [faster-whisper](https://github.com/SYSTRAN/faster-whisper) on the CPU.
3. Edit the transcript.
4. Split the text into sections when you add explicit headings.
5. Review the draft, then save TXT or print / save PDF.

Section splitting is deterministic. It keeps your wording. It does not write a free summary, invent decisions, or extract tasks by itself. Without headings, the text stays in one section.

Supported section headings:

```text
נושא:
רקע:
רעיונות:
נקודות חשובות:
החלטות:
משימות:
שאלות פתוחות:
המשך:
```

There is no speaker diarization in this version. Microphone recording is limited to 10 minutes. File upload is limited to 64 MB.

## What “local” means

The first setup downloads Python libraries and a transcription model. After that, the model runs on your computer. The app does not send audio or transcripts to the model provider or to an external API, and it does not train on your recordings.

The interface opens in the browser, but the server listens only on `127.0.0.1`. There is no user account, cloud service, analytics, or remote frontend dependency.

This is a preview. It is not a claim of absolute privacy, universal device support, or measured transcription accuracy.

## Requirements

- Python 3.10–3.12. On Windows, use Python 3.12 64-bit and include the Python launcher.
- Internet access for the first setup only.
- A microphone, or an audio file.

A GPU is not required. Speed depends on the CPU, memory, and recording length. 8 GB RAM is an initial target, not a verified minimum for every machine. There is no claim of support for 32-bit systems, Windows ARM, or every Intel Mac.

## Run on Windows

1. Install Python 3.12 64-bit from [python.org](https://www.python.org/downloads/).
2. Clone or download this repository into a local folder.
3. Run `Setup-Windows.bat` and wait for the libraries to install.
4. Run `Start-Windows.bat` and leave that window open.
5. In the setup screen, choose `base`, `small`, or `medium` and install the model.
6. Allow the microphone in the browser if it asks, then start recording.

If the browser blocked the microphone, click the lock or tune icon in the address bar, allow Microphone for the page, and press **Start recording** again.

## Run on macOS or Linux

Install Python 3.10–3.12. On Linux, `python3-venv` may be required.

```sh
sh Setup-Mac-Linux.command
sh Start-Mac-Linux.command
```

To choose a specific Python:

```sh
SHAMOR_PYTHON=python3.12 sh Setup-Mac-Linux.command
```

After the libraries are installed, start the app and install a model from the setup screen. `setup_model.py` remains a terminal fallback. Close the start window or press Ctrl+C to stop the server. A separate FFmpeg install is not required.

macOS and Linux launchers are included, but this preview has not been fully validated on those systems.

## Models

| Model | Approximate download | Notes |
|---|---:|---|
| base | 150 MB | Smaller, more limited accuracy |
| small | 500 MB | Default starting point for this preview |
| medium | 1.5 GB | Slower and needs more memory |

Spoken Hebrew accuracy has not been measured in this project. Check the transcript against the recording before saving or sharing.

If model installation fails, retry from the same screen. A previously installed model stays available until the new one loads successfully. To replace a model after a successful install, run `setup_model.py`.

## Example

```text
נושא: רעיון למוצר חדש.
רקע: התוכן אישי ואין לשתף אותו כרגע.
רעיונות: לבדוק אם אפשר לקצר את תהליך ההתקנה.
החלטות: עדיין לא הוחלט על תאריך השקה.
משימות: להכין הדגמה ולבדוק אותה בשבוע הבא.
שאלות פתוחות: מה דרישות הזיכרון בפועל?
```

After transcription, you can correct headings and create a draft. Export is enabled only after you review and approve the document. Editing the document clears that approval. Changing the transcript requires a new draft.

## Saving and privacy

- Recordings, transcripts, and drafts are not saved automatically. There is no recording history. Export anything you want to keep before closing or refreshing. There is no crash recovery.
- Audio goes from the browser to the local server and is processed in memory. The app does not create a temporary audio file, and it does not currently export the recording itself.
- Model files are stored in `.shamor/model` in the user folder. The Python environment is stored in `.venv` in the app folder.
- If a previous ClinicLocal install already has a model in `.cliniclocal/model`, Shamor reuses it. `SHAMOR_HOME` can override the data folder. The older `CLINICLOCAL_HOME` variable is still accepted.
- Clearing the window is not secure deletion from system memory, swap, backups, or exported files. Exported documents are not encrypted. Save them in a local folder that is not synced to the cloud.
- A per-session token, Host/Origin checks, and CSP limit access from other sites. This is not protection against malware, privileged browser extensions, or another person with access to the computer. Do not share the launch URL.

## Development status

This is a preview that still requires a manual Python install. There is no signed standalone installer yet.

See [VALIDATION.md](VALIDATION.md) for what was actually tested. Model setup from the interface was checked on Windows. Microphone recording, printing, macOS, and Linux still need full validation.

Planned next steps include a standalone package, code signing, and real-device testing. Encrypted local history and optional local summarization are future ideas, not part of this version.

Shamor is a working name. Trademark and domain availability have not been checked.

## Development checks

```sh
python -m unittest discover -s tests -v
node --check web/app.js
node --check web/i18n.js
```

Use synthetic or explicitly approved non-sensitive fixtures only. Do not put private recordings or transcripts in the repository.

## Sources

- https://github.com/SYSTRAN/faster-whisper
- https://github.com/OpenNMT/CTranslate2
- https://github.com/openai/whisper
- https://github.com/PyAV-Org/PyAV

The model and dependencies are downloaded separately. Before distributing binaries, review the licenses and include the required notices.
