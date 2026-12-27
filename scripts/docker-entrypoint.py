#!/usr/bin/env python
"""Container entrypoint for the hardened runtime image.

The production image is based on a Docker Hardened Image, which has no shell,
so the previous bash entrypoint is replaced by this Python script. It:

1. Loads secrets from /run/secrets/ into the environment (if mounted)
2. Applies database migrations
3. Replaces itself with the command given as arguments (gunicorn)
"""

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    # Load secrets from /run/secrets/ if that directory exists
    secrets_dir = Path("/run/secrets")
    if secrets_dir.is_dir():
        for secret_file in sorted(secrets_dir.iterdir()):
            if secret_file.is_file():
                os.environ[secret_file.name.upper()] = secret_file.read_text()

    # Apply database migrations
    subprocess.run([sys.executable, "-m", "flask", "db", "upgrade"], check=True)

    # Replace the current process with the server command (e.g. gunicorn)
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
