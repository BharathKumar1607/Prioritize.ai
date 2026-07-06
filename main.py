"""
Prioritize.ai -- Root Entry Point for Render & Cloud Deployments

Re-exports the FastAPI application from backend.main so that commands
like `uvicorn main:app` or `python main.py` work seamlessly from the project root.
"""
from __future__ import annotations

import os
import uvicorn
from backend.main import app

__all__ = ["app"]


if __name__ == "__main__":
    # Render and cloud platforms inject the PORT environment variable
    port = int(os.environ.get("PORT", 8000))
    print(f"[*] [Root Entry Point] Launching uvicorn on 0.0.0.0:{port}")
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
