"""Run manually with: python tests/offline_smoke.py /path/to/installed/model
Checks real model loading and silence handling, NOT Hebrew domain-specific accuracy.
"""
import io
import socket
import sys
import wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
app.MODEL = Path(sys.argv[1])
raw = io.BytesIO()
with wave.open(raw, 'wb') as wav:
    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(16000)
    wav.writeframes(b'\x00\x00' * 48000)
original = socket.socket.connect

def forbid_network(*args, **kwargs):
    raise AssertionError('Unexpected outbound connection')

socket.socket.connect = forbid_network
try:
    result = app.transcribe(raw.getvalue())
    assert result['text'] == '', result
    print('PASS: real CPU INT8 model, WAV decode, VAD and silence handling; Python socket connections blocked.')
finally:
    socket.socket.connect = original
