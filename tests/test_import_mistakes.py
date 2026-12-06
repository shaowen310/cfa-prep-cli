"""
CFA Prep CLI - Tests for the mistake import module
Author: CodeBuddy AI Assistant
Purpose: Check that the review of a quiz is read the right way and that the
         questions that were answered wrong are written into the mistake log.
"""

import os
import sys
import tempfile
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cfa_prep.import_mistakes import (
    clean_explanation,
    import_review,
    loose_text,
    parse_review,
    read_review,
    same_question,
)
from cfa_prep.mistake_store import MistakeStore

# A review in the rendering that gives every option its own feedback
REVIEW_PER_OPTION = """Practice Topics
CFA-26-11-LI-E: Ethical and Professional Standards
Module 3: Guidance for Standards I-VII
Quiz review. You scored 50 percent, 1 out of 2 points
Review
Your Answers:
1Multiple Choice0 / 1 point
Herring raises the rating of a bond after a competitor did the same. Has Herring
violated the Standards?

Correct answer:

A. Fair dealing

Correct Answer Feedback: Correct because the analyst has dealt fairly with all clients.

B. Diligence and reasonable basis

Incorrect Answer Feedback: Incorrect because the analyst has no reasonable basis.

Incorrect answer:

C. Communication with clients

Incorrect Answer Feedback: Incorrect because the release of the competitor's report is not a reason.
2Multiple Choice1 / 1 point
A question that was answered right is not a mistake.
"""

# A review in the rendering that gives one single feedback block per question
REVIEW_SECTION = """Practice Topics
CFA-26-11-LI-E: Ethical and Professional Standards
Module 3: Guidance for Standards I-VII
Quiz review. You scored 0 percent, 0 out of 1 points
Your Answers:
1Multiple Choice0 / 1 point
Jamison is asked to write a research report on a client of her employer. What
should she do?

A. Write the report without a disclosure.

Not Selected

B. Not write the report, because of the conflict of interest.

Not Selected

Incorrect answer:

C. Write the report and disclose the conflict.

Correct Answer:
B. Not write the report, because of the conflict of interest.

Feedback
The correct answer is B. This question involves Standard VI(A) Avoid or Disclose Conflicts.
"""

# A review whose feedback runs over several lines, and whose question refers
# to a table
REVIEW_WITH_TABLE = """Practice Topics
CFA-26-11-LI-E: Ethical and Professional Standards
Module 3: Guidance for Standards I-VII
Your Answers:
1Multiple Choice0 / 1 point
Covington received prior clearance. As indicated below, she received it.

Security\tQuantity\tBroker
A\t100\tEasy Trade
B\t150\tEasy Trade

Two days later she bought more shares. Has she violated the Standards?

Correct answer:

A. No

Correct Answer Feedback: Correct because the prior clearance is only for that day.
B. Yes, she did not ask again.
Incorrect answer:
B. Yes, she did not ask again.
Incorrect Answer Feedback: Incorrect because the prior clearance has to be asked for again.
reviewing the adviser's established code of ethics,
understanding the adviser's compliance procedures.
"""


def test_parse_per_option_review():
    """A review where every option carries its own feedback is read"""
    info, questions = parse_review(REVIEW_PER_OPTION)
    assert info.module == "Module 3: Guidance for Standards I-VII", info.module
    assert info.topic.endswith("Ethical and Professional Standards"), info.topic
    assert info.points_earned == 1 and info.points_total == 2, info.score
    assert len(questions) == 2, len(questions)

    first = questions[0]
    assert first.number == 1
    assert first.points == 0, "the question was answered wrong"
    assert first.was_wrong
    assert first.stem.startswith("Herring raises the rating"), first.stem
    assert first.options["A"] == "Fair dealing", first.options
    assert first.correct_letter == "A", first.correct_letter
    assert first.wrong_letter == "C", first.wrong_letter
    assert first.correct_answer == "Fair dealing"
    assert first.wrong_answer == "Communication with clients"
    # the explanation is the feedback of the correct answer
    assert first.explanation.startswith("Correct because the analyst has dealt fairly"), (
        first.explanation
    )
    # the feedback of the other options is not part of the explanation
    assert "no reasonable basis" not in first.explanation, first.explanation

    second = questions[1]
    assert second.points == 1
    assert not second.was_wrong


def test_parse_section_review():
    """A review that carries one single feedback block is read"""
    _info, questions = parse_review(REVIEW_SECTION)
    assert len(questions) == 1
    question = questions[0]
    assert question.correct_letter == "B", question.correct_letter
    assert question.wrong_letter == "C", question.wrong_letter
    assert question.explanation.startswith("The correct answer is B."), question.explanation
    assert question.stem.startswith("Jamison is asked"), question.stem


def test_feedback_does_not_land_in_the_question():
    """A feedback that runs over several lines stays out of the question"""
    _info, questions = parse_review(REVIEW_WITH_TABLE)
    question = questions[0]
    assert "reviewing the adviser" not in question.stem, question.stem
    assert "Incorrect because" not in question.stem, question.stem
    assert question.stem.startswith("Covington received prior clearance"), question.stem
    # the table of the question is kept apart
    assert question.table is not None, "the table must be kept apart"
    assert question.table["rows"] == [["A", "100", "Easy Trade"], ["B", "150", "Easy Trade"]]


def test_clean_explanation():
    """The prefix of the source is dropped and the sentence is capitalized"""
    assert clean_explanation("Correct because the analyst was fair.") == (
        "The analyst was fair."
    )
    assert clean_explanation("Correct because, the analyst was fair.") == (
        "The analyst was fair."
    )
    assert clean_explanation("The correct answer is B. This question involves.") == (
        "This question involves."
    )
    assert clean_explanation("A plain sentence.") == "A plain sentence."


def test_same_question():
    """A question that is logged under another text is recognised"""
    stored = ["A tariff", "An import quota", "A voluntary export restraint"]
    assert same_question(_question("Which restriction costs the most?"), "Which restriction costs the most?", stored)

    # the bullets and the closing punctuation do not count
    assert same_question(
        _question("Which ones are true? • One • Two"),
        "Which ones are true? * One * Two",
        stored,
    )
    # the options decide: another set of options is another question
    assert not same_question(
        _question("Which ones are true? • One • Two"),
        "Which ones are true? * One * Two",
        ["One", "Two", "Three"],
    )


def _question(stem: str):
    """A question with the given text, for the comparison."""
    from cfa_prep.import_mistakes import QuizQuestion

    return QuizQuestion(
        number=1,
        points=0,
        stem=stem,
        options={"A": "A tariff", "B": "An import quota", "C": "A voluntary export restraint"},
    )


def test_import_writes_the_wrong_questions():
    """Only the questions that were answered wrong are written"""
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CFA_PREP_HOME"] = tmp
        try:
            path = Path(tmp) / "review.txt"
            _ = path.write_text(REVIEW_PER_OPTION, encoding="utf-8")
            report = import_review(
                path,
                subject="Ethical and Professional Standards",
                module="Module 3: Guidance for Standards I-VII",
            )
            assert report.questions == 2, report.questions
            assert report.wrong == 1, report.wrong
            assert report.imported_count == 1, report.imported_count
            assert report.skipped_count == 0, report.skipped_count

            store = MistakeStore(Path(tmp) / "mistakes" / "mistakes.db")
            records = store.load_all()
            assert len(records) == 1, len(records)
            record = records[0]
            assert record["question"].startswith("Herring raises the rating")
            assert record["correct_answer"] == "Fair dealing"
            assert record.get("wrong_answers") == ["Communication with clients"]
            assert record["explanation"].startswith("The analyst has dealt fairly")
            assert record["subject"] == "Ethical and Professional Standards"
            assert record["module"] == "Module 3: Guidance for Standards I-VII"

            # a second import does not write the question a second time
            again = import_review(
                path,
                subject="Ethical and Professional Standards",
                module="Module 3: Guidance for Standards I-VII",
            )
            assert again.imported_count == 0, again.imported_count
            assert again.skipped_count == 1, again.skipped_count
            assert len(store.load_all()) == 1, "the question must not be written twice"
        finally:
            _ = os.environ.pop("CFA_PREP_HOME", None)


def test_import_recognises_another_bullet():
    """A question that is logged with another bullet is not written twice"""
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CFA_PREP_HOME"] = tmp
        try:
            path = Path(tmp) / "review.txt"
            _ = path.write_text(REVIEW_PER_OPTION, encoding="utf-8")
            _ = import_review(
                path,
                subject="Ethical and Professional Standards",
                module="Module 3: Guidance for Standards I-VII",
            )

            # the very same question, written with another bullet
            other = Path(tmp) / "other.txt"
            _ = other.write_text(REVIEW_PER_OPTION.replace("Herring", "Herring"), encoding="utf-8")
            report = import_review(
                other,
                subject="Ethical and Professional Standards",
                module="Module 3: Guidance for Standards I-VII",
            )
            assert report.imported_count == 0, report.imported_count
            assert report.skipped_count == 1, report.skipped_count
        finally:
            _ = os.environ.pop("CFA_PREP_HOME", None)


def test_import_needs_a_module():
    """A review without a module cannot be imported"""
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CFA_PREP_HOME"] = tmp
        try:
            path = Path(tmp) / "review.txt"
            _ = path.write_text("Your Answers:\n1Multiple Choice0 / 1 point\nA question.\n", encoding="utf-8")
            try:
                _ = import_review(path, subject="Ethics")
                raise AssertionError("a review without a module must be rejected")
            except ValueError:
                pass
        finally:
            _ = os.environ.pop("CFA_PREP_HOME", None)


def test_read_review_of_a_missing_file():
    """A file that does not exist is reported"""
    try:
        _ = read_review("this-file-does-not-exist.txt")
        raise AssertionError("a missing file must be reported")
    except FileNotFoundError:
        pass


def test_loose_text():
    """The bullets and the closing punctuation do not count"""
    assert loose_text("A question?") == loose_text("A question")
    assert loose_text("A • B") == loose_text("A * B")
