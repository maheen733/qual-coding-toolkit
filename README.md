# qualcode – helpers for qualitative interview analysis

A small, dependency-free Python command-line tool for two chores that come up in every interview study:

1. **Pseudonymising transcripts** before analysis or sharing with a supervisor.
2. **Summarising a coded dataset**: how often each code and theme was applied, by how many participants, which codes co-occur, and representative quotes per code, plus data checks that catch typos in code names.

It does not do the coding itself. Coding stays with the researcher (in a spreadsheet, MAXQDA, ATLAS.ti, or on paper); `qualcode` reads the exported result.

## Why

When coding interviews in a spreadsheet, small problems pile up: a code spelled two ways, a code that was defined but never used, a segment left uncoded, or a theme that rests on one talkative participant. `qualcode` makes those visible and produces a quick overview to support writing up the analysis.

**A note on numbers.** In Reflexive Thematic Analysis, themes are built through interpretation, not counted into existence, and Braun & Clarke argue against inter-coder reliability scores for this approach ([Braun & Clarke 2006](https://doi.org/10.1191/1478088706qp063oa); Braun & Clarke 2021, *Qualitative Research in Psychology* 18(3)). This tool therefore reports descriptive counts only (no kappa, no "importance" ranking), and the participant column helps check whether a theme is shared across people or carried by one voice.

## Install

Python 3.10 or newer. No third-party packages are needed to run it.

```bash
git clone https://github.com/maheen733/qual-coding-toolkit.git
cd qual-coding-toolkit
pip install -e ".[dev]"     # installs the `qualcode` command and pytest
```

You can also run it without installing: `python -m qualcode ...`

## Usage

### 1. Pseudonymise transcripts

```bash
qualcode pseudonymise examples/transcripts examples/transcripts_pseudonymised \
  --mapping examples/name_mapping.csv
```

`name_mapping.csv` lists every identifier to replace:

```csv
original,pseudonym
Lena Hoffmann,P05
Lena,P05
Bosch,[EMPLOYER]
```

- Names are matched as whole words and case-insensitively; longer names are replaced first ("Lena Hoffmann" before "Lena").
- E-mail addresses and phone numbers are masked automatically as `[EMAIL]` and `[PHONE]`. Dates such as `2024-03-15` are left alone.
- The input folder is never overwritten, and the command prints what it replaced so you can check it.

Before → after ([example](examples/transcripts_pseudonymised/interview_P05.txt)):

```
Lena Hoffmann: Sure, I'm Lena, I work at Bosch in Stuttgart.
P05: Sure, I'm P05, I work at [EMPLOYER] in Stuttgart.
```

Automatic replacement cannot catch indirect identifiers (a rare job title, a small town, a described event). Always read the output once.

### 2. Summarise a coded dataset

```bash
qualcode summarise --codebook examples/codebook.csv --segments examples/segments.csv \
  --output-dir examples/output
```

Input files:

| File | Columns |
| --- | --- |
| `codebook.csv` | `code`, `theme`, `description` |
| `segments.csv` | `participant`, `segment_id`, `text`, `codes` (several codes separated by `;`) |

Output (see [`examples/output/`](examples/output)):

- `report.md`: theme table, code table, most frequent code pairs, example quotes per code (spread across participants first) and data-check warnings
- `code_frequencies.csv`: segments and participants per code
- `co_occurrence.csv`: code × code matrix of how often two codes were applied to the same segment

Add `--strict` to exit with status 1 when the data checks find a problem, which is useful before sharing a dataset.

## Example data

The files in `examples/` are **invented** for demonstration: a small fictional dataset on how people verify strangers they meet online. They are not taken from any real study.

## Tests

```bash
pytest -q
```

17 tests cover name and contact-detail replacement, date handling, protection of original files, frequency and theme counts, the co-occurrence matrix, data-check warnings and the CLI. GitHub Actions runs them on Python 3.10 and 3.12.

## Project structure

```
qualcode/pseudonymise.py   name mapping, e-mail/phone masking
qualcode/analysis.py       loading, validation, frequencies, themes, co-occurrence, quotes
qualcode/report.py         Markdown and CSV output
qualcode/cli.py            command-line interface
tests/                     pytest suite
examples/                  fictional demo data and generated output
```

## License

MIT
