"""
CFA Prep CLI - Mistake import module
Author: CodeBuddy AI Assistant
Purpose: Read the review of a practice quiz (a plain text file) and write the
         questions that were answered wrong into the mistake log.

The review of a quiz holds every question with its options, the feedback of
the options and the answer that was given.  Only the questions that were
answered wrong are mistakes, so only those are written into the log.

A question that the log holds already is never written a second time: the
options decide (two questions may share a text but not their options), and the
text is compared without the bullets and the closing punctuation.
"""

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from .curriculum import Curriculum
from .mistake_analyzer import question_id
from .mistake_store import DB_NAME, MistakeRecord, MistakeStore
from .tables import Table, table_from_text
from .utils import (
    capitalize_first,
    get_data_dir,
    normalize_text,
    today_str,
)

# The header of a question: the number, the points that were won, the points
HEADER_RE = re.compile(r"^(\d+)\s*Multiple Choice(\d+)\s*/\s*(\d+)\s*point")

# An option: the letter and its text
OPTION_RE = re.compile(r"^([A-D])\.\s+(.*)$")

# The marker that introduces the option that is right, and the one that
# introduces the option the reader chose (which was wrong)
MARK_CORRECT = "correct answer:"
MARK_INCORRECT = "incorrect answer:"

# The feedback of an option; its text may stand on the same line or on the
# lines that follow
FEEDBACK_CORRECT = "correct answer feedback:"
FEEDBACK_INCORRECT = "incorrect answer feedback:"

# The feedback of a question that carries one single block
SECTION_PREFIX = re.compile(r"^The correct answer is ([A-D])\.\s*")

# The tag that stands below an option that the reader did not choose
NOT_SELECTED = "Not Selected"

# The letters of the options, in the order they are shown
LETTERS = ("A", "B", "C")

# How alike two texts must be to be the same question
SAME_TEXT_RATIO = 0.98


@dataclass
class QuizQuestion:
    """One question of the review, with its options and its feedback."""

    number: int
    points: int
    stem: str
    options: dict[str, str] = field(default_factory=dict)
    correct_letter: str = ""
    wrong_letter: str = ""
    feedback: dict[str, list[str]] = field(default_factory=dict)
    section: list[str] = field(default_factory=list)
    table: Table | None = None

    @property
    def option_list(self) -> list[str]:
        """The texts of the options, in the order A, B, C."""
        return [self.options[letter] for letter in LETTERS if letter in self.options]

    @property
    def correct_answer(self) -> str:
        """The text of the option that is right."""
        return self.options.get(self.correct_letter, "")

    @property
    def wrong_answer(self) -> str:
        """The text of the option the reader chose (which was wrong)."""
        return self.options.get(self.wrong_letter, "")

    @property
    def was_wrong(self) -> bool:
        """Whether the question was answered wrong."""
        return self.points == 0

    @property
    def explanation(self) -> str:
        """
        The rationale of the correct answer.

        A question that carries one single feedback block holds it all; the
        other questions hold the feedback of the correct option.
        """
        if self.section:
            return " ".join(self.section)
        return " ".join(self.feedback.get(self.correct_letter, []))


@dataclass
class ReviewInfo:
    """What the head of the review says about the practice it belongs to."""

    topic: str = ""
    module: str = ""
    score: str = ""
    points_earned: int = 0
    points_total: int = 0


@dataclass
class ImportReport:
    """What an import did: what was written, what was already there."""

    questions: int = 0
    wrong: int = 0
    imported: list[str] = field(default_factory=list)
    skipped: list[tuple[int, str]] = field(default_factory=list)
    subject: str = ""
    module: str = ""
    level: str = "L1"
    date: str = ""
    db_path: Path | None = None

    @property
    def imported_count(self) -> int:
        """The number of questions that were written."""
        return len(self.imported)

    @property
    def skipped_count(self) -> int:
        """The number of questions that were already in the log."""
        return len(self.skipped)

    def summary(self) -> str:
        """A short line that says what was done."""
        return (
            f"{self.questions} question(s) in the file, {self.wrong} answered wrong, "
            f"{self.imported_count} imported, {self.skipped_count} already in the log"
        )


def parse_review(text: str) -> tuple[ReviewInfo, list[QuizQuestion]]:
    """
    Read the review of a quiz.

    Returns the head of the review (the topic, the module and the score) and
    the questions it holds.
    """
    lines = text.split("\n")
    info = _parse_head(lines)
    questions = _parse_questions(lines)
    return info, questions


def read_review(path: str | Path) -> tuple[ReviewInfo, list[QuizQuestion]]:
    """Read the review of a quiz from a file."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Review file not found: {file_path}")
    return parse_review(file_path.read_text(encoding="utf-8"))


def _parse_head(lines: list[str]) -> ReviewInfo:
    """Read the topic, the module and the score from the head of the review."""
    info = ReviewInfo()
    for index, line in enumerate(lines[:20]):
        text = line.strip()
        if not text:
            continue
        if text.lower() == "practice topics":
            # the topic is the line that follows
            for following in lines[index + 1 : index + 4]:
                if following.strip():
                    info.topic = following.strip()
                    break
            continue
        if text.lower().startswith("module ") and not info.module:
            info.module = text
            continue
        if text.lower().startswith("quiz review") and "out of" in text.lower():
            info.score = text
            numbers = [int(part) for part in cast(list[str], re.findall(r"\d+", text))]
            if len(numbers) >= 3:
                info.points_earned = numbers[-2]
                info.points_total = numbers[-1]
    return info


def _parse_questions(lines: list[str]) -> list[QuizQuestion]:
    """Split the review into question blocks and parse every one of them."""
    starts = [index for index, line in enumerate(lines) if HEADER_RE.match(line)]
    starts.append(len(lines))
    questions: list[QuizQuestion] = []
    for start, end in zip(starts, starts[1:]):
        head = HEADER_RE.match(lines[start])
        if head is None:
            continue
        questions.append(
            _parse_question(int(head.group(1)), int(head.group(2)), lines[start + 1 : end])
        )
    return questions


def _is_option(text: str) -> bool:
    """Whether the line holds an option."""
    return bool(OPTION_RE.match(text))


def _is_marker(text: str) -> bool:
    """Whether the line is a marker that introduces an option."""
    low = text.lower()
    return low in (MARK_CORRECT, MARK_INCORRECT)


def _is_feedback(text: str) -> bool:
    """Whether the line starts the feedback of an option."""
    low = text.lower()
    return low.startswith(FEEDBACK_CORRECT) or low.startswith(FEEDBACK_INCORRECT)


def _parse_question(number: int, points: int, body: list[str]) -> QuizQuestion:
    """
    Parse one question block.

    The question is the text in front of the options.  Everything that follows
    an option belongs to the feedback of that option, even when the feedback
    runs over several lines or when its header stands on its own line.
    """
    stem_lines: list[str] = []
    index = 0
    while index < len(body):
        text = body[index].strip()
        if (
            _is_option(text)
            or _is_marker(text)
            or _is_feedback(text)
            or text == "Feedback"
        ):
            break
        stem_lines.append(body[index])
        index += 1

    options: dict[str, str] = {}
    feedback: dict[str, list[str]] = {}
    correct_letter = ""
    wrong_letter = ""
    pending = ""
    current = ""
    target = ""              # the option whose feedback is being read
    buffer: list[str] = []
    section: list[str] = []
    in_section = False

    def flush() -> None:
        """Keep the feedback that was read with the option it belongs to."""
        nonlocal buffer, target
        if target and buffer:
            feedback.setdefault(target, []).extend(buffer)
        buffer = []
        target = ""

    for raw in body[index:]:
        text = raw.strip()
        if not text:
            continue
        match = OPTION_RE.match(text)
        if match:
            flush()
            letter, value = match.group(1), match.group(2)
            if pending == "correct":
                correct_letter = letter
            elif pending == "incorrect":
                wrong_letter = letter
            pending = ""
            if letter not in options:
                options[letter] = value
                current = letter
            continue
        low = text.lower()
        if _is_feedback(text):
            flush()
            prefix = (
                FEEDBACK_CORRECT if low.startswith(FEEDBACK_CORRECT) else FEEDBACK_INCORRECT
            )
            target = current
            rest = text[len(prefix) :].strip()
            buffer = [rest] if rest else []
            continue
        if low == MARK_CORRECT:
            flush()
            pending = "correct"
            continue
        if low == MARK_INCORRECT:
            flush()
            pending = "incorrect"
            continue
        if text == "Feedback":
            flush()
            in_section = True
            continue
        if text == NOT_SELECTED:
            continue
        # a line that belongs to the text that is being read
        if in_section:
            section.append(text)
        elif target:
            buffer.append(text)
        else:
            stem_lines.append(raw)
    flush()

    stem, table = _split_table(stem_lines)
    return QuizQuestion(
        number=number,
        points=points,
        stem=stem,
        options=options,
        correct_letter=correct_letter,
        wrong_letter=wrong_letter,
        feedback=feedback,
        section=section,
        table=table,
    )


def _split_table(lines: list[str]) -> tuple[str, Table | None]:
    """
    Split the question text into the text itself and the table it holds.

    A question that refers to a table shows it as rows of tab-separated
    values; the table is kept apart, so the question stays a single line and
    the table is shown aligned again every time the question comes back.
    """
    table_lines: list[str] = []
    rest: list[str] = []
    inside = False
    for line in lines:
        if "\t" in line:
            inside = True
            table_lines.append(line)
            continue
        if inside and not line.strip():
            # the table ends with a blank line
            inside = False
            continue
        if inside:
            table_lines.append(line)
            continue
        rest.append(line)
    if not table_lines:
        return " ".join(" ".join(lines).split()), None
    table = table_from_text("\n".join(table_lines))
    if table is None:
        return " ".join(" ".join(lines).split()), None
    return " ".join(" ".join(rest).split()), table


def clean_explanation(text: str) -> str:
    """
    Write the explanation the way the log holds it.

    The review starts its rationale with "Correct because ..." (or, in the
    questions that carry one single feedback block, with "The correct answer
    is X. ...").  That part says what the record already says, so it is
    dropped and the sentence starts with a capital letter.
    """
    out = text.strip()
    for prefix in ("Correct because, ", "Correct because "):
        if out.startswith(prefix):
            out = out[len(prefix) :]
            break
    else:
        found = SECTION_PREFIX.match(out)
        if found:
            out = out[found.end() :]
    return capitalize_first(out)


def loose_text(text: str) -> str:
    """The text of a question without the bullets and the closing punctuation."""
    out = text.replace("•", " ").replace("*", " ")
    return normalize_text(out).rstrip(".:;!? ")


def same_options(options: list[str], stored: list[str]) -> bool:
    """Whether two sets of options hold the same answers."""
    if len(options) != len(stored):
        return False
    return sorted(normalize_text(option) for option in options) == sorted(
        normalize_text(option) for option in stored
    )


def same_question(
    question: QuizQuestion, stored_question: str, stored_options: list[str]
) -> bool:
    """
    Whether a row of the log holds the question of the review.

    The options decide first: two questions that share a text but not their
    options are different questions.  The text is then compared without the
    bullets and the closing punctuation, so a question that was logged with a
    "*" instead of a "•" is recognised as well.
    """
    if not same_options(question.option_list, stored_options):
        return False
    wanted = loose_text(question.stem)
    stored = loose_text(stored_question)
    if not wanted or not stored:
        return False
    if wanted == stored:
        return True
    if len(stored) >= 60 and wanted.startswith(stored):
        return True
    if len(wanted) >= 60 and stored.startswith(wanted):
        return True
    return difflib.SequenceMatcher(None, stored, wanted).ratio() >= SAME_TEXT_RATIO


def resolve_subject(
    curriculum: Curriculum, module_name: str = "", topic: str = "", level: str = "L1"
) -> str:
    """
    Find the subject the imported questions belong to.

    The module is the reliable value: the curriculum owns it, so the subject
    that holds it is found there.  The topic of the review ("CFA-26-11-LI-E:
    Ethical and Professional Standards") names the subject as well, and is
    used when the curriculum does not know the module.
    """
    data = curriculum.load().get(level.upper(), {})
    if module_name:
        for subject, modules in data.items():
            if module_name in modules:
                return subject
    name = topic.split(":", 1)[1].strip() if ":" in topic else topic.strip()
    if name:
        for subject in data:
            if subject.lower() == name.lower():
                return subject
        for subject in data:
            if subject.lower() in name.lower():
                return subject
    return ""


def build_record(
    question: QuizQuestion,
    subject: str,
    module: str,
    level: str = "L1",
    date: str = "",
) -> MistakeRecord:
    """Build the record of a question of the review."""
    options = question.option_list
    record = MistakeRecord(
        date=date or today_str(),
        level=level,
        subject=subject,
        module=module,
        question=question.stem,
        question_id=question_id(question.stem, options),
        options=options,
        correct_answer=question.correct_answer,
        explanation=clean_explanation(question.explanation),
    )
    record["attempts"] = 1
    record["wrong_answers"] = [question.wrong_answer] if question.wrong_answer else []
    if question.table:
        record["table"] = question.table
    return record


def import_review(
    path: str | Path,
    subject: str = "",
    module: str = "",
    level: str = "L1",
    date: str = "",
    dry_run: bool = False,
    store: MistakeStore | None = None,
) -> ImportReport:
    """
    Import the questions that were answered wrong into the mistake log.

    Parameters:
        path: the file that holds the review of the quiz
        subject: the subject the questions belong to; it is looked up in the
            curriculum when it is not given
        module: the module the questions belong to; the one of the review is
            used when it is not given
        level: the exam level (L1/L2/L3)
        date: the date of the log entry; today when it is not given
        dry_run: when True nothing is written, the report says what would be
        store: the log to write to; the log of the data root when it is not
            given

    Returns:
        the report of what was done
    """
    info, questions = read_review(path)

    module = module or info.module
    if not subject:
        subject = resolve_subject(Curriculum(), module, info.topic, level)
    if not module:
        raise ValueError(
            "The module of the questions is not known: the file does not name one."
        )
    if not subject:
        raise ValueError(
            "The subject of the questions is not known: the curriculum does not"
            + f" hold the module '{module}'. Name the subject yourself."
        )

    store = store or MistakeStore(get_data_dir("mistakes") / DB_NAME)
    rows = store.load_all()

    report = ImportReport(
        questions=len(questions),
        wrong=sum(1 for question in questions if question.was_wrong),
        subject=subject,
        module=module,
        level=level,
        date=date or today_str(),
        db_path=store.db_path,
    )

    for question in questions:
        if not question.was_wrong:
            # a question that was answered right is not a mistake
            continue
        if not question.stem or not question.correct_answer:
            report.skipped.append((question.number, "the question is incomplete"))
            continue
        known = next(
            (
                record
                for record in rows
                if same_question(
                    question,
                    str(record.get("question", "")),
                    list(record.get("options") or []),
                )
            ),
            None,
        )
        if known is not None:
            report.skipped.append((question.number, str(known.get("question_id", ""))))
            continue
        record = build_record(question, subject, module, level, report.date)
        if not dry_run:
            store.upsert(record)
            rows.append(record)
        report.imported.append(str(record.get("question_id", "")))

    return report


def format_report(report: ImportReport, shown: int = 10) -> str:
    """The lines that tell what the import did."""
    lines = [
        report.summary(),
        f"  subject : {report.subject} | {report.module} | {report.level}",
        f"  date    : {report.date}",
    ]
    if report.db_path is not None:
        lines.append(f"  log     : {report.db_path}")
    if report.skipped:
        lines.append("  already in the log:")
        for number, reason in report.skipped[:shown]:
            lines.append(f"    · question {number} ({reason})")
        if len(report.skipped) > shown:
            lines.append(f"    · … and {len(report.skipped) - shown} more")
    return "\n".join(lines)
