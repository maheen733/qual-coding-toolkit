"""Summaries of a coded qualitative dataset.

Input format
------------
codebook.csv   columns: code, theme, description
segments.csv   columns: participant, segment_id, text, codes
               `codes` holds one or more code names separated by ";"

The summaries are descriptive aids for a researcher's own interpretation
(for example during Reflexive Thematic Analysis). Counts show how often a
code was applied, not how important it is.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path


@dataclass
class Segment:
    participant: str
    segment_id: str
    text: str
    codes: list[str]


@dataclass
class Dataset:
    codebook: dict[str, dict]          # code -> {"theme": ..., "description": ...}
    segments: list[Segment]
    warnings: list[str] = field(default_factory=list)


def _read_csv(path: str | Path, required: set[str]) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{Path(path).name} is missing column(s): {', '.join(sorted(missing))}")
        return list(reader)


def load_dataset(codebook_path: str | Path, segments_path: str | Path) -> Dataset:
    codebook = {}
    warnings = []
    for row in _read_csv(codebook_path, {"code", "theme", "description"}):
        code = row["code"].strip()
        if not code:
            continue
        if code in codebook:
            warnings.append(f"Code '{code}' appears more than once in the codebook.")
        codebook[code] = {"theme": row["theme"].strip() or "(no theme)", "description": row["description"].strip()}

    segments = []
    for row in _read_csv(segments_path, {"participant", "segment_id", "text", "codes"}):
        codes = [c.strip() for c in row["codes"].split(";") if c.strip()]
        # keep order, drop duplicates within a segment
        codes = list(dict.fromkeys(codes))
        seg = Segment(row["participant"].strip(), row["segment_id"].strip(), row["text"].strip(), codes)
        if not codes:
            warnings.append(f"Segment {seg.segment_id} ({seg.participant}) has no codes.")
        for c in codes:
            if c not in codebook:
                warnings.append(f"Segment {seg.segment_id} uses code '{c}', which is not in the codebook.")
        segments.append(seg)

    used = {c for s in segments for c in s.codes}
    for code in codebook:
        if code not in used:
            warnings.append(f"Code '{code}' is in the codebook but was never applied.")

    return Dataset(codebook, segments, warnings)


def code_frequencies(ds: Dataset) -> list[dict]:
    """Per code: number of segments and number of distinct participants, sorted by segments."""
    seg_count = Counter()
    participants = defaultdict(set)
    for s in ds.segments:
        for c in s.codes:
            seg_count[c] += 1
            participants[c].add(s.participant)
    rows = []
    for code in set(ds.codebook) | set(seg_count):
        rows.append(
            {
                "code": code,
                "theme": ds.codebook.get(code, {}).get("theme", "(not in codebook)"),
                "segments": seg_count[code],
                "participants": len(participants[code]),
            }
        )
    rows.sort(key=lambda r: (-r["segments"], r["code"]))
    return rows


def theme_summary(ds: Dataset) -> list[dict]:
    """Per theme: codes it contains, segments touching it, participants touching it."""
    theme_codes = defaultdict(set)
    for code, meta in ds.codebook.items():
        theme_codes[meta["theme"]].add(code)
    rows = []
    total_participants = len({s.participant for s in ds.segments}) or 1
    for theme, codes in theme_codes.items():
        segs = [s for s in ds.segments if codes & set(s.codes)]
        people = {s.participant for s in segs}
        rows.append(
            {
                "theme": theme,
                "codes": len(codes),
                "segments": len(segs),
                "participants": len(people),
                "participant_share": round(len(people) / total_participants, 2),
            }
        )
    rows.sort(key=lambda r: (-r["participants"], -r["segments"], r["theme"]))
    return rows


def co_occurrence(ds: Dataset) -> tuple[list[str], list[list[int]]]:
    """Symmetric matrix of how often two codes were applied to the same segment.

    The diagonal holds the number of segments for each code.
    """
    codes = sorted({c for s in ds.segments for c in s.codes})
    index = {c: i for i, c in enumerate(codes)}
    matrix = [[0] * len(codes) for _ in codes]
    for s in ds.segments:
        for c in s.codes:
            matrix[index[c]][index[c]] += 1
        for a, b in combinations(sorted(s.codes), 2):
            matrix[index[a]][index[b]] += 1
            matrix[index[b]][index[a]] += 1
    return codes, matrix


def top_pairs(ds: Dataset, n: int = 5) -> list[tuple[str, str, int]]:
    codes, m = co_occurrence(ds)
    pairs = [(codes[i], codes[j], m[i][j]) for i in range(len(codes)) for j in range(i + 1, len(codes)) if m[i][j]]
    pairs.sort(key=lambda p: (-p[2], p[0], p[1]))
    return pairs[:n]


def quotes_for(ds: Dataset, code: str, limit: int = 3) -> list[Segment]:
    """Example segments for a code, at most one per participant first, to avoid one voice dominating."""
    seen = set()
    first, rest = [], []
    for s in ds.segments:
        if code in s.codes:
            (rest if s.participant in seen else first).append(s)
            seen.add(s.participant)
    return (first + rest)[:limit]
