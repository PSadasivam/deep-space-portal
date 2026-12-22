"""ADR-007: the US English checker flags UK forms and day-first dates, and respects its exceptions."""
import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    'check_us_english', Path(__file__).resolve().parent.parent / 'scripts' / 'check_us_english.py')
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)


def found(text):
    return [(word, us) for _, word, us in checker.scan_text(text)]


def test_flags_uk_spellings_and_day_first_dates():
    assert found('The colour of the labelled centre.') == [
        ('colour', 'color'), ('labelled', 'label-'), ('centre', 'center')]
    assert found('Launched on 5&nbsp;September 1977, crossed on 18 Nov.') == [
        ('5 September 1977', 'September 5, 1977'), ('18 Nov', 'Nov 18')]


def test_accepts_us_forms_and_documented_exceptions():
    assert found('The color of the labeled center, analyzed on December 22, 2026.') == []
    assert found('Two analyses were published.') == []
    assert found('Published in Monthly Notices of the Royal Astronomical Society.') == []
    assert found('"Look again at that colour." <!-- us-english: ignore -->') == []
    assert found('text-align: center; 24 hours; may 5') == []


def test_python_files_check_prose_but_not_identifiers():
    source = 'centre = colour  # the colour bar\nrow["pericentre"]  # us-english: ignore\n"""Labelled axes."""\n'
    assert [(n, w) for n, w, _ in checker.scan_python(source)] == [(1, 'colour'), (3, 'Labelled')]


def test_notebooks_check_cell_sources_not_saved_outputs():
    nb = {'cells': [
        {'cell_type': 'markdown', 'source': ['A labelled chart.']},
        {'cell_type': 'code', 'source': ['colour = 1  # grey\n'], 'outputs': [{'text': ['colour\n']}]},
    ]}
    assert [(where, w) for where, w, _ in checker.scan_notebook(json.dumps(nb))] == [
        ('cell 1 line 1', 'labelled'), ('cell 2 line 1', 'grey')]
