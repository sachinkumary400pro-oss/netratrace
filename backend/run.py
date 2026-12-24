"""Convenience Windows launcher for NETRATRACE backend.
Adds backend/.venv/Lib/site-packages to sys.path so it works even when Windows
Application Control blocks venv trampoline python.exe shims.
"""

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SITE_PKGS = BASE / ".venv" / "Lib" / "site-packages"
if SITE_PKGS.exists() and str(SITE_PKGS) not in sys.path:
    sys.path.insert(0, str(SITE_PKGS))
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import os
import uvicorn

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app.main:app", host=host, port=port, reload=False)
