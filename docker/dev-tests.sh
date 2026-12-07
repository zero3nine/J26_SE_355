#!/bin/sh
set -eu

test ! -e data/master_jobs.sqlite3
python -m pip check
python -m pyflakes tools/collect_xpress_history.py tests/test_collect_xpress_history.py
python -m pytest -q
python -m unittest discover -s tests -p 'test_*.py'
python -m unittest src/test_app.py
python tests/browser_public_dashboard.py
python tests/browser_admin_theme.py
