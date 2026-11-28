"""Unit tests for the ID lookup contract.

Covers the semantics documented in README.md: case-insensitive matching,
preserved leading zeros, blank/non-numeric Result values collapsing to 0
(not selected), and first-row-wins for duplicate IDs.
"""

import pytest

from result_checker.data import load_results, results_data
from result_checker.server import lookup_result


# --- Against the bundled example data (loaded at import) -------------------


@pytest.mark.parametrize(
    "student_id, expected",
    [
        ("DEMO001", 1),   # pass
        ("DEMO004", 1),   # stored lower-case in the CSV -> case-insensitive
        ("000105", 1),    # leading zeros survive because IDs are text
        ("DEMO006", 0),   # explicit fail
        ("DEMO011", 0),   # blank Result coerces to 0
        ("DEMO012", 0),   # non-numeric Result ("pending") coerces to 0
        ("424242", None), # unknown ID
    ],
)
def test_lookup_result(student_id: str, expected: int | None) -> None:
    assert lookup_result(student_id) == expected


def test_example_index_is_normalised() -> None:
    # The lower-case "demo004" row must be indexed upper-case, matching the
    # server's .strip().upper() normalisation of user input.
    assert "DEMO004" in results_data.index


# --- Loader behaviour with custom CSVs --------------------------------------


def _write_csv(tmp_path, rows: list[str]) -> str:
    path = tmp_path / "result.csv"
    path.write_text("StudentID,Result\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return str(path)


def test_loader_normalises_and_coerces(tmp_path, monkeypatch) -> None:
    import result_checker.data as data_mod

    monkeypatch.setattr(
        data_mod,
        "CSV_FILE_PATH",
        _write_csv(tmp_path, ["  abc123 ,1", "  000042 ,", "zzz,weird"]),
    )
    df = load_results()
    assert list(df.index) == ["ABC123", "000042", "ZZZ"]
    assert list(df["Result"]) == [1, 0, 0]
    assert str(df["Result"].dtype) == "int64"


def test_loader_duplicate_ids_first_row_wins(tmp_path, monkeypatch) -> None:
    import result_checker.data as data_mod
    import result_checker.server as server_mod

    monkeypatch.setattr(
        data_mod,
        "CSV_FILE_PATH",
        _write_csv(tmp_path, ["DUP001,1", "DUP001,0"]),
    )
    # Replace both the loader's path and the server's module-level frame so
    # lookup_result() exercises its duplicate-row branch (.loc -> DataFrame).
    monkeypatch.setattr(server_mod, "results_data", load_results())
    assert lookup_result("DUP001") == 1


def test_loader_fails_fast_on_missing_file(tmp_path, monkeypatch) -> None:
    import result_checker.data as data_mod

    monkeypatch.setattr(data_mod, "CSV_FILE_PATH", tmp_path / "nope.csv")
    with pytest.raises(RuntimeError, match="Cannot read results CSV"):
        load_results()


def test_loader_fails_fast_on_empty_file(tmp_path, monkeypatch) -> None:
    import result_checker.data as data_mod

    monkeypatch.setattr(
        data_mod, "CSV_FILE_PATH", _write_csv(tmp_path, [])
    )
    with pytest.raises(RuntimeError, match="no records"):
        load_results()


def test_loader_fails_fast_on_wrong_header(tmp_path, monkeypatch) -> None:
    import result_checker.data as data_mod

    path = tmp_path / "result.csv"
    path.write_text("id,status\nA,1\n", encoding="utf-8")
    monkeypatch.setattr(data_mod, "CSV_FILE_PATH", path)
    with pytest.raises(RuntimeError, match="Cannot read results CSV"):
        load_results()


def test_loader_accepts_utf8_bom(tmp_path, monkeypatch) -> None:
    # Excel's "CSV UTF-8" export prepends a BOM. Modern pandas strips it,
    # so such files load fine -- verified so the tutorial's Excel warning
    # stays about content mangling, not encoding.
    import result_checker.data as data_mod

    path = tmp_path / "result.csv"
    path.write_bytes(b"\xef\xbb\xbfStudentID,Result\nA,1\n")
    monkeypatch.setattr(data_mod, "CSV_FILE_PATH", path)
    df = load_results()
    assert "A" in df.index
    assert df.loc["A", "Result"] == 1
