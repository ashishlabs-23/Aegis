"""Firebase Cloud Function (2nd Gen) entrypoint wrapping the Aegis FastAPI app."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("AEGIS_USE_FIRESTORE", "1")
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from a2wsgi import ASGIMiddleware
from firebase_functions import https_fn
from scamlens.app import app as fastapi_app

_wsgi_app = ASGIMiddleware(fastapi_app)


@https_fn.on_request(memory=512, timeout_sec=60)
def aegis_api(req: https_fn.Request) -> https_fn.Response:
    return https_fn.Response.from_app(_wsgi_app, req.environ)
