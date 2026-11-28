"""Interview Result Checker application package.

Modules:

* ``config``  -- all tunable settings and user-facing copy (release instant,
  CSV path, modal wording, invite link).
* ``data``    -- one-time CSV load into the module-level ``results_data``.
* ``ui``      -- the page layout (``app_ui``).
* ``server``  -- the Shiny server function plus the modal builders.

The app object itself is assembled in ``app.py`` at the repository root.
"""
