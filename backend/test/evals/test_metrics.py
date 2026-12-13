from types import SimpleNamespace as Record

import pytest

from evals.profile.metrics import (
    consistency_score,
    education_score,
    evaluate,
    exact_text_score,
    experience_score,
    hallucination_count,
    languages_score,
    list_f1_score,
    match_highlights,
    scalar_score,
    skills_diff,
)
from evals.profile.run import ACCURACY_METRICS, failed_run_scores


def profile(experiences=(), skills=()):
    return Record(
        experiences=list(experiences), educations=[], languages=[], other_skills=list(skills)
    )


def experience(company, highlights=()):
    return Record(
        title="Analyst", company=company, start="2020", end=None, highlights=list(highlights)
    )


def test_exact_and_f1():
    assert scalar_score(" Python ", "python") == 1
    assert list_f1_score([], []) == 1
    assert list_f1_score(["a", "a"], ["a"]) == pytest.approx(2 / 3)
    assert skills_diff(["Python", "SQL"], ["python", "Java"]) == {
        "correct": ["python"],
        "missing": ["sql"],
        "extra": ["java"],
    }


def test_records():
    e = experience("A")
    a = Record(title="Developer", company="B", start="2020", end=None)
    assert experience_score([e], [a]) == 0
    assert experience_score([e], [experience("B")]) == 0.75
    degree = Record(degree="B.Sc.", subject="CS", end="2020")
    assert education_score(
        [degree], [Record(degree="B.Sc.", subject="CS", end="2021")]
    ) == pytest.approx(2 / 3)


def test_highlights():
    a = Record(text="Used Python.", skills=["Python"])
    b = Record(text="Used SQL.", skills=["SQL"])
    assert all(s == 1 for _, _, s in match_highlights([a, b], [b, a]))
    assert exact_text_score("\u2022 Used Python.", [a]) == 1
    assert exact_text_score("", []) is None
    scores, _ = evaluate("Used Python.", profile([experience("A", [a])]), profile())
    assert scores["highlight_text"] == scores["highlight_skills"] == 0
    assert scores["experiences_extracted"] == 0
    scores, _ = evaluate(
        "Used Python.", profile([experience("A", [a])]), profile([experience("B", [a])])
    )
    # Same title is a valid partial match under the current identity rule.
    assert scores["experience"] == 0.75


@pytest.mark.parametrize(
    "source,skill,count",
    [
        ("JavaScript", "Java", 1),
        ("Python", "Python", 0),
        ("GitHub", "Git", 1),
        ("PostgreSQL", "SQL", 1),
    ],
)
def test_hallucination(source, skill, count):
    assert hallucination_count(source, profile(), profile(skills=[skill])) == count


def test_languages():
    assert (
        languages_score([Record(code="en", level="fluent")], [Record(code="en", level="good")]) == 0
    )


def test_consistency():
    def output(skills):
        return Record(model_dump=lambda **_: {"other_skills": skills})

    assert consistency_score([output(["a", "b"]), output(["b", "a"])]) == 1
    assert consistency_score([output(["a"]), output(["b"])]) == 0
    assert consistency_score([output([])]) is None


def test_hallucination_expected_values():
    expected = profile(skills=["Microsoft Excel"])
    actual = profile(skills=["Microsoft Excel", "Tableau"])

    assert hallucination_count("Built Excel trackers", expected, actual) == 1


def test_hallucination_perfect_output():
    expected = profile(skills=["Microsoft Excel"])

    assert hallucination_count("Built Excel trackers", expected, expected) == 0


def test_failed_run_scores():
    expected = profile(
        experiences=[experience("A")],
        skills=["Python"],
    )
    scores = failed_run_scores(expected)

    assert all(scores[k] == 0 for k in ACCURACY_METRICS)
    assert scores["hallucination_count"] == 0
    assert scores["experiences_extracted"] == 0
    assert scores["other_skills_extracted"] == 0
    assert scores["educations_extracted"] is None
    assert scores["languages_extracted"] is None
