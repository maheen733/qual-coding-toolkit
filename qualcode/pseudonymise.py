"""Pseudonymise interview transcripts before analysis or sharing.

Two kinds of replacement are applied:

1. Names (and other identifiers such as employers or cities) listed in a
   mapping file are replaced with the chosen pseudonym, matching whole words,
   case-insensitively.
2. E-mail addresses and phone numbers are masked automatically, because they
   are easy to miss when reading a long transcript.

The function returns a report of what was replaced so the researcher can
check the result instead of trusting it blindly.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
# International or local numbers with at least 7 digits, allowing spaces,
# dashes, slashes, dots and brackets between digit groups.
PHONE_RE = re.compile(r"(?<!\w)(?:\+|00)?\d[\d\s\-/().]{5,}\d(?!\w)")
# Dates such as 2024-03-15 or 15.03.2024 look like numbers but must stay readable.
DATE_RE = re.compile(r"^(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[./-]\d{1,2}[./-]\d{2,4})$")


@dataclass
class Report:
    replacements: Counter = field(default_factory=Counter)
    emails: int = 0
    phones: int = 0

    def merge(self, other: "Report") -> None:
        self.replacements.update(other.replacements)
        self.emails += other.emails
        self.phones += other.phones


def load_mapping(path: str | Path) -> dict[str, str]:
    """Reads a CSV with the columns `original` and `pseudonym`."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = {"original", "pseudonym"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"mapping file is missing column(s): {', '.join(sorted(missing))}")
        mapping = {}
        for row in reader:
            original = row["original"].strip()
            if original:
                mapping[original] = row["pseudonym"].strip()
    return mapping


def _digit_count(s: str) -> int:
    return sum(ch.isdigit() for ch in s)


def pseudonymise_text(text: str, mapping: dict[str, str]) -> tuple[str, Report]:
    report = Report()

    # Contact details first, so a name inside an e-mail address does not
    # break the address apart before it can be masked.
    text, report.emails = EMAIL_RE.subn("[EMAIL]", text)

    def mask_phone(m: re.Match) -> str:
        if _digit_count(m.group(0)) >= 7 and not DATE_RE.match(m.group(0).strip()):
            report.phones += 1
            return "[PHONE]"
        return m.group(0)

    text = PHONE_RE.sub(mask_phone, text)

    # Longest names first so "Anna Maria" is replaced before "Anna".
    for original in sorted(mapping, key=len, reverse=True):
        pattern = re.compile(rf"(?<!\w){re.escape(original)}(?!\w)", re.IGNORECASE)
        text, n = pattern.subn(mapping[original], text)
        if n:
            report.replacements[original] += n
    return text, report


def pseudonymise_dir(src: str | Path, dest: str | Path, mapping: dict[str, str]) -> Report:
    """Pseudonymises every .txt file in `src` and writes it to `dest`."""
    src, dest = Path(src), Path(dest)
    if src.resolve() == dest.resolve():
        raise ValueError("output directory must differ from input directory, so originals are never overwritten")
    dest.mkdir(parents=True, exist_ok=True)
    total = Report()
    for path in sorted(src.glob("*.txt")):
        out, report = pseudonymise_text(path.read_text(encoding="utf-8"), mapping)
        (dest / path.name).write_text(out, encoding="utf-8")
        total.merge(report)
    return total
