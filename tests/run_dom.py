"""Optional DOM integration check. Requires Node and `npm install jsdom` in tests/."""
import os
import subprocess
import sys
import threading
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import app
server = app.make_server()
threading.Thread(target=server.serve_forever, daemon=True).start()
env = dict(os.environ, CLINIC_SOURCE=str(root), CLINIC_URL='http://' + server.address_text + '/#' + app.TOKEN)
try:
    result = subprocess.run(['node', str(root / 'tests' / 'check_dom.cjs')], env=env, timeout=30)
    raise SystemExit(result.returncode)
finally:
    server.shutdown()
