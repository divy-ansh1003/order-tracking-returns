"""Runs in a fresh Python process, so nothing imported by other tests can hide a problem."""

import subprocess
import sys


def test_all_models_load_when_only_the_app_is_imported():
    code = (
        "from sqlalchemy.orm import configure_mappers\n"
        "import app.main\n"
        "configure_mappers()\n"  # fails if a model refers to one that was never imported
        "print('ok')"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.stdout.strip() == "ok", result.stderr
