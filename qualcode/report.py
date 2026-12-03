"""Writes analysis results as a Markdown report and CSV files."""

from __future__ import annotations

import csv
from pathlib import Path

from .analysis import Dataset, co_occurrence, code_frequencies, quotes_for, theme_summary, top_pairs


def _md_table(rows: list[dict], columns: list[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for r in rows:
        lines.append("| " + " | ".join(str(r[c]) for c in columns) + " |")
    return "\n".join(lines)


def markdown_report(ds: Dataset, quotes_per_code: int = 2) -> str:
    participants = sorted({s.participant for s in ds.segments})
    out = [
        "# Coding summary",
        "",
        f"{len(ds.segments)} coded segments from {len(participants)} participants, "
        f"{len(ds.codebook)} codes in the codebook.",
        "",
        "Counts describe how often a code was applied. They support, but do not replace, "
        "the researcher's interpretation of the data.",
        "",
        "## Themes",
        "",
        _md_table(theme_summary(ds), ["theme", "codes", "segments", "participants", "participant_share"]),
        "",
        "## Codes",
        "",
        _md_table(code_frequencies(ds), ["code", "theme", "segments", "participants"]),
        "",
        "## Codes that often appear together",
        "",
    ]
    pairs = top_pairs(ds)
    if pairs:
        out += [f"- **{a}** + **{b}**: {n} segment{'' if n == 1 else 's'}" for a, b, n in pairs]
    else:
        out.append("No segment carries more than one code.")
    out += ["", "## Example quotes", ""]
    for row in code_frequencies(ds):
        quotes = quotes_for(ds, row["code"], quotes_per_code)
        if not quotes:
            continue
        out.append(f"### {row['code']}")
        out.append("")
        for q in quotes:
            out.append(f"> {q.text} — {q.participant}")
            out.append("")
    if ds.warnings:
        out += ["## Data checks", ""] + [f"- {w}" for w in ds.warnings] + [""]
    return "\n".join(out).rstrip() + "\n"


def write_outputs(ds: Dataset, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []

    path = out / "report.md"
    path.write_text(markdown_report(ds), encoding="utf-8")
    written.append(path)

    path = out / "code_frequencies.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code", "theme", "segments", "participants"])
        w.writeheader()
        w.writerows(code_frequencies(ds))
    written.append(path)

    path = out / "co_occurrence.csv"
    codes, matrix = co_occurrence(ds)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", *codes])
        for code, row in zip(codes, matrix):
            w.writerow([code, *row])
    written.append(path)
    return written
