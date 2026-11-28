"""Pytest bootstrap.

The suite in tests/ imports the ``result_checker`` package from the
repository root. This empty conftest.py makes pytest prepend the root
directory to sys.path, so bare ``pytest`` works locally and in CI without
installing the package (the app itself is run via ``shiny run app.py``,
which resolves the package from the working directory the same way).
"""
