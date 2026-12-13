"""
Profile Agent evaluation metrics.

| Metric | Scoring method |
| --- | --- |
| experience | Match records by title or company; average field-level exact matches. |
| educations | Match records by degree or subject; average field-level exact matches. |
| highlight_text | Average difflib similarity of highlights within matched experiences. |
| highlight_skills | F1 score of normalized skills within matched highlights. |
| exact_text | Fraction of extracted highlights copied exactly from resume lines. |
| languages | F1 score of normalized language code and level pairs. |
| other_skills | F1 score of normalized skill names. |
| hallucination_count | Count unique values absent from both resume and ground truth. |
| extraction | Check whether fields expected to contain data are non-empty. |
| consistency | Compare repeated outputs regardless of list order. |

Missing and extra records or highlights reduce the corresponding scores.
Exact text is not evaluated when no highlights are extracted.
"""

import re
from collections import Counter
from difflib import SequenceMatcher

FIELDS = ("experiences", "educations", "languages", "other_skills")
EXPERIENCE = ("title", "company", "start", "end")
EDUCATION = ("degree", "subject", "end")


# Normalization
def normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    return " ".join(value.split()).casefold()


# Shared Utilities
def greedy_match(expected, actual, score_fn):
    candidates = [
        (score_fn(e, a), i, j) for i, e in enumerate(expected) for j, a in enumerate(actual)
    ]
    used_e, used_a = set(), set()
    pairs = []
    for score, i, j in sorted(candidates, reverse=True):
        if not score or i in used_e or j in used_a:
            continue
        pairs.append((expected[i], actual[j], score))
        used_e.add(i)
        used_a.add(j)
    return pairs


def highlights(experiences):
    return [h for e in experiences for h in e.highlights]


# Group 1: Record Evaluation (Experiences, Educations)
def scalar_score(expected, actual):
    return float(normalize_text(expected) == normalize_text(actual))


def record_score(expected, actual, fields):
    return sum(scalar_score(getattr(expected, k), getattr(actual, k)) for k in fields) / len(fields)


def match_records(expected, actual, fields):
    def score(e, a):
        if any(
            getattr(e, k) is not None and scalar_score(getattr(e, k), getattr(a, k))
            for k in fields[:2]
        ):
            return record_score(e, a, fields)
        return 0.0

    return greedy_match(expected, actual, score)


def records_score(expected, actual, pairs):
    count = max(len(expected), len(actual))
    return sum(score for _, _, score in pairs) / count if count else 1.0


def experience_score(expected, actual):
    return records_score(expected, actual, match_records(expected, actual, EXPERIENCE))


def education_score(expected, actual):
    return records_score(expected, actual, match_records(expected, actual, EDUCATION))


# Group 2: List Evaluation (Skills, Languages)
def f1(tp, total):
    return 2 * tp / total if total else 1.0


def list_f1_score(expected, actual):
    return f1(sum((Counter(expected) & Counter(actual)).values()), len(expected) + len(actual))


def languages_score(expected, actual):
    def values(items):
        return [(normalize_text(x.code), normalize_text(x.level)) for x in items]

    return list_f1_score(values(expected), values(actual))


def skills_diff(expected, actual):
    e, a = (Counter(map(normalize_text, items)) for items in (expected, actual))
    return {
        "correct": sorted((e & a).elements()),
        "missing": sorted((e - a).elements()),
        "extra": sorted((a - e).elements()),
    }


# Group 3: Text Evaluation (Highlight Text, Exact Text)
def text_similarity(expected, actual):
    return SequenceMatcher(None, expected, actual, autojunk=False).ratio()


def match_highlights(expected, actual):
    return greedy_match(expected, actual, lambda e, a: text_similarity(e.text, a.text))


def exact_text_score(resume, actual):
    if not actual:
        return None
    lines = {
        line.strip().lstrip("-\u2022*").strip() for line in resume.splitlines() if line.strip()
    }
    return sum(h.text in lines for h in actual) / len(actual)


# Combined Highlight Evaluation (Groups 2 and 3)
def evaluate_highlights(expected, actual, experience_pairs):
    e_highlights, a_highlights = highlights(expected), highlights(actual)
    pairs = [
        p for e, a, _ in experience_pairs for p in match_highlights(e.highlights, a.highlights)
    ]
    count = max(len(e_highlights), len(a_highlights))
    total = sum(len(h.skills) for h in e_highlights + a_highlights)
    details, tp = [], 0
    for e, a, _ in pairs:
        diff = skills_diff(e.skills, a.skills)
        tp += len(diff["correct"])
        if diff["missing"] or diff["extra"]:
            details.append({"expected_text": e.text, "actual_text": a.text, **diff})
    return (sum(s for _, _, s in pairs) / count if count else 1.0, f1(tp, total), details)


# Group 4: Hallucination Evaluation (Skills, Company)
def hallucination_count(resume, expected, actual):
    def values(profile):
        return (
            [s for h in highlights(profile.experiences) for s in h.skills]
            + profile.other_skills
            + [e.company for e in profile.experiences if e.company is not None]
        )

    source = normalize_text(resume)
    expected_values = set(map(normalize_text, values(expected)))
    actual_values = set(map(normalize_text, values(actual)))

    return sum(
        v not in expected_values and not re.search(rf"(?<!\w){re.escape(v)}(?!\w)", source)
        for v in actual_values
    )


# Group 5: Extraction Evaluation (Non-empty fields)
def extraction_score(expected, actual):
    return {
        f"{k}_extracted": float(bool(getattr(actual, k))) if getattr(expected, k) else None
        for k in FIELDS
    }


# Group 6: Consistency Evaluation (All profile fields)
def canonicalize(value):
    if isinstance(value, dict):
        return {k: canonicalize(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return sorted(map(canonicalize, value), key=repr)
    return value


def consistency_score(outputs):
    if len(outputs) < 2:
        return None
    normalized = [canonicalize(p.model_dump(mode="json")) for p in outputs]
    return float(all(p == normalized[0] for p in normalized))


# Integrated Evaluation
def evaluate(resume, expected, actual):
    pairs = match_records(expected.experiences, actual.experiences, EXPERIENCE)
    text, skills, details = evaluate_highlights(expected.experiences, actual.experiences, pairs)
    other = skills_diff(expected.other_skills, actual.other_skills)
    scores = {
        "exact_text": exact_text_score(resume, highlights(actual.experiences)),
        "highlight_text": text,
        "highlight_skills": skills,
        "experience": records_score(expected.experiences, actual.experiences, pairs),
        "educations": education_score(expected.educations, actual.educations),
        "languages": languages_score(expected.languages, actual.languages),
        "other_skills": f1(
            len(other["correct"]), len(expected.other_skills) + len(actual.other_skills)
        ),
        "hallucination_count": hallucination_count(resume, expected, actual),
        **extraction_score(expected, actual),
    }
    return scores, {"other_skills": other, "highlight_skills": details}
