"""Root conftest: environment defaults for test runs.

Local test tooling does not load ``.env`` (only the Flask CLI does), so the
module-level ``app = create_app()`` executed by ``import server`` would fail
closed without a real SECRET_KEY. Tests never use that app instance — every
fixture calls ``create_app("testing")`` explicitly — so declare a development
environment before the ``server`` package is imported. This must live at the
repository root because pytest imports the ``server`` package while loading
``server/tests/conftest.py`` (that directory is a package).
"""

import os

os.environ.setdefault("FLASK_ENV", "development")
