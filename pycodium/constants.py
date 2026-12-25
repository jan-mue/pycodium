"""Constants for the PyCodium project."""

import sys
from pathlib import Path

PROJECT_ROOT_DIR = Path(__file__).parent.parent

# Environment variable for passing initial path from CLI to backend subprocess
INITIAL_PATH_ENV_VAR = "PYCODIUM_INITIAL_PATH"

# Tauri serves the exported frontend from a custom protocol. macOS and Linux use
# tauri://localhost, while Windows uses http://tauri.localhost by default (or
# https://tauri.localhost when useHttpsScheme is enabled).
TAURI_DEPLOY_URL = "http://tauri.localhost" if sys.platform == "win32" else "tauri://localhost"
TAURI_ORIGINS = (
    "tauri://localhost",
    "http://tauri.localhost",
    "https://tauri.localhost",
)
