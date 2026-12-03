"""Tests for container_tools.iso6346.

All container numbers here are made up, except CSQU3054383, which is the
standard published example of ISO 6346.
"""

import pytest
from container_tools.iso6346 import (
    LETTER_VALUES,
    WRONG_CHECK_DIGIT,
    WRONG_FORMAT,
    WRONG_LENGTH,
    compute_check_digit,
    is_valid,
    normalize,
    validate,
)

# --- letter values -----------------------------------------------------------


def test_letter_values_skip_multiples_of_11():
    assert LETTER_VALUES["A"] == 10
    assert LETTER_VALUES["B"] == 12  # 11 skipped
    assert LETTER_VALUES["K"] == 21
    assert LETTER_VALUES["L"] == 23  # 22 skipped
    assert LETTER_VALUES["U"] == 32
    assert LETTER_VALUES["V"] == 34  # 33 skipped
    assert LETTER_VALUES["Z"] == 38
    assert not any(v % 11 == 0 for v in LETTER_VALUES.values())


# --- check digit -------------------------------------------------------------


def test_known_example_worked_by_hand():
    # C=13, S=30, Q=28, U=32, then digits 3 0 5 4 3 8, weights 1,2,4,...,512
    total = (13 * 1 + 30 * 2 + 28 * 4 + 32 * 8 + 3 * 16
             + 0 * 32 + 5 * 64 + 4 * 128 + 3 * 256 + 8 * 512)
    assert total == 6185
    assert total % 11 % 10 == 3
    assert compute_check_digit("CSQU305438") == 3


@pytest.mark.parametrize(
    "first_ten, expected",
    [
        ("TSTU000001", 4),
        ("ABCJ000001", 0),
        ("XYZZ000001", 0),
    ],
)
def test_check_digit_made_up_numbers(first_ten, expected):
    assert compute_check_digit(first_ten) == expected


@pytest.mark.parametrize("first_ten", ["TSTU000002", "TSTU000017", "XYZZ000014"])
def test_remainder_10_becomes_0(first_ten):
    # These sum to a remainder of 10 mod 11; the final mod 10 turns it into 0.
    assert compute_check_digit(first_ten) == 0


def test_check_digit_accepts_messy_input():
    assert compute_check_digit("csqu 305-438") == 3


@pytest.mark.parametrize("bad", ["", "CSQU30543", "CSQU3054383", "1SQU305438", "CSQX305438"])
def test_check_digit_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        compute_check_digit(bad)


# --- normalize ---------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    ["CSQU3054383", "csqu3054383", "CSQU 305438 3", "CSQU-305438-3",
     "  csqu 305438-3  ", "CSQU\t3054383"],
)
def test_normalize(raw):
    assert normalize(raw) == "CSQU3054383"


# --- validate: valid numbers -------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    ["CSQU3054383", "csqu3054383", "CSQU 305438 3", "CSQU-305438-3",
     "TSTU0000014", "ABCJ0000010", "XYZZ0000010", "TSTU0000020"],
)
def test_valid_numbers(raw):
    result = validate(raw)
    assert result.is_valid, result
    assert result.reason is None
    assert is_valid(raw)


def test_valid_result_keeps_raw_and_normalized():
    result = validate("csqu-305438 3")
    assert result.raw == "csqu-305438 3"
    assert result.number == "CSQU3054383"


# --- validate: wrong length --------------------------------------------------


@pytest.mark.parametrize(
    "raw", ["", "   ", "-", "CSQU305438", "CSQU30543833", "C", "CSQU 305438 3 3"]
)
def test_wrong_length(raw):
    result = validate(raw)
    assert not result.is_valid
    assert result.reason == WRONG_LENGTH


# --- validate: wrong format --------------------------------------------------


@pytest.mark.parametrize(
    "raw, part",
    [
        ("C5QU3054383", "owner"),     # digit in owner code
        ("CSQX3054383", "category"),  # X is not U/J/Z
        ("CSQ13054383", "category"),
        ("CSQU30543B3", "serial"),    # letter in serial
        ("CSQU305438X", "check digit"),
        ("CSQU.054383", "serial"),    # punctuation we don't strip
        ("ÇSQU3054383", "owner"),     # non-ASCII letter
        ("CSQU305438٣", "check digit"),  # Arabic-Indic digit three
    ],
)
def test_wrong_format(raw, part):
    result = validate(raw)
    assert not result.is_valid
    assert result.reason == WRONG_FORMAT
    assert part in result.detail


# --- validate: wrong check digit ---------------------------------------------


@pytest.mark.parametrize("last", "012456789")
def test_every_wrong_check_digit_is_caught(last):
    result = validate("CSQU305438" + last)
    assert not result.is_valid
    assert result.reason == WRONG_CHECK_DIGIT
    assert "expected 3" in result.detail


def test_swapped_digits_are_caught():
    # A common typo: two serial digits swapped.
    assert not is_valid("CSQU3045383")


# --- messages ----------------------------------------------------------------


def test_str_of_results():
    assert str(validate("csqu3054383")) == "CSQU3054383: valid"
    assert "wrong check digit" in str(validate("CSQU3054384"))
