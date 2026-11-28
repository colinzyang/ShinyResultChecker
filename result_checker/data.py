"""CSV loading for the Interview Result Checker.

The results table is read exactly once, at import time, into the module-level
``results_data`` DataFrame. The server only ever *reads* that frame, so edits
to the CSV require a server restart (or redeploy) to take effect.
"""

import pandas as pd

from .config import CSV_FILE_PATH


def load_results() -> pd.DataFrame:
    """Read the results CSV into a DataFrame indexed by normalised StudentID.

    The loading contract, kept identical to the original single-file app:

    * ``dtype={"StudentID": str}`` -- IDs are text. Without this, pandas
      would turn all-digit IDs into integers, silently dropping leading
      zeros and breaking the index lookup (see the ``000105`` example row).
    * IDs are trimmed and upper-cased, so lookups match case-insensitively.
      The server must normalise user input the same way.
    * ``Result`` becomes an int where ``1`` means "passed" and anything
      else -- including blanks and non-numeric junk, which are coerced to
      ``0`` -- means "not selected".

    Raises RuntimeError if the file is missing, unreadable, malformed, or
    contains no records. Failing to start is deliberate: a results file that
    silently loads as "no data" would tell every student "ID Not Found" on
    announcement day, which is the worst possible failure mode for this app.
    """
    try:
        df = pd.read_csv(
            CSV_FILE_PATH,
            usecols=["StudentID", "Result"],
            dtype={"StudentID": str},
        )
    except Exception as exc:
        print(f"CRITICAL ERROR LOADING DATA: {exc}")
        raise RuntimeError(
            f"Cannot read results CSV at {CSV_FILE_PATH}: {exc}"
        ) from exc

    # Normalise IDs: trim whitespace and fold case, so "demo001" and
    # "DEMO001" refer to the same student.
    df["StudentID"] = df["StudentID"].str.strip().str.upper()

    # Normalise results: only a numeric 1 means "passed"; anything else
    # (blank, "pending", "yes", ...) collapses to 0 = "not selected".
    df["Result"] = pd.to_numeric(df["Result"], errors="coerce").fillna(0).astype(int)

    if df.empty:
        print("CRITICAL ERROR LOADING DATA: no result records found.")
        raise RuntimeError(
            f"Results CSV at {CSV_FILE_PATH} contains no records; "
            "add rows (keep the StudentID,Result header) and restart."
        )

    # Index by ID so the server can do O(1) membership and value lookups.
    df.set_index("StudentID", inplace=True)

    print(f"DEBUG: Loaded {len(df)} records from {CSV_FILE_PATH}")
    return df


# Loaded once at import time and shared read-only by every session. A broken
# results file stops the app at startup rather than mis-serving lookups.
results_data = load_results()
