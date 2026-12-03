from pathlib import Path

import pytest

from qualcode.analysis import co_occurrence, code_frequencies, load_dataset, quotes_for, theme_summary, top_pairs
from qualcode.cli import main
from qualcode.pseudonymise import pseudonymise_dir, pseudonymise_text
from qualcode.report import markdown_report

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def write(tmp_path, name, content):
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


@pytest.fixture
def small(tmp_path):
    codebook = write(
        tmp_path,
        "codebook.csv",
        "code,theme,description\nA,T1,first\nB,T1,second\nC,T2,third\nUNUSED,T2,never applied\n",
    )
    segments = write(
        tmp_path,
        "segments.csv",
        "participant,segment_id,text,codes\n"
        "P1,1,one,A;B\n"
        "P1,2,two,A\n"
        "P2,3,three,A;C;A\n"
        "P2,4,four,\n"
        "P3,5,five,X\n",
    )
    return load_dataset(codebook, segments)


# --- pseudonymisation -------------------------------------------------------

def test_names_replaced_whole_word_case_insensitive():
    text, report = pseudonymise_text("Anna met ANNA and Annabelle.", {"Anna": "P1"})
    assert text == "P1 met P1 and Annabelle."
    assert report.replacements["Anna"] == 2


def test_longer_names_replaced_first():
    text, _ = pseudonymise_text("Anna Maria and Anna", {"Anna": "P1", "Anna Maria": "P2"})
    assert text == "P2 and P1"


def test_contact_details_masked_before_names():
    text, report = pseudonymise_text("Write to jonas.k@example.com or call +49 151 2345 6789", {"Jonas": "X"})
    assert text == "Write to [EMAIL] or call [PHONE]"
    assert (report.emails, report.phones) == (1, 1)


def test_dates_and_short_numbers_are_kept():
    text, report = pseudonymise_text("On 2024-03-15 and 15.03.2024 I paid 120 euros in 2023.", {})
    assert "2024-03-15" in text and "15.03.2024" in text and "120" in text
    assert report.phones == 0


def test_refuses_to_overwrite_originals(tmp_path):
    with pytest.raises(ValueError):
        pseudonymise_dir(tmp_path, tmp_path, {})


def test_pseudonymise_dir(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    write(src, "a.txt", "Lena said hi")
    report = pseudonymise_dir(src, tmp_path / "out", {"Lena": "P1"})
    assert (tmp_path / "out" / "a.txt").read_text(encoding="utf-8") == "P1 said hi"
    assert report.replacements["Lena"] == 1


# --- analysis ---------------------------------------------------------------

def test_duplicate_codes_in_segment_count_once(small):
    seg3 = next(s for s in small.segments if s.segment_id == "3")
    assert seg3.codes == ["A", "C"]


def test_warnings(small):
    joined = " ".join(small.warnings)
    assert "Segment 4 (P2) has no codes" in joined
    assert "'X', which is not in the codebook" in joined
    assert "'UNUSED' is in the codebook but was never applied" in joined


def test_code_frequencies(small):
    rows = {r["code"]: r for r in code_frequencies(small)}
    assert rows["A"]["segments"] == 3 and rows["A"]["participants"] == 2
    assert rows["UNUSED"]["segments"] == 0
    assert rows["X"]["theme"] == "(not in codebook)"
    assert code_frequencies(small)[0]["code"] == "A"


def test_theme_summary(small):
    rows = {r["theme"]: r for r in theme_summary(small)}
    assert rows["T1"]["segments"] == 3
    assert rows["T1"]["participants"] == 2
    # 3 distinct participants overall
    assert rows["T1"]["participant_share"] == round(2 / 3, 2)


def test_co_occurrence_is_symmetric_with_diagonal_counts(small):
    codes, m = co_occurrence(small)
    i, j = codes.index("A"), codes.index("B")
    assert m[i][j] == m[j][i] == 1
    assert m[i][i] == 3
    assert all(m[a][b] == m[b][a] for a in range(len(codes)) for b in range(len(codes)))


def test_top_pairs(small):
    assert ("A", "B", 1) in top_pairs(small)


def test_quotes_prefer_different_participants(small):
    quotes = quotes_for(small, "A", limit=2)
    assert {q.participant for q in quotes} == {"P1", "P2"}


def test_missing_column_is_reported(tmp_path):
    cb = write(tmp_path, "cb.csv", "code,theme\nA,T\n")
    seg = write(tmp_path, "s.csv", "participant,segment_id,text,codes\n")
    with pytest.raises(ValueError, match="description"):
        load_dataset(cb, seg)


# --- end to end -------------------------------------------------------------

def test_report_on_examples():
    ds = load_dataset(EXAMPLES / "codebook.csv", EXAMPLES / "segments.csv")
    md = markdown_report(ds)
    assert md.startswith("# Coding summary")
    assert "13 coded segments from 4 participants" in md
    assert ds.warnings == []


def test_cli_summarise(tmp_path):
    code = main([
        "summarise",
        "--codebook", str(EXAMPLES / "codebook.csv"),
        "--segments", str(EXAMPLES / "segments.csv"),
        "--output-dir", str(tmp_path),
    ])
    assert code == 0
    assert {p.name for p in tmp_path.iterdir()} == {"report.md", "code_frequencies.csv", "co_occurrence.csv"}


def test_cli_strict_fails_on_warnings(tmp_path, small):
    cb = write(tmp_path, "cb.csv", "code,theme,description\nA,T,x\nB,T,y\n")
    seg = write(tmp_path, "s.csv", "participant,segment_id,text,codes\nP1,1,t,A\n")
    assert main(["summarise", "--codebook", str(cb), "--segments", str(seg), "--output-dir", str(tmp_path / "o"), "--strict"]) == 1
