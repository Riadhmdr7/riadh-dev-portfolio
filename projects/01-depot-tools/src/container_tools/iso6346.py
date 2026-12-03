"""Validate shipping container numbers (ISO 6346).

A container number has 11 characters, for example CSQU3054383:

    CSQ   U   305438   3
    |     |   |        +-- check digit (computed from the first 10)
    |     |   +----------- serial number, 6 digits
    |     +--------------- category: U (freight), J (detachable equipment),
    |                      Z (trailer / chassis)
    +--------------------- owner code, 3 letters
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass

NUMBER_LENGTH = 11
CATEGORY_IDS = "UJZ"

# Owner (3 letters) + category (U/J/Z) + serial (6 digits) + check digit (1 digit).
# [0-9] rather than \d: in Python \d also matches non-ASCII digits like "٣".
_FORMAT = re.compile(rf"^[A-Z]{{3}}[{CATEGORY_IDS}][0-9]{{6}}[0-9]$")

# Characters people type that are not part of the number
_SEPARATORS = re.compile(r"[\s\-]+")

WRONG_LENGTH = "wrong length"
WRONG_FORMAT = "wrong format"
WRONG_CHECK_DIGIT = "wrong check digit"


def _build_letter_values() -> dict[str, int]:
    """Letters count from 10 upwards, skipping multiples of 11 (11, 22, 33).

    A=10, B=12, C=13 ... K=21, L=23 ... U=32, V=34 ... Z=38.
    """
    values = {}
    value = 10
    for letter in string.ascii_uppercase:
        if value % 11 == 0:
            value += 1
        values[letter] = value
        value += 1
    return values


LETTER_VALUES = _build_letter_values()


def normalize(raw: str) -> str:
    """Uppercase and remove spaces / hyphens: ' csqu-305438 3' -> 'CSQU3054383'."""
    return _SEPARATORS.sub("", raw).upper()


def compute_check_digit(first_ten: str) -> int:
    """Return the check digit for the first 10 characters of a container number.

    Each character's value is multiplied by 2**position (position 0-9),
    the products are summed, then we take mod 11 and mod 10
    (so a remainder of 10 becomes 0).
    """
    first_ten = normalize(first_ten)
    if len(first_ten) != 10 or not _FORMAT.match(first_ten + "0"):
        raise ValueError(f"expected 4 letters + 6 digits, got {first_ten!r}")

    total = 0
    for position, char in enumerate(first_ten):
        value = LETTER_VALUES[char] if char.isalpha() else int(char)
        total += value * 2**position
    return total % 11 % 10


@dataclass(frozen=True)
class ValidationResult:
    raw: str  # what the user typed
    number: str  # the normalized form
    is_valid: bool
    reason: str | None = None  # WRONG_LENGTH / WRONG_FORMAT / WRONG_CHECK_DIGIT
    detail: str = ""  # human-readable explanation

    def __str__(self) -> str:
        if self.is_valid:
            return f"{self.number}: valid"
        return f"{self.raw!r}: invalid - {self.reason} ({self.detail})"


def validate(raw: str) -> ValidationResult:
    """Check a container number and explain the first problem found."""
    number = normalize(raw)

    if len(number) != NUMBER_LENGTH:
        return ValidationResult(
            raw, number, False, WRONG_LENGTH,
            f"has {len(number)} characters, expected {NUMBER_LENGTH}",
        )

    if not _FORMAT.match(number):
        return ValidationResult(
            raw, number, False, WRONG_FORMAT, _describe_format_problem(number)
        )

    expected = compute_check_digit(number[:10])
    actual = int(number[10])
    if actual != expected:
        return ValidationResult(
            raw, number, False, WRONG_CHECK_DIGIT,
            f"check digit is {actual}, expected {expected}",
        )

    return ValidationResult(raw, number, True)


def is_valid(raw: str) -> bool:
    return validate(raw).is_valid


def _describe_format_problem(number: str) -> str:
    """Say which part of an 11-character number is wrong."""
    owner, category, serial, check = number[:3], number[3], number[4:10], number[10]
    if not (owner.isascii() and owner.isalpha()):
        return f"owner code {owner!r} must be 3 letters"
    if category not in CATEGORY_IDS:
        return f"category {category!r} must be one of U, J, Z"
    if not re.fullmatch(r"[0-9]{6}", serial):
        return f"serial {serial!r} must be 6 digits"
    return f"check digit {check!r} must be a digit"
