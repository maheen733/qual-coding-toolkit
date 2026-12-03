"""Command-line interface: `qualcode pseudonymise ...` and `qualcode summarise ...`."""

from __future__ import annotations

import argparse
import sys

from .analysis import load_dataset
from .pseudonymise import load_mapping, pseudonymise_dir
from .report import write_outputs


def _pseudonymise(args: argparse.Namespace) -> int:
    mapping = load_mapping(args.mapping)
    report = pseudonymise_dir(args.input_dir, args.output_dir, mapping)
    print(f"Wrote pseudonymised transcripts to {args.output_dir}")
    for original, n in sorted(report.replacements.items()):
        print(f"  replaced '{original}' {n}x")
    print(f"  masked {report.emails} e-mail address(es) and {report.phones} phone number(s)")
    print("Please read the output once yourself: automatic pseudonymisation can miss indirect identifiers.")
    return 0


def _summarise(args: argparse.Namespace) -> int:
    ds = load_dataset(args.codebook, args.segments)
    for path in write_outputs(ds, args.output_dir):
        print(f"Wrote {path}")
    if ds.warnings:
        print(f"{len(ds.warnings)} data check warning(s); see the end of report.md", file=sys.stderr)
        if args.strict:
            return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="qualcode", description="Small helpers for qualitative interview analysis.")
    sub = p.add_subparsers(dest="command", required=True)

    ps = sub.add_parser("pseudonymise", help="replace names and mask contact details in .txt transcripts")
    ps.add_argument("input_dir")
    ps.add_argument("output_dir")
    ps.add_argument("--mapping", required=True, help="CSV with columns original,pseudonym")
    ps.set_defaults(func=_pseudonymise)

    sm = sub.add_parser("summarise", help="code/theme summaries, co-occurrence matrix and quote report")
    sm.add_argument("--codebook", required=True)
    sm.add_argument("--segments", required=True)
    sm.add_argument("--output-dir", default="output")
    sm.add_argument("--strict", action="store_true", help="exit with status 1 if data checks find problems")
    sm.set_defaults(func=_summarise)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
