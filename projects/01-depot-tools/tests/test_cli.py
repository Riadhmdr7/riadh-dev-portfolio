"""Tests for the command line. All data is made up."""

from pathlib import Path

import pytest
from container_tools.cli import EXIT_ERROR, EXIT_INVALID, EXIT_OK, main

SAMPLE_CSV = Path(__file__).parent.parent / "sample_data" / "containers.csv"


def write_csv(tmp_path, text, encoding="utf-8"):
    path = tmp_path / "input.csv"
    path.write_text(text, encoding=encoding)
    return path


# --- single numbers ----------------------------------------------------------


def test_single_valid_number(capsys):
    assert main(["CSQU3054383"]) == EXIT_OK
    assert "CSQU3054383  OK" in capsys.readouterr().out


def test_single_invalid_number_says_why(capsys):
    assert main(["CSQU3054384"]) == EXIT_INVALID
    out = capsys.readouterr().out
    assert "INVALID" in out
    assert "wrong check digit" in out


def test_messy_number_in_one_argument(capsys):
    assert main(["csqu 305438-3"]) == EXIT_OK


def test_several_numbers_one_invalid(capsys):
    assert main(["CSQU3054383", "CSQU305438"]) == EXIT_INVALID
    out = capsys.readouterr().out
    assert "OK" in out
    assert "wrong length" in out


# --- usage errors ------------------------------------------------------------


def test_no_arguments_is_an_error(capsys):
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == EXIT_ERROR


def test_numbers_and_csv_together_is_an_error(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["CSQU3054383", "--csv", str(SAMPLE_CSV)])
    assert exc.value.code == EXIT_ERROR


# --- CSV ---------------------------------------------------------------------


def test_sample_csv(capsys):
    assert main(["--csv", str(SAMPLE_CSV)]) == EXIT_INVALID
    out = capsys.readouterr().out
    assert "row 2: CSQU3054383  OK" in out
    assert "10 rows: 5 valid, 5 invalid" in out


def test_csv_all_valid(tmp_path, capsys):
    path = write_csv(tmp_path, "container_no\nCSQU3054383\ntstu-000001-4\n")
    assert main(["--csv", str(path)]) == EXIT_OK
    assert "2 rows: 2 valid, 0 invalid" in capsys.readouterr().out


def test_csv_reports_spreadsheet_row_numbers(tmp_path, capsys):
    path = write_csv(tmp_path, "container_no\nCSQU3054383\nBAD\n")
    main(["--csv", str(path)])
    out = capsys.readouterr().out
    assert "row 2: CSQU3054383  OK" in out
    assert "row 3: 'BAD'  INVALID - wrong length" in out


def test_csv_custom_column(tmp_path, capsys):
    path = write_csv(tmp_path, "id,container\n1,CSQU3054383\n")
    assert main(["--csv", str(path), "--column", "container"]) == EXIT_OK


def test_csv_missing_column(tmp_path, capsys):
    path = write_csv(tmp_path, "id,container\n1,CSQU3054383\n")
    assert main(["--csv", str(path)]) == EXIT_ERROR
    err = capsys.readouterr().err
    assert "'container_no' not found" in err
    assert "id, container" in err


def test_csv_short_row_counts_as_empty(tmp_path, capsys):
    path = write_csv(tmp_path, "id,container_no\n1\n")
    assert main(["--csv", str(path)]) == EXIT_INVALID
    assert "wrong length" in capsys.readouterr().out


def test_csv_with_excel_bom(tmp_path, capsys):
    # Excel's "CSV UTF-8" adds a BOM; without utf-8-sig the header would
    # be read as "﻿container_no" and the column would not be found.
    path = write_csv(tmp_path, "container_no\nCSQU3054383\n", encoding="utf-8-sig")
    assert main(["--csv", str(path)]) == EXIT_OK


def test_csv_header_only(tmp_path, capsys):
    path = write_csv(tmp_path, "container_no\n")
    assert main(["--csv", str(path)]) == EXIT_OK
    assert "0 rows" in capsys.readouterr().out


def test_csv_empty_file(tmp_path, capsys):
    path = write_csv(tmp_path, "")
    assert main(["--csv", str(path)]) == EXIT_ERROR
    assert "empty" in capsys.readouterr().err


def test_csv_file_not_found(tmp_path, capsys):
    assert main(["--csv", str(tmp_path / "nope.csv")]) == EXIT_ERROR
    assert "not found" in capsys.readouterr().err


def test_csv_not_utf8(tmp_path, capsys):
    path = tmp_path / "latin1.csv"
    path.write_bytes("container_no,notes\nCSQU3054383,d\xe9p\xf4t\n".encode("latin-1"))
    assert main(["--csv", str(path)]) == EXIT_ERROR
    assert "UTF-8" in capsys.readouterr().err
