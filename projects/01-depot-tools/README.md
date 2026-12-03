# 01 · depot-tools

Small, tested Python tools for the day-to-day work of a shipping container depot.
The first tool is a **container number validator** (ISO 6346) that catches typos
in container numbers before they reach the depot's records.

## Demo

```console
$ python -m container_tools CSQU3054383 "csqu 305438-4"
CSQU3054383  OK
'csqu 305438-4'  INVALID - wrong check digit (check digit is 4, expected 3)

$ python -m container_tools --csv sample_data/containers.csv
row 2: CSQU3054383  OK
row 3: TSTU0000014  OK
row 4: ABCJ0000010  OK
row 5: XYZZ0000010  OK
row 6: TSTU0000020  OK
row 7: 'TSTU0000015'  INVALID - wrong check digit (check digit is 5, expected 4)
row 8: 'CSQU3045383'  INVALID - wrong check digit (check digit is 3, expected 1)
row 9: 'CSQX3054383'  INVALID - wrong format (category 'X' must be one of U, J, Z)
row 10: 'CSQU305438'  INVALID - wrong length (has 10 characters, expected 11)
row 11: ''  INVALID - wrong length (has 0 characters, expected 11)

10 rows: 5 valid, 5 invalid
```

## Problem

Every shipping container has an 11-character ID such as `CSQU3054383`. At a
depot gate these numbers are copied by hand into registers and spreadsheets,
and typos are common: a swapped digit, an `O` written as `0`, or a missing
character. A wrong number means a container gets "lost" in the records,
charged to the wrong customer, or released by mistake.

ISO 6346 builds a **check digit** into every number, so most typos can be
caught as soon as they're typed. This tool performs that check.

## How it works

```
CSQ   U   305438   3
│     │   │        └─ check digit (computed from the first 10 characters)
│     │   └────────── serial number, 6 digits
│     └────────────── category: U freight container, J detachable equipment, Z trailer/chassis
└──────────────────── owner code, 3 letters
```

1. **Normalize:** make letters uppercase and remove spaces and hyphens, so `csqu 305438-3` becomes `CSQU3054383`.
2. **Check length**, then **format** (3 letters, U/J/Z, 6 digits, 1 digit), then the **check digit**.
   The first failure is reported as `wrong length`, `wrong format` or `wrong check digit`.
3. **Check digit:**
   - Each letter gets a value from 10 upwards, **skipping multiples of 11**:
     A=10, B=12, C=13 … K=21, L=23 … U=32, V=34 … Z=38. Digits keep their own value.
   - Multiply the value at position *i* (0–9) by 2<sup>*i*</sup> and add the results.
   - Take the sum **mod 11**, then **mod 10**, so a remainder of 10 becomes 0.

Worked example for `CSQU305438`:

| char   | C  | S  | Q   | U   | 3  | 0  | 5   | 4   | 3   | 8    |
|--------|----|----|-----|-----|----|----|-----|-----|-----|------|
| value  | 13 | 30 | 28  | 32  | 3  | 0  | 5   | 4   | 3   | 8    |
| × 2^i  | 1  | 2  | 4   | 8   | 16 | 32 | 64  | 128 | 256 | 512  |
| result | 13 | 60 | 112 | 256 | 48 | 0  | 320 | 512 | 768 | 4096 |

Sum = 6185 → 6185 mod 11 = 3 → 3 mod 10 = **3**, so the full number is `CSQU3054383`.

```
src/container_tools/
    iso6346.py     # normalize, compute_check_digit, validate
    cli.py         # command line (argparse + csv)
    __main__.py    # enables `python -m container_tools`
tests/             # 72 pytest tests
sample_data/       # made-up example files only
```

## Run it

You need Python 3.11 or newer. The tools use only the standard library.

```bash
cd projects/01-depot-tools
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt   # pytest, for the tests
pip install -e .                  # makes `container_tools` importable from anywhere

python -m container_tools CSQU3054383
python -m container_tools --csv sample_data/containers.csv
python -m container_tools --csv my_file.csv --column container   # different column name
pytest
```

`pip install -e .` also adds a `check-container` command as a shortcut for `python -m container_tools`.
Some locked-down Windows machines block that launcher; `python -m` always works.

- **CSV files:** the first row must be a header. The default column is `container_no`.
  Row numbers in the output match the rows in Excel, and files saved as "CSV UTF-8" from Excel work as they are.
- **Exit codes:** `0` all valid, `1` at least one invalid, `2` usage or file error.
  Scripts can use these to stop when a number is invalid.

From Python:

```python
from container_tools.iso6346 import compute_check_digit, validate

compute_check_digit("CSQU305438")   # 3
result = validate("csqu-305438-4")
result.is_valid                     # False
result.reason                       # 'wrong check digit'
result.detail                       # 'check digit is 4, expected 3'
```

## What I learned

- **Tests as a specification.** I worked the standard example out by hand in a test,
  then added edge cases: a remainder of 10 becoming 0, every wrong check digit,
  swapped digits and messy input.
- **Unicode surprises.** In Python, `\d` matches *any* Unicode digit, including
  Arabic-Indic digits like `٣`. Those would have passed as valid. Using `[0-9]`
  fixes it, and a test now covers it.
- **Real-world CSV files.** Excel's "CSV UTF-8" starts the file with an invisible
  character (a BOM), which breaks the header name unless the file is read with `utf-8-sig`.
  Short rows, empty files and files that aren't UTF-8 each need a clear error message.
- **Designing a CLI for other programs.** Meaningful exit codes, errors on stderr,
  and output with row numbers a human can find in a spreadsheet.

## Next steps

- [x] **Container number validator**: ISO 6346 check digit, CLI and CSV support
- [ ] **Storage fee calculator**: days in the depot × daily rate, with free days and tiered rates
- [ ] **CSV cleaner**: fix common typos, normalize numbers, flag duplicates in gate-in/gate-out sheets
- [ ] **Container register**: a simple database of containers in the yard (in, out, status, location)
- [ ] **Reports**: daily stock, dwell time and monthly fee summaries

## Data

All data here is made up for testing, except `CSQU3054383`, which is the standard
published ISO 6346 example. Real depot data is never committed.
