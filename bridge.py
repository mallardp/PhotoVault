"""Entry point kept for `python -m uvicorn bridge:app`. Prefer `python run.py` for the desktop window."""
from photovault.api import app  # noqa: F401
