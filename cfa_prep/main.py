"""
CFA Prep CLI - Main entry point (CLI)
Author: CodeBuddy AI Assistant
Purpose: Provide a command-line interface that orchestrates all submodule functionality.
         Supports the search / quiz / mistake / recap / flashcard / ips / init commands.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Protocol, cast

from .baii_calculator import run_repl as run_baii_repl
from .curriculum import Curriculum
from .flashcard_generator import FlashcardGenerator
from .import_mistakes import format_report, import_review
from .ips_builder import IPSBuilder
from .mistake_analyzer import MistakeAnalyzer
from .progress_tracker import ProgressTracker
from .quiz_engine import QuizEngine
from .quiz_stats import QuizStats, describe, next_due_of
from .search import SOURCE_ICONS, SearchHit, print_hit_record, search_all
from .utils import (
    clean_keyword,
    get_data_dir,
    get_data_root,
    get_home_env_file,
    load_home_env,
    load_settings,
    print_header,
    print_section,
    save_settings,
    set_home_env,
    set_setting,
    today_iso,
)


class CLIArgs(Protocol):
    """Typed view of the parsed argparse namespace shared by the command handlers."""

    command: str | None
    config_key: str | None
    config_value: str | None
    keyword: list[str]
    regex: bool
    no_fuzzy: bool
    max_results: int
    detail: int | None
    randomize: bool
    reset: bool
    add: bool
    browse: bool
    export: str | None
    merge_duplicates: bool
    check_duplicates: bool
    undo: bool
    import_file: str | None
    subject: str | None
    module: str | None
    show_wrong: bool
    remove: bool
    update: bool
    type: str | None
    show: bool
    action: str | None
    file: str | None


def cmd_init(_args: CLIArgs) -> None:
    """
    Initialize the project: create all necessary directories and default config files
    under the resolved data root (~/.cfa-prep by default, or CFA_PREP_HOME / home.env).
    """
    print_header("🚀 CFA Prep CLI - Project Initialization")

    root = get_data_root()
    print(f"\n  📁 Data root: {root}")

    # Create the directory structure under the data root
    dirs = [
        "mistakes",
        "progress",
        "flashcards",
        "curriculum",
        "templates",
        "config",
    ]
    for d in dirs:
        p = get_data_dir(d)
        p.mkdir(parents=True, exist_ok=True)
        print(f"  ✅ Created directory: {d}")

    # Create the default settings.json. The data root is NOT stored here; it is
    # resolved via CFA_PREP_HOME / config/home.env / ~/.cfa-prep at runtime.
    settings = {
        "level": "L1",
        "version": "1.0",
        "mistakes_dir": "mistakes",
        "progress_dir": "progress",
        "flashcards_dir": "flashcards",
        "curriculum_dir": "curriculum",
        "templates_dir": "templates",
    }
    save_settings(cast(dict[str, object], settings))
    print("  ✅ Created config: config/settings.json")

    # Create the initial progress file
    tracker = ProgressTracker()
    _ = tracker.load()
    print("  ✅ Created progress file: progress/progress.md")

    # Create an empty curriculum file (idempotent; keeps an existing file if present)
    curriculum = Curriculum()
    if curriculum.seed():
        print(f"  ✅ Created empty curriculum: {curriculum.path.name}")
        print("     Use 'cfa-prep curriculum import <file.json>' to populate it.")
    else:
        print(f"  ℹ️  Curriculum already exists: {curriculum.path.name}")

    # Generate IPS templates
    builder = IPSBuilder()
    today = today_iso()
    _ = builder.generate("personal", today)
    _ = builder.generate("institutional", today)
    print("  ✅ Generated IPS templates: templates/")

    print("\n" + "=" * 60)
    print("  🎉 Initialization complete!")
    print("=" * 60)
    print("\n📋 Next steps:")
    print("  1. Import your curriculum:")
    print("     cfa-prep curriculum import <file.json>")
    print()
    print("  2. Start using:")
    print("     cfa-prep search FCFE           # Search your flashcards and mistakes")
    print("     cfa-prep quiz                  # Start quizzing (configured level)")
    print("     cfa-prep recap                 # View progress")
    print()


def cmd_config(args: CLIArgs) -> None:
    """
    View or set configuration values.

    Every key takes its new value as a positional argument, the same way for all
    of them:

    Usage:
        cfa-prep config level              # show the current level
        cfa-prep config level L2           # set the default level (L1/L2/L3)
        cfa-prep config home               # show the resolved data root (home)
        cfa-prep config home <path>        # persist the data root to an existing folder
    """
    key = (args.config_key or "").lower()

    if key == "level":
        if args.config_value:
            value = args.config_value.upper()
            if value not in ("L1", "L2", "L3"):
                print("❌ Invalid level. Choose one of: L1, L2, L3")
                return
            set_setting("level", value)
            print(f"✅ Default level set to: {value}")
            return
        settings = load_settings()
        level = cast(str, settings.get("level", "L1"))
        print(level)
        return

    if key == "home":
        target_arg = args.config_value
        if target_arg:
            target = Path(target_arg).expanduser()
            if not target.exists():
                print(f"❌ Path does not exist: {target}")
                print("   Use 'cfa-prep init' to create a fresh data root, or point to an existing folder.")
                return
            if not target.is_dir():
                print(f"❌ Not a directory: {target}")
                return

            expected = [
                "mistakes",
                "progress",
                "flashcards",
                "curriculum",
                "templates",
                "config",
            ]
            has_subdirs = any((target / d).is_dir() for d in expected)

            resolved = set_home_env(target)
            print(f"✅ Data root (home) set to: {resolved}")
            print(f"   Persisted in: {get_home_env_file()}")
            if not has_subdirs:
                print("   ℹ️  This folder doesn't look like a cfa-prep data root yet.")
                print("      Run 'cfa-prep init' to create the standard structure here.")
            else:
                print("   ℹ️  Existing cfa-prep structure detected; the folder is ready to use.")
            return

        root = get_data_root()
        print(root)
        return

    print("❌ Unknown config key. Choose one of: level, home")
    print("   Usage: cfa-prep config <level|home> [value]")


def cmd_search(args: CLIArgs) -> None:
    """
    Search every source the user has written: the curriculum, the manual
    flashcards and the mistake log.  Each hit shows where it came from.

    The keyword is matched as a whole word, and a phrase can be typed without
    quotes: `cfa-prep search free cash flow`.

    Only a snippet of a hit is shown; the number of a result opens the original
    entry behind it (the topics of a module, the whole flashcard, the whole
    mistake).
    """
    keyword = clean_keyword(args.keyword)
    if not keyword:
        print("❌ Please provide a search keyword")
        print("Usage: cfa-prep search <keyword>")
        return

    print_header(f"🔍 Search: {keyword}")

    outcome = search_all(
        keyword=keyword,
        use_regex=args.regex,
        use_fuzzy=not args.no_fuzzy,
        max_results=args.max_results,
    )

    print(
        f"\nCurriculum: {outcome['curriculum_modules']} modules"
        + f" / {outcome['curriculum_topics']} topics"
        + f" | Flashcards: {outcome['flashcards']} | Mistakes: {outcome['mistakes']}\n"
    )

    hits = outcome["hits"]
    if not hits:
        print(f"❌ No content matching「{keyword}」was found.")
        print("💡 Tips:")
        print("  - Try a shorter keyword")
        print("  - Use --regex to enable regex search")
        print("  - Use --no-fuzzy to disable fuzzy matching for higher precision")
        return

    print(f"Found {len(hits)} result(s):\n")
    for i, hit in enumerate(hits, 1):
        icon = SOURCE_ICONS.get(hit["source"], "📄")
        location = f" | {hit['location']}" if hit["location"] else ""
        print(f"{'─' * 60}")
        print(f"  {icon} [{i}] {hit['title']}{location}")
        if hit["snippet"]:
            print(f"{'─' * 60}")
            print(f"  {hit['snippet']}")
        print()

    # The original entry of a result can be shown on its own
    show_wrong = getattr(args, "show_wrong", False)
    if args.detail is not None:
        _show_result(hits, args.detail, show_wrong)
        return
    _browse_results(hits, show_wrong)


def _show_result(hits: list[SearchHit], number: int, show_wrong: bool = False) -> None:
    """Show the original entry of the result with that number."""
    index = number - 1
    if index < 0 or index >= len(hits):
        print(f"❌ There is no result [{number}].")
        return
    record = hits[index].get("record")
    if record is None:
        print("  (this result has no original data)")
        return
    print_hit_record(record, show_wrong=show_wrong)


def _show_module(hits: list[SearchHit], number: int, show_wrong: bool = False) -> None:
    """Show every logged question of the module the result belongs to."""
    index = number - 1
    if index < 0 or index >= len(hits):
        return
    record = hits[index].get("record")
    if record is None:
        return
    subject = record.get("subject", "")
    module = record.get("module", "")
    if record.get("mistake") is None or not subject or not module:
        print("  (this result does not belong to a module of the mistake log)")
        return
    # The view of the mistake browser, straight at the module of the hit
    MistakeAnalyzer().print_module_mistakes(subject, module, show_wrong=show_wrong)


def _browse_results(hits: list[SearchHit], show_wrong: bool = False) -> None:
    """
    Let the reader pick a result and show the original entry behind it.

    The search only shows a snippet of what was found; the entry itself — the
    topics of a module, the whole flashcard or the whole mistake — is shown
    here.  A mistake is shown by the mistake browser, and "m" opens the browser
    at the module the mistake belongs to.  An empty answer ends the loop.
    """
    print(
        "\n  Type the number of a result to see its original data"
        + " (Enter to quit):"
    )
    last = 0
    while True:
        try:
            # The mark of the byte order may end up in front of the answer when
            # the input is piped, so it is removed
            choice = input("  > ").strip().lstrip("\ufeff").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not choice:
            return
        if choice.lower() == "m" and last:
            _show_module(hits, last, show_wrong)
            continue
        if not choice.isdigit():
            print(
                "  (type the number of a result, 'm' for the module of the last"
                + " one, or press Enter to quit)"
            )
            continue
        last = int(choice)
        _show_result(hits, last, show_wrong)
        print(
            "\n  Type the number of another result, 'm' for the module of the last"
            + " one, or press Enter to quit:"
        )


def cmd_quiz(args: CLIArgs) -> None:
    """
    Start the quiz mode.
    """
    settings = load_settings()
    level = cast(str, settings.get("level", "L1"))
    engine = QuizEngine()
    engine.start_quiz(level=level, randomize=args.randomize)


def cmd_stats(args: CLIArgs) -> None:
    """
    Show the accumulated quiz statistics: overall accuracy, per-subject accuracy,
    the topics answered wrongly most often, and what is due for review.
    """
    stats = QuizStats()

    if args.reset:
        stats.reset()
        print("✅ Quiz statistics cleared.")
        print(f"   {stats.stats_file}")
        print(f"   {stats.sessions_file}")
        return

    print_header("📊 Quiz Statistics")

    overall = stats.overall()
    if overall["total"] == 0:
        print("\n  No quiz answers recorded yet.")
        print("  💡 Take a quiz first: cfa-prep quiz")
        print(f"\n  📁 Stats file: {stats.stats_file}")
        print(f"  📁 Sessions file: {stats.sessions_file}")
        return

    accuracy = (overall["correct"] / overall["total"] * 100) if overall["total"] else 0.0
    print(f"\n  Sessions: {overall['sessions']}")
    print(f"  Questions answered: {overall['total']}")
    print(f"  ✅ Correct: {overall['correct']}")
    print(f"  ❌ Wrong: {overall['wrong']}")
    print(f"  ⏭️  Skipped: {overall['skipped']}")
    print(f"  🎯 Accuracy: {accuracy:.1f}%")

    # The subject of a logged mistake lives in the mistake log, not in the stats.
    analyzer = MistakeAnalyzer()
    subject_by_id = {
        str(r.get("question_id", "")): str(r.get("subject", ""))
        for r in analyzer.get_recent_mistakes(limit=1000)
        if r.get("question_id")
    }
    subjects = stats.by_subject(subject_by_id)
    if subjects:
        print_section("Accuracy by Subject (weakest first)")
        for subject, seen, correct, wrong in subjects:
            pct = (correct / seen * 100) if seen else 0.0
            bar = ProgressTracker.progress_bar(correct, max(seen, 1))
            print(
                f"  📖 {subject}: {correct}/{seen} correct, {wrong} wrong ({pct:.0f}%) {bar}"
            )

    weakest = stats.weakest_questions(limit=10)
    if weakest:
        print_section("Questions answered wrongly most often")
        for _key, stat in weakest:
            due = next_due_of(stat)
            label = describe(stat)
            print(
                f"  • {label}"
                + f" — {stat['times_wrong']} wrong / {stat['times_seen']} seen"
                + f" (streak {stat['streak']}, due {due.isoformat() if due else 'n/a'})"
            )

    due = stats.due_questions(limit=10)
    if due:
        print_section("Due for review")
        for _key, stat, overdue in due:
            when = f"overdue by {overdue}d" if overdue > 0 else "due today"
            print(f"  • {describe(stat)} ({when})")

    mastered = stats.mastered_questions()
    if mastered:
        print_section("Learned (3+ correct in a row)")
        for _key, stat in mastered[:10]:
            print(f"  ✅ {describe(stat)}")

    print(f"\n  📁 Stats file: {stats.stats_file}")
    print(f"  📁 Sessions file: {stats.sessions_file}")
    print("  💡 Review the weak topics: cfa-prep quiz")


def cmd_mistake_import(args: CLIArgs) -> None:
    """
    Import the questions that were answered wrong from the review of a quiz.

    The review is a text file: the questions with their options, the feedback
    of the options and the answer that was given.  Only the questions that
    were answered wrong are mistakes, and a question that the log holds
    already is never written a second time.
    """
    print_header("📥 Import mistakes")
    path = Path(getattr(args, "import_file", None) or "")
    if not path.exists():
        print(f"\n❌ File not found: {path}")
        return
    settings = load_settings()
    level = cast(str, settings.get("level", "L1"))
    try:
        report = import_review(
            path,
            subject=getattr(args, "subject", None) or "",
            module=getattr(args, "module", None) or "",
            level=level,
        )
    except (FileNotFoundError, ValueError) as error:
        print(f"\n❌ Import failed: {error}")
        return
    print()
    print(format_report(report))
    print(f"\n✅ {report.imported_count} mistake(s) imported.")


def cmd_mistake(args: CLIArgs) -> None:
    """
    Log and view mistakes.
    With -a/--add, interactively log a new mistake.
    With -b/--browse, pick a subject and a module and show its questions.
    With --import, import the questions of the review of a quiz.
    Without flags, show recent mistakes and the summary by subject and module.
    """
    analyzer = MistakeAnalyzer()

    if getattr(args, "import_file", None) is not None:
        cmd_mistake_import(args)
        return

    if args.add:
        curriculum = Curriculum()
        settings = load_settings()
        level = cast(str, settings.get("level", "L1"))
        analyzer.add_mistake_interactive(curriculum=curriculum, level=level)
        return

    if args.browse:
        analyzer.browse_mistakes(show_wrong=getattr(args, "show_wrong", False))
        return

    if args.export is not None:
        # The log lives in a database; a JSON copy can be written for reading
        target = Path(args.export) if args.export else analyzer.mistakes_dir / "mistakes-export.json"
        out = analyzer.export_mistakes(target)
        count = analyzer.store.count()
        print_header("📤 Mistake log exported")
        print(f"  📄 {out}")
        print(f"  📊 {count} question(s)")
        return

    if args.undo:
        # The way back when a mistake was saved by accident
        record = analyzer.undo_last()
        if record is None:
            print_header("↩️ Undo")
            print("\n  There is no mistake to undo.")
            return
        print_header("↩️ Mistake removed")
        print(f"\n  {record.get('question', '')}")
        print(
            f"  {record.get('subject', '')} | {record.get('module', '')}"
            + f" | {record.get('date', '')}"
        )
        print(f"  📊 {analyzer.store.count()} question(s) left")
        return

    if args.check_duplicates:
        # Show the questions that are logged more than once, without changing
        # anything: the first row of a group is the one that would be kept
        groups = analyzer.check_duplicates()
        similar = analyzer.check_similar_questions()
        print_header("🔍 Duplicated questions")
        if not groups:
            print("\n  No question is logged twice.")
        for index, group in enumerate(groups, 1):
            keep = group[0]
            print(f"\n  [{index}] {keep.get('question', '')}")
            print(f"      {len(group)} records — the first one is kept:")
            for record in group:
                marker = "keep" if record is keep else "merge"
                print(
                    f"      · [{marker}] {record.get('question_id', '')}"
                    + f"  {record.get('date', '')}"
                    + f"  attempts={record.get('attempts', 1)}"
                )
                print(f"          question : {record.get('question', '')}")
                print(f"          options  : {record.get('options') or []}")
                wrong = list(record.get("wrong_answers") or [])
                print(f"          answered : {wrong[-1] if wrong else ''}")
                print(f"          correct  : {record.get('correct_answer', '')}")
                explanation = record.get("explanation", "")
                print(f"          explains : {explanation[:80]}")
        if groups:
            extra = sum(len(group) - 1 for group in groups)
            print(
                f"\n  {len(groups)} question(s) are logged twice"
                + f" — {extra} row(s) extra."
            )
            print("  Merge them with: cfa-prep mistake --merge-duplicates")
        if similar:
            print()
            print_section("Same question, other options — they are not duplicates")
            print(
                "  The same question with another set of options is a different"
                + " question."
            )
            print("  They are never merged — look at them yourself:")
            for index, group in enumerate(similar, 1):
                print(f"\n  [{index}] {group[0].get('question', '')}")
                for record in group:
                    print(
                        f"      · {record.get('question_id', '')}"
                        + f"  {record.get('date', '')}"
                    )
                    print(f"          options  : {record.get('options') or []}")
                    print(f"          correct  : {record.get('correct_answer', '')}")
        return

    if args.merge_duplicates:
        # Questions that were logged twice under a different text are folded
        # into the row that is kept
        removed = analyzer.merge_duplicates()
        print_header("🧹 Duplicates merged")
        print(f"  {removed} duplicate row(s) merged into the question they belong to")
        print(f"  📊 {analyzer.store.count()} question(s) left")
        return

    # Default: show recent mistakes and the full summary by subject and module
    print_header("📝 Mistakes")
    print_section("Recent mistakes")
    recent = analyzer.get_recent_mistakes(limit=10)
    if not recent:
        print("  No mistakes logged yet.")
        return
    for m in recent:
        print(f"  [{m['date']}] {m['subject']} | {m.get('module', '')}")

    analyzer.print_mistake_breakdown()


def cmd_recap(args: CLIArgs) -> None:
    """
    View and update study progress.
    """
    tracker = ProgressTracker()
    analyzer = MistakeAnalyzer()

    if args.remove:
        # Interactive removal of progress entries
        print_header("📊 Remove Progress Entries")
        tracker.remove_interactive()
        return

    if args.update:
        # Interactive update with curriculum validation
        curriculum = Curriculum()
        settings = load_settings()
        level = cast(str, settings.get("level", "L1"))
        tracker.interactive_update(curriculum=curriculum, level=level)
    else:
        # Display only
        settings = load_settings()
        level = cast(str, settings.get("level", "L1"))
        curriculum = Curriculum()
        print_header("📊 Study Progress Overview")
        tracker.display_structured(level=level, curriculum=curriculum)

        print_section("Mistake Statistics")
        stats = analyzer.get_mistake_stats()
        total_value = stats.get("total")
        total = total_value if isinstance(total_value, int) else 0
        print(f"  Total mistakes: {total}")
        if total > 0:
            print("\n  Subject distribution:")
            subjects_value = stats.get("subjects")
            if isinstance(subjects_value, dict):
                subjects_map = cast(dict[str, object], subjects_value)
            else:
                subjects_map = {}
            subjects: dict[str, int] = {
                k: cast(int, v) for k, v in subjects_map.items()
            }
            for subj, count in sorted(subjects.items(), key=lambda x: x[1], reverse=True):
                print(f"    {subj}: {count} questions")

        print("\n💡 Use 'cfa-prep recap --update' to update progress")


def cmd_flashcard(args: CLIArgs) -> None:
    """
    Add or review flashcards.
    """
    settings = load_settings()
    level = cast(str, settings.get("level", "L1"))
    generator = FlashcardGenerator()
    if args.add:
        generator.manual_flashcard(level=level)
    else:
        generator.view_flashcards(level=level)


def cmd_ips(args: CLIArgs) -> None:
    """
    Generate IPS templates.
    """
    ips_type = args.type.lower() if args.type else "personal"
    if ips_type not in ("personal", "p", "institutional", "inst", "i"):
        print(f"❌ Unsupported IPS type: {ips_type}")
        print("Please use: personal or institutional/inst")
        return

    builder = IPSBuilder()
    today = today_iso()

    if args.show:
        builder.show_template(ips_type, today)
    else:
        filepath = builder.generate(ips_type, today)
        type_name = "Personal" if ips_type in ("personal", "p") else "Institutional"
        print_header(f"📄 Generate {type_name} IPS Template")
        print(f"\n✅ Generated: {filepath}")
        print(f"\n💡 Use 'cfa-prep ips {ips_type} --show' to view the template content")


def cmd_baii(_args: CLIArgs) -> None:
    """
    Launch an interactive BA II Plus financial calculator emulator.
    """
    run_baii_repl()


def cmd_curriculum(args: CLIArgs) -> None:
    """
    Manage the curriculum (single source of truth for subjects + topics).
    Actions: seed / import / show.
    """
    curriculum = Curriculum()
    action = args.action or "show"

    if action == "seed":
        print_header("📚 Seed Curriculum")
        if curriculum.seed():
            print(f"\n✅ Created empty curriculum at: {curriculum.path}")
            print("   Use 'cfa-prep curriculum import <file.json>' to populate it.")
        else:
            print(f"\nℹ️  Curriculum already exists at: {curriculum.path}")
            print("   Use 'cfa-prep curriculum show' to view it, or 'import' to replace it.")
        return

    if action == "import":
        print_header("📚 Import Curriculum")
        if not args.file:
            print("\n❌ Please provide a JSON file: cfa-prep curriculum import <file.json>")
            return
        try:
            curriculum.import_file(args.file)
        except (FileNotFoundError, TypeError, ValueError, json.JSONDecodeError) as e:
            print(f"\n❌ Import failed: {e}")
            return
        print(f"\n✅ Curriculum imported from: {args.file}")
        print(f"   Saved to: {curriculum.path}")
        cmd_curriculum(cast(CLIArgs, cast(object, argparse.Namespace(action="show"))))
        return

    # Default: show
    print_header("📚 Curriculum Overview")
    data = curriculum.load()
    total_topics = 0
    for level, subjects in data.items():
        subj_count = len(subjects)
        topic_count = sum(
            len(module_topics)
            for modules in subjects.values()
            for module_topics in modules.values()
        )
        total_topics += topic_count
        print(f"\n  🎯 {level}: {subj_count} subjects, {topic_count} topics")
        for subject, modules in subjects.items():
            module_count = len(modules)
            print(f"    • {subject} ({module_count} modules):")
            for module, module_topics in modules.items():
                print(f"        ⤷ {module} ({len(module_topics)}):")
                for t in module_topics:
                    print(f"            - {t}")
    print(f"\n  📦 Total topics across all levels: {total_topics}")
    print(f"\n  📁 Stored at: {curriculum.path}")


def main():
    """Main entry function, parses command-line arguments and dispatches to the corresponding subcommand."""
    parser = argparse.ArgumentParser(
        description="CFA Prep CLI - quizzing, mistake analysis, progress tracking, flashcards",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  cfa-prep init                          Initialize the project
  cfa-prep config level                  Show the current default level
  cfa-prep config level L2               Set the default level to L2
  cfa-prep config home                   Show the data root (home) path
  cfa-prep config home /path/folder      Persist the data root to an existing folder
  cfa-prep search FCFE                   Search your curriculum, flashcards and mistakes
  cfa-prep search free cash flow         A phrase can be typed without quotes
  cfa-prep search FCFE --regex           Use regex search
  cfa-prep search FCFE --no-fuzzy        Disable fuzzy matching for higher precision
  cfa-prep search FCFE --detail 2        Show the original data of the result 2
  cfa-prep quiz                          Start quizzing at the configured level (config level)
  cfa-prep quiz --no-randomize           Disable question/option shuffling
  cfa-prep stats                        Show quiz statistics and the review schedule
  cfa-prep mistake -a                    Log a mistake
  cfa-prep mistake -b                    Browse the questions by subject and module
  cfa-prep mistake --undo                Remove the mistake that was logged last
  cfa-prep mistake --import review.txt   Import the wrong answers of a quiz review
  cfa-prep recap                         View progress
  cfa-prep recap --update                Update progress
  cfa-prep recap --remove                Remove progress entries
  cfa-prep flashcard -a                  Manually add a flashcard (pick subject/module from curriculum)
  cfa-prep flashcard --review            Review flashcards (reveal answer or skip to next)
  cfa-prep ips personal                  Generate a personal IPS template
  cfa-prep ips inst                      Generate an institutional IPS template
  cfa-prep baii                          Launch the BA II Plus financial calculator

Data root (default ~/.cfa-prep) can be set via:
  cfa-prep config home /path/to/data, or the CFA_PREP_HOME environment variable.
        """,
    )

    # metavar keeps the usage line short; the full command list (with aliases) is still
    # shown in the "positional arguments" section below it.
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND", help="available commands")

    # init command
    _ = subparsers.add_parser("init", help="Initialize the data root directories and config")

    # config command
    p_config = subparsers.add_parser("config", help="View or set config (level, home)")
    _ = p_config.add_argument("config_key", choices=["level", "home"],
                              help="config key to view/set: level or home")
    _ = p_config.add_argument("config_value", nargs="?", default=None,
                              help="new value: the level (L1/L2/L3) or the data root path (for 'home')")

    # mistake command (alias: mis)
    p_mistake = subparsers.add_parser("mistake", aliases=["mis"], help="Log and view mistakes")
    _ = p_mistake.add_argument("-a", "--add", action="store_true", help="interactively log a mistake")
    _ = p_mistake.add_argument("-b", "--browse", action="store_true",
                              help="browse the questions by subject and module")
    _ = p_mistake.add_argument("-e", "--export", nargs="?", const="", default=None,
                              metavar="PATH",
                              help="export the mistake log as JSON (default: the data root)")
    _ = p_mistake.add_argument("--merge-duplicates", action="store_true",
                              help="merge the questions that are logged twice into one row")
    _ = p_mistake.add_argument("--check-duplicates", action="store_true",
                              help="show the questions that are logged twice")
    _ = p_mistake.add_argument("--undo", action="store_true",
                              help="remove the mistake that was logged last")
    _ = p_mistake.add_argument("--show-wrong", action="store_true",
                              help="show the answer that was given wrong next to the"
                                   + " correct one")
    _ = p_mistake.add_argument("--import", dest="import_file", metavar="FILE",
                              help="import the questions that were answered wrong"
                                   + " from the review of a quiz (a text file)")
    _ = p_mistake.add_argument("--subject", default=None,
                              help="subject of the imported questions"
                                   + " (default: the one of the curriculum)")
    _ = p_mistake.add_argument("--module", default=None,
                              help="module of the imported questions"
                                   + " (default: the one of the file)")

    # search command
    p_search = subparsers.add_parser("search", help="Search your curriculum, flashcards and mistakes")
    _ = p_search.add_argument("keyword", nargs="*", help="search keyword (several words form one phrase)")
    _ = p_search.add_argument("--regex", action="store_true", help="search using regular expressions")
    _ = p_search.add_argument("--no-fuzzy", action="store_true", help="disable fuzzy matching")
    _ = p_search.add_argument("--max-results", type=int, default=10,
                              help="maximum number of results per source (default 10)")
    _ = p_search.add_argument("--detail", type=int, default=None, metavar="N",
                              help="show the original data of the result N and stop")
    _ = p_search.add_argument("--show-wrong", action="store_true",
                              help="show the answer that was given wrong next to the"
                                   + " correct one")

    # quiz command
    p_quiz = subparsers.add_parser("quiz", help="Start quizzing (uses the configured level)")
    _ = p_quiz.add_argument("--no-randomize", dest="randomize", action="store_false", default=True,
                        help="disable question/option shuffling (randomized by default)")

    # stats command
    p_stats = subparsers.add_parser("stats", aliases=["stat"], help="Show quiz statistics and review schedule")
    _ = p_stats.add_argument("--reset", action="store_true", help="clear all stored quiz statistics")

    # recap command
    p_recap = subparsers.add_parser("recap", help="View/update study progress")
    _ = p_recap.add_argument("--update", action="store_true", help="interactively update progress")
    _ = p_recap.add_argument("--remove", action="store_true", help="interactively remove progress entries")

    # flashcard command (alias: flash)
    p_flash = subparsers.add_parser("flashcard", aliases=["flash"], help="Add or review flashcards")
    _ = p_flash.add_argument("--add", "-a", action="store_true", help="manually add a flashcard (select subject/module from curriculum)")
    _ = p_flash.add_argument("--review", "-r", action="store_true", help="review flashcards (reveal answer or skip to next)")

    # ips command
    p_ips = subparsers.add_parser("ips", help="Generate IPS templates")
    _ = p_ips.add_argument("type", nargs="?", default="personal",
                       help="IPS type: personal or inst/institutional")
    _ = p_ips.add_argument("--show", action="store_true", help="display the template content in the terminal")

    # baii command
    _ = subparsers.add_parser("baii", help="Interactive BA II Plus financial calculator")

    # curriculum command (alias: curri)
    p_curriculum = subparsers.add_parser("curriculum", aliases=["curri"], help="Manage the study curriculum (subjects + topics)")
    _ = p_curriculum.add_argument("action", nargs="?", choices=["seed", "import", "show"],
                              default="show", help="action: seed / import / show (default show)")
    _ = p_curriculum.add_argument("file", nargs="?", help="JSON file to import (for 'import' action)")

    args = parser.parse_args()
    args = cast(CLIArgs, cast(object, args))

    # Resolve the data root from config/home.env (or CFA_PREP_HOME) before dispatch
    load_home_env()

    if not args.command:
        parser.print_help()
        return

    # Normalize subcommand aliases before dispatch
    command_aliases = {
        "curri": "curriculum",
        "mis": "mistake",
        "flash": "flashcard",
        "stat": "stats",
    }
    args.command = command_aliases.get(args.command, args.command)

    # Dispatch commands
    commands = {
        "init": cmd_init,
        "config": cmd_config,
        "search": cmd_search,
        "quiz": cmd_quiz,
        "stats": cmd_stats,
        "mistake": cmd_mistake,
        "recap": cmd_recap,
        "flashcard": cmd_flashcard,
        "ips": cmd_ips,
        "baii": cmd_baii,
        "curriculum": cmd_curriculum,
    }

    if args.command in commands:
        try:
            commands[args.command](args)
        except KeyboardInterrupt:
            # Ctrl+C anywhere ends the command without a traceback
            print("\n👋 Cancelled.")
            sys.exit(130)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
