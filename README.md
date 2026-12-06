# CFA Prep CLI

> CFA exam prep CLI tool — smart quizzing · mistake analysis · progress tracking · flashcards · IPS templates

## Overview

CFA Prep CLI is a pure-Python command-line CFA study assistant covering all preparation needs for Levels I / II / III. It requires no third-party dependencies and works out of the box.

### Core Features

| Feature            | Description                                                        |
| ------------------ | ----------------------------------------------------------------- |
| **Search** | Search your curriculum, your flashcards and your mistake log, with regex and fuzzy matching |
| **Smart Quiz**      | L1 module review / L2 vignette / L3 scenario analysis, with mistake-priority questions |
| **Mistake Analysis** | Logs mistakes (MCQ or free-form), tracks subjects and modules, generates review suggestions |
| **Progress Tracking** | Maintains a study progress file, tracks mastered and fuzzy knowledge points |
| **Flashcards** | Manually add Q&A flashcards, selecting the subject/module from the curriculum, optionally with an image (a diagram or a chart) |
| **IPS Templates**    | L3 personal and institutional IPS templates with full frameworks |

## Quick Start

### 1. Install as `cfa-prep`

Install the package with pip so the `cfa-prep` command is available from anywhere:

```bash
pip install .
```

> For development, use an editable install so code changes take effect immediately:
> `pip install -e .`

Or use the one-click setup script for your platform (installs the package **plus the
dev extras** — including pytest — then initializes):

```bash
# Linux/macOS
./setup.sh

# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Both scripts install into a **specific interpreter** so that the package and pytest
always land in the same environment you run the tests with:

```bash
# Linux/macOS: pick the interpreter explicitly
CFA_PREP_PYTHON=/path/to/venv/bin/python ./setup.sh

# Windows (PowerShell): pick the interpreter explicitly
powershell -ExecutionPolicy Bypass -File setup.ps1 -Python C:\Users\me\.venvs\cfa-prep-cli\Scripts\python.exe
```

If no interpreter is given, the scripts use the active virtualenv (`VIRTUAL_ENV`),
then fall back to `python` / `py` on `PATH`. Installation prefers `uv pip install
--python <interpreter>` (works even when the virtualenv has no `pip` of its own) and
falls back to `<interpreter> -m pip install -e ".[dev]"`, bootstrapping `pip` with
`ensurepip` when needed.

### 2. Initialize the data root

```bash
cfa-prep init
```

This creates all directories, config, progress file, and IPS templates.

### 3. Configure the data root

By default, all data is stored under `~/.cfa-prep`. You can relocate it in three ways (highest priority first):

| Method | Example |
| ------ | ------- |
| **`CFA_PREP_HOME` env var** | `export CFA_PREP_HOME=/path/to/data` |
| **`config home <path>`** | `cfa-prep config home D:\cfa\data` (persisted in `<data_root>/config/home.env`) |

The data of each command lives in its own subfolder of the data root — see
[Data Root Layout](#data-root-layout).

### 4. Import your curriculum

```bash
cfa-prep curriculum import my-curriculum.json
```

### 5. Start using

```bash
cfa-prep search FCFE
```

## Command Reference

| Command                      | Description                  | Example                                        |
| ---------------------------- | ---------------------------- | ---------------------------------------------- |
| `init`                       | Initialize data root dirs and config | `cfa-prep init`                          |
| `config level`               | Show the current default level | `cfa-prep config level`                  |
| `config level L2`            | Set the default level (L1/L2/L3) | `cfa-prep config level L2`               |
| `config home`                | Show the data root directory path | `cfa-prep config home`                  |
| `config home <path>`         | Set the data root to an existing folder | `cfa-prep config home D:\cfa\data` |
| `search <keyword>`           | Search your curriculum, flashcards and mistakes | `cfa-prep search FCFE`      |
| `search --regex`             | Regex search                 | `cfa-prep search "FCF[EF]" --regex`            |
| `search --no-fuzzy`          | Exact matching only (higher precision) | `cfa-prep search FCFE --no-fuzzy`   |
| `search --detail N`          | Show the original data of the result N | `cfa-prep search FCFE --detail 2`      |
| `quiz`                       | Quiz at the configured level (set via `config level`) | `cfa-prep quiz`                          |
| `quiz --no-randomize`        | Disable question/option shuffling | `cfa-prep quiz --no-randomize`             |
| `stats`                      | Quiz statistics and review schedule | `cfa-prep stats`                        |
| `stats --reset`              | Clear all stored quiz statistics | `cfa-prep stats --reset`                    |
| `mistake`                    | Recent mistakes and the log by subject and module | `cfa-prep mistake`                    |
| `mistake -a`                 | Interactive mistake entry    | `cfa-prep mistake -a`                          |
| `mistake -b`                 | Browse the questions by subject and module | `cfa-prep mistake -b`              |
| `mistake --export`           | Export the mistake log to a readable JSON file | `cfa-prep mistake --export`      |
| `mistake --merge-duplicates` | Merge the questions that are logged twice into one row | `cfa-prep mistake --merge-duplicates` |
| `mistake --check-duplicates` | Show the questions that are logged twice (changes nothing) | `cfa-prep mistake --check-duplicates` |
| `mistake --undo` | Remove the mistake that was logged last | `cfa-prep mistake --undo` |
| `mistake -b --show-wrong` | Browse the questions and show the answer that was given wrong | `cfa-prep mistake -b --show-wrong` |
| `mistake --import <file>` | Import the questions that were answered wrong from the review of a quiz | `cfa-prep mistake --import review.txt` |
| `recap`                      | View study progress          | `cfa-prep recap`                               |
| `recap --update`             | Update study progress        | `cfa-prep recap --update`                      |
| `recap --remove`             | Remove progress entries      | `cfa-prep recap --remove`                      |
| `flashcard -a`               | Manually add a flashcard (select subject/module from the curriculum) | `cfa-prep flashcard -a` |
| `flashcard -a`               | Shorthand for `--add`        | `cfa-prep flashcard -a`                       |
| `flashcard --review`         | Review cards (reveal answer or skip) | `cfa-prep flashcard --review`           |
| `flashcard -r`               | Shorthand for `--review`     | `cfa-prep flashcard -r`                       |
| `ips personal`               | Generate personal IPS template | `cfa-prep ips personal`                       |
| `ips inst`                   | Generate institutional IPS template | `cfa-prep ips inst`                     |
| `baii`                       | Interactive BA II Plus financial calculator | `cfa-prep baii`                 |
| `curriculum seed`            | Create an empty curriculum    | `cfa-prep curriculum seed`                   |
| `curriculum import <file>`   | Replace curriculum from a JSON file | `cfa-prep curriculum import my.json`   |
| `curriculum show`            | Display the current curriculum | `cfa-prep curriculum show`                   |

> The data root can be set persistently with `cfa-prep config home ./my-data` or via the `CFA_PREP_HOME` environment variable, e.g. `export CFA_PREP_HOME=./my-data`.

## Search

`cfa-prep search <keyword>` looks the keyword up in **every source you have written**, so
one command covers your curriculum, your flashcards and the questions you got wrong:

| Source | Where it lives | What is searched |
| --- | --- | --- |
| 📘 Curriculum | `<data_root>/curriculum/curriculum.json` | module names and topic titles |
| 🗂️ Flashcards | `<data_root>/flashcards/flashcards.json` | question and answer |
| ❌ Mistake log | `<data_root>/mistakes/mistakes.db` | question, options and explanation |

Every hit shows where it came from:

```
============================================================
  🔍 Search: tariff
============================================================

Curriculum: 93 modules / 583 topics | Flashcards: 8 | Mistakes: 81

Found 3 result(s):

────────────────────────────────────────────────────────────
  📘 [1] 6.03 Trade Restrictions and Agreements—Tariffs, Quotas, and Export
      Subsidies | Economics > Module 6: International Trade (L1)

────────────────────────────────────────────────────────────
  ❌ [2] Which of the following trade restrictions is likely to result in the
      greatest welfare loss for the importing country? | Economics > Module 6:
      International Trade
────────────────────────────────────────────────────────────
  ...s is likely to result in the greatest welfare loss for the importing country?
  A tariff
  An import quota
  A voluntary export restraint
  With a voluntary export restraint,...

────────────────────────────────────────────────────────────
  ❌ [3] A large country can | Economics > Module 6: International Trade
────────────────────────────────────────────────────────────
  A large country can
  benefit by imposing a tariff.
  benefit with an export subsidy.
  not benefit from any trade restriction.
  By def...

  Type the number of a result to see its original data (Enter to quit):
  > 2
────────────────────────────────────────────────────────────
  📅 20260811  |  Economics | Module 6: International Trade  |  L1

  Which of the following trade restrictions is likely to result in the greatest welfare loss for the importing country?

    A. A tariff
    B. An import quota
    C. A voluntary export restraint

    Answer: C

  💡 With a voluntary export restraint, the price increase induced by restricting the quantity of imports (= quota rent for equivalent quota = tariff revenue for equivalent tariff) accrues to foreign exporters or the foreign government.
────────────────────────────────────────────────────────────

  Type the number of another result, 'm' for the module of the last one, or press Enter to quit:
  >
```

The search only shows a **snippet** of what was found. Type the **number of a result** to
see the **original entry** behind it: the topics of a curriculum module, the whole
flashcard (answer, table, pictures) or the whole mistake (table, options, the correct
answer, the explanation). Several results can be opened one after the other; an empty
answer ends it. `--detail N` shows one result right away and stops.

A mistake is shown by the **mistake browser** itself (`MistakeAnalyzer.print_mistake`),
so a search hit and `cfa-prep mistake -b` look exactly the same. Like the browser, only
the correct answer is marked — the answer that was given wrongly is not shown, so the
question can be read again. After a mistake has been opened, **`m`** shows the browser at
the module the mistake belongs to — every question of that module that is logged, in the
browser's own view.

The matches are **whole words**: `tariff` finds "a tariff" but not "tariffs" (use
`--regex "tariffs?"` to catch both). A phrase can be typed **without quotes** —
`cfa-prep search free cash flow` is the same as `cfa-prep search "free cash flow"`.
Fuzzy matching (an approximate spelling or an abbreviation) is applied per word as a
fallback; use `--no-fuzzy` for exact matching only, and `--regex` for a regular
expression. `--max-results` caps the hits **per source**, so one source can never hide
the others.

In the curriculum the **module is the unit**: a module whose name matches is one hit
on its own, otherwise every matching topic of that module is a hit. A curriculum hit
shows no snippet — the title already is the content. When it is opened, the **topics of
its module** are listed, so the whole unit is in front of you.

## Curriculum

The **curriculum** is the single source of truth for the subjects and topics you study
(per level L1/L2/L3). It drives quiz topic selection and (in a later pass) input
auto-correction and progress-coverage percentages.

There is **no bundled default scaffold** — the curriculum starts empty and is populated
by you via `cfa-prep curriculum import`. `cfa-prep init` only creates an empty
`curriculum/curriculum.json`. Because actual CFA curriculum text is copyrighted by CFA
Institute, you should provide your own legally-owned material (your notes, or a topic
list you export yourself).

The curriculum is stored at `<data_root>/curriculum/curriculum.json` with this shape — each
subject maps to one or more **modules**, and each module maps to a list of topics:

```json
{
  "L1": {
    "Financial Statement Analysis": {
      "Module 1: Analysis Framework": [
        "1.01 Introduction to financial statement analysis",
        "1.02 Financial reporting standards"
      ],
      "Module 2: The Financial Statements": [
        "2.01 Understanding the income statement",
        "2.02 Understanding the balance sheet"
      ]
    }
  }
}
```

A subject can also be provided as a plain list of topics — those get wrapped under a
default module named `General` automatically. Modules are first-class: the quiz draws
topics grouped by module, and progress can be tracked per-module.

### Commands

```bash
# Show the current curriculum
cfa-prep curriculum show

# Create an empty curriculum file (no-op if one already exists)
cfa-prep curriculum seed

# Replace the curriculum with your own JSON file
cfa-prep curriculum import /path/to/my-curriculum.json
```

The quiz engine draws its topic pool from the curriculum automatically — no other
configuration needed.

## Quiz Statistics & Smart Review

The statistics hold **questions only** — the mistakes you logged and answered again.
Each of them keeps its own schedule in `<data_root>/progress/quiz_stats.json`, and the
next quiz is built from those statistics so that weak and forgotten material comes back
first — while things you already know are asked less often.

A curriculum topic has no record of its own: the CLI shows you the topics of a module
and you answer them from your own book, so the tool never sees the question. What it
knows about a topic is what the mistake log tells it — which **module** the mistakes
belong to. The module is therefore the unit the quiz reviews.

The data is split across two files, because the two halves have different jobs:

| File | Holds | Used for |
| --- | --- | --- |
| `progress/quiz_stats.json` | Per-question scheduling state | Choosing which questions to ask |
| `progress/quiz_sessions.json` | The totals of every day (capped at 180 days) | Reporting overall accuracy |

The per-question file is the one on the hot path — it is read and written once per quiz,
not once per answer.

The session history is kept as **the totals of every day and level**, not as one entry
per session:

```json
{
  "version": 2,
  "updated": "2026-11-18",
  "days": {
    "2026-11-08": {"L1": {"sessions": 7, "total": 9, "correct": 7, "wrong": 1, "skipped": 1}}
  }
}
```

Only the sums are ever read, so storing them is enough — the file stays small and grows
with the **days** you quiz, not with the sessions.

### Question identity

A logged mistake is stored under a short hash of the question's identity instead of its
full text:

| Entry | Key | Example |
| --- | --- | --- |
| Logged mistake | `q:` + hash(question text + options) | `q:9d5498fe9b6bfe5f` |

The options are part of the identity because two different questions can share the same
stem, but the **correct answer is not** — re-logging a question with a fixed answer keeps
its history attached. The hash ignores cosmetic whitespace and case and does not depend
on the order the options are displayed in, so a question that was logged twice still
counts as one question.

The id is created **once**, when the mistake is logged, and stored as the primary key of
its row in the database (`mistakes.db`):

```json
{
  "date": "20261108",
  "subject": "Financial Statement Analysis",
  "module": "Module 3: Financial Statements",
  "question": "An independent audit report is most likely to provide:",
  "question_id": "q:9d5498fe9b6bfe5f",
  "options": ["absolute assurance ...", "a qualified opinion ...", "reasonable assurance ..."],
  "..."
}
```

The database is the single source of truth for the id: the quiz engine reads it from
there instead of deriving it again, and a mistake that is re-logged after a wrong answer
carries the id of the original question. The statistics file only refers to that id.

Because the id is the identity of a question, a question that is logged again **updates
its record** instead of writing a second copy of it:

```json
{
  "date": "20261108",
  "last_date": "20261118",
  "attempts": 4,
  "wrong_answers": ["a qualified opinion", "absolute assurance"],
  "..."
}
```

- `attempts` counts how often the question was answered wrong.
- `last_date` is the date of the last attempt; `date` stays the first one.
- `wrong_answers` holds the answers that were wrong, each one once, the most recent
  one last — it shows the traps that were taken.
- What was typed by hand (the explanation, the options, the table) is kept, so an
  automatic entry — the quiz re-logging a repeated mistake — never wipes it.

The log therefore grows with the **questions**, not with the attempts. The attempts are
kept in the record, but they are **not shown**: the breakdown counts the questions
(`3 | Economics > Module 6`) and the browse view shows the questions themselves,
without pointing at the old mistakes.

### Recognising a question that is already logged

When a question is typed in, the log looks for it first and asks whether it is
logged again. The question is matched on a **key** that ignores what is only
cosmetic: the case, the spacing and the punctuation that closes the sentence.
`... most likely` and `... most likely:` are the same question, so the second
one is recognised and the record is **updated** instead of being written twice.

The options decide between two questions that share the same stem, and the record
that is updated keeps its id — the quiz statistics stay attached to it.

Questions that were logged twice before this rule existed can be looked at first and
cleaned up afterwards:

```
cfa-prep mistake --check-duplicates      # shows the groups, changes nothing
cfa-prep mistake --merge-duplicates       # merges them
```

Two questions are the **same question** when the key of the question and the **same
options** belong to them — the options in any order, and the case, the spacing and the
punctuation that closes the sentence do not count. Two questions that share the question
but have **other options** are different questions: they are listed apart and are
**never merged**.

The merge keeps the **oldest** row — it holds the id and the first date — and folds the
attempts of the other rows into it. The texts are written the most careful way:

- a text that ends with punctuation wins over the same text without it
  (`... owners in:` beats `... owners in`);
- the options are matched on their key, so a different order is no problem, and the
  answers are written the way the option they belong to is;
- a sentence starts with a capital letter, so `tax disadvantage for owners...` becomes
  `Tax disadvantage for owners...`;
- what was typed by hand (the explanation, the options, the answer) is never lost.

When the rows of a group do not agree on the **correct answer**, you are asked which one
is right — the answer of before is kept when you press Enter, and the prompt shows what
that is. When the rows do not agree on the **explanation**, you are asked about it as
well, in the same way.

When the correct answer changes, the wrong answers that were saved for the answer of
before are **cleared**: they were wrong for that answer. When the answer stays the same,
they are kept and folded together.

### Storage: a database, not a growing JSON file

The mistake log lives in `<data_root>/mistakes/mistakes.db`, a SQLite database that ships
with Python (no extra dependency). One row per question, keyed by `question_id`, so a
new attempt is a single `INSERT … ON CONFLICT DO UPDATE` instead of reading and
rewriting the whole file. Lookups (by subject and module, by question text) use indexes,
so the browse view and the search only touch the rows they need.

The answers are stored **compact**: an answer that is one of the options is written as the
letter of that option (`@B`), because the text of the option is already in the row — it is
not written a second time. An answer that is a free text (a number for instance) is kept
as it is.

To look at the log with your own tools — or to move it to another machine — export it as
a readable JSON file:

```
cfa-prep mistake --export                # <data_root>/mistakes/mistakes-export.json
cfa-prep mistake --export my-log.json    # a file of your choice
```

Every JSON file of the data root is written to a temporary file first and then moved
over the old one, so an interrupted write can never destroy the file that was there.

The topic is **not** stored with the entry. A question belongs to a topic, but that link
lives where the truth is: the curriculum owns the curriculum topics, and the mistake
log owns the logged mistakes. The quiz engine joins the two when it selects what to
ask, so the statistics file stays a pure store of questions.

### Mistake attribution: subject + module

A mistake is attributed to its **subject and module**, both taken from the curriculum.
No topic is recorded — a topic typed by the user can be wrong, while the subject/module
pair is always a curriculum value. The module is therefore **required**: a mistake
without one cannot be attributed and is rejected.

| Value | Trust | Recorded with the mistake |
| --- | --- | --- |
| Subject | Curriculum value | ✅ |
| Module | Curriculum value | ✅ (required) |
| Topic | Typed by the user | ❌ not recorded |

The **module is the unit the quiz reviews**. A mistake belongs to a module, the module
carries the score, and the quiz asks you about the modules you are weak in:

- the **questions** are the logged mistakes, at most **2 per module**, so a single weak
  module cannot take over the session. Ten questions under that cap therefore cover at
  least **5 modules**; modules with a thin history push the count up.
- the **material** is the topic list of the modules those questions came from, plus one
  module without mistakes so that new material keeps coming back.

Nothing is tracked per topic: the topic list of a module is material to work through,
not a queue of items, so the whole list is shown every time.

### Questions that come with a table

A question often refers to a small table. While logging a mistake the table is pasted
**right below the question** — one line per row, the columns separated by tabs, and a
blank line ends it. There is no extra question to answer: without a table the first
blank line simply ends the block.

```
Question text [Module 2: Analyzing Income Statements] (blank to finish): Based on the table below, which ratio improved the most?
  Paste the table below the question (blank line if there is none):
	Year 1	Year 2
	Days sales outstanding	85	76
	Days of inventory on hand	136	129
	Days payable outstanding	29	13

  📊 Table:
                               Year 1  Year 2
    ─────────────────────────  ──────  ──────
    Days sales outstanding         85      76
    Days of inventory on hand     136     129
    Days payable outstanding       29      13
```

The table is stored with the mistake and shown aligned again every time the question
comes back in the quiz. The first column holds the row labels, so its header cell is
empty (a leading tab); a column of numbers is right-aligned.

### Going back while you type

Every step of the question can be reached again. The same four keys work in the
question, in the table and in every field after it:

| Key | What it does |
| --- | --- |
| `\b` | go one step back — the step is asked again |
| `\c` | clear the step — what was typed in it is dropped and it is asked again |
| `\r` | start the question over — the answers of the attempt are dropped |
| `\q` | leave the session — nothing of the current question is saved |

```
  (\b = one step back, \c = clear this step, \r = start over, \q = leave)
Question text [Module 2: Analyzing Income Statements] (blank to finish): Based on the table below, which ratio improved the most?
  Paste the table below the question (press Enter if there is none):
	Year 1	Year 2
	Days sales outstanding	85	76

  📊 Table:
  ...
  Enter the 3 answer options:
    A: ...
    B: ...
    C: ...
\b                                    ← one step back: the table is asked again
                                    ← Enter keeps the table of before
\c                                    ← the table is cleared: it is dropped
  🧹 Cleared the table.
```

What is typed before is **kept**: the table that was pasted is not lost when the
question is typed again, and the explanation of before stays when you come back to it.
**`\c` is the way to drop it**: the value of the step is cleared, the step is asked
again and the old value is gone — a table can be taken back this way.
The same keys work in the picker of the subject and the module — `\b` there goes back
to the list of subjects.

### Undoing the mistake you saved by accident

```bash
cfa-prep mistake --undo
```

The question that was logged last is removed, and it is shown before it goes.

### Importing the wrong answers of a quiz

The review of a practice quiz — the page that shows every question with its options, the
feedback of the options and the answer you gave — can be saved as a text file and
imported:

```bash
cfa-prep mistake --import temp.txt
```

Only the questions that were **answered wrong** are mistakes, so only those are written
into the log. For every one of them the log holds:

| Part of the record | Where it comes from |
| --- | --- |
| the question | the text in front of the options (the table of a question is kept apart and shown aligned again) |
| the options | the three options of the quiz, in the order A, B, C |
| the correct answer | the option the marker `Correct answer:` introduces |
| the wrong answer | the option the marker `Incorrect answer:` introduces — the one you chose |
| the explanation | the feedback of the correct answer, without the `Correct because` of the source |

The **subject and the module** are taken from the file itself (the topic and the module
line at its head) and the subject is looked up in the curriculum. When the curriculum does
not know the module, name them yourself:

```bash
cfa-prep mistake --import temp.txt --subject "Ethical and Professional Standards" \
                                  --module "Module 3: Guidance for Standards I–VII"
```

A question that the log holds already is **never written a second time**: the options
decide (two questions may share a text but not their options), and the text is compared
without the bullets and the closing punctuation — a question that was logged with a `*`
instead of a `•` is recognised as the same one. The import says what it did:

```
89 question(s) in the file, 89 answered wrong, 39 imported, 50 already in the log
  subject : Ethical and Professional Standards | Module 3: Guidance for Standards I–VII | L1
```

### Browsing your questions

`cfa-prep mistake -b` (alias `cfa-prep mis -b`) lets you pick the **subject and the
module** and then shows every question of that module in full — the question, its
table, the options, the **answer** (`Answer: B`) and the explanation.

While browsing, the answer that **you gave** is left out: the point is to read the
question again, not to look at the old mistake. With `--show-wrong` it is shown as
well, so the trap that was taken comes back into sight:

```
    Answer: B
    Your last wrong answer: A
```

`Your last wrong answer` is the answer of your **most recent attempt**; when the question
was logged more than once, the wrong answers of the attempts before that are listed
under it as `Wrong answers before:` — the latest of them first.

The same flag works for a search (`cfa-prep search FCFE --show-wrong`).

Only the subjects and modules that have questions are listed, in **curriculum order**,
and each of them shows how many questions it holds:

```
  Subject:
    [1] Quantitative Methods (4)
    [2] Economics (18)
    [3] Corporate Issuers (22)
    ...
    > 2

  Module:
    [1] Module 2: Understanding Business Cycles (8)
    [2] Module 3: Fiscal Policy (5)
    [3] Module 6: International Trade (5)
    > 1

  📝 8 in Economics | Module 2: Understanding Business Cycles

────────────────────────────────────────────────────────────
  📅 20260811  |  Economics | Module 2: Understanding Business Cycles  |  L1

  The interest rate spread between 10-year treasury yields and overnight borrowing rates most likely

    A. is a lagging economic indicator
    B. decreases when the market expects an economic downturn
    C. increases as the market expects future short-term interest rates to decrease

    Answer: B

  💡 long-term yields express market expectations about the direction of short-term interest rates…
────────────────────────────────────────────────────────────
```

### Where the mistake log is summarized

A logging session (`cfa-prep mistake -a`) covers a single subject and module and ends
with one line that says what was added:

```
✅ Session complete — 1 mistake saved for Economics > Module 6: International Trade.
```

The **full summary** of the whole log — every subject and module — belongs to
`cfa-prep mistake` (alias `cfa-prep mis`). The order is the **curriculum order**: the
subjects as they appear in the exam, and inside a subject the modules in their
curriculum order:

```
--- Mistake log by subject and module (41 mistakes) ---
  8 | Economics > Module 2: Understanding Business Cycles
  5 | Economics > Module 3: Fiscal Policy
  5 | Economics > Module 6: International Trade
  5 | Corporate Issuers > Module 1: Organizational Forms, Corporate Issuer Features, and Ownership
  7 | Financial Statement Analysis > Module 1: Introduction to Financial Statement Analysis
  ...
```

### How it works

Every logged mistake keeps its own schedule (a spaced-repetition style model):

| Outcome | Effect |
| --- | --- |
| ✅ Correct | It rests for longer (1 → 3 → 7 → 14 days, then `interval × ease`), and its **ease** grows, so it is selected less often. |
| ❌ Wrong | It is due **immediately** (0 days) and its ease drops, so it is selected more often. |
| ⏭️ Skipped | **Nothing is stored.** The question was never really tested, so it stays unseen, keeps the high priority of a new question and comes back in the next session. |

Questions are then scored by **priority**:

```
priority = overdue(≤ +3.0) + 4.0·wrong_ratio + 0.8·min(wrong, 5)
           − 2.0·min(streak/3, 1)
```

A module is as urgent as the most urgent mistake logged in it, and a module without any
mistake counts as unseen. That way one badly known question lifts the whole module,
while a module whose mistakes are all mastered is pushed back. The questions of a quiz
are the most urgent ones — the ones that are due or that you keep getting wrong come
first.

The due date is **not stored** in `quiz_stats.json` — it is always derived as
`last_seen + interval_days`, so there is a single source of truth and the two can
never drift apart. Only `interval_days` is persisted, because for a long streak it
depends on the previous interval and cannot be recomputed from the current streak
alone.

### Answering

The quiz replays your logged mistakes as real multiple-choice questions and scores them
automatically — the correct answer is part of the mistake record. At most **2 questions
per module** are replayed, so the review spreads over your weak modules instead of
repeating the same one.

The curriculum topics are material, not questions: the CLI shows the topics of the
modules under review and you work through them from your book, so there is nothing to
grade and nothing to record. If you get one wrong, log it with `cfa-prep mistake -a` —
the module it belongs to then comes back first in the next quiz.

### Viewing the statistics

```bash
cfa-prep stats           # accuracy, weakest subjects, questions to review, due list
cfa-prep stats --reset   # clear all stored statistics
```

## Flashcards

Flashcards are created **manually** — there is no automatic Q&A extraction. Run the
interactive add flow, pick the **subject** and **module** from the curriculum, then
enter the front (question) and back (answer):

```bash
cfa-prep flashcard -a    # or: cfa-prep flashcard -a
```

- Leaving the subject blank **finishes** the session.
- After picking a subject you **must** pick a module to add a card (blank also finishes).
- The session reports how many flashcards were added, e.g. `Finished adding 2 flashcards.`

The same keys as in the mistake log work here: `\b` goes one step back, `\c` clears the
step, `\r` starts the card over and `\q` leaves the session. The caption of a picture
is only asked for when there is a picture, and the table that was pasted is kept when
you go back — `\c` drops it.

Cards are stored at `<data_root>/flashcards/flashcards.json`. You can add several cards
in one session — after saving one, the subject/module picker is shown again.

### Flashcards with a table

A card may refer to a **table**. It is pasted after the answer, one line per row, the
columns separated by tabs (or by two or more spaces); the first line is the header and
a blank line ends the table:

```
Question (blank to finish): Compare the working capital of the two years
Answer: It falls, because the cash cycle shortens
  Paste the table of the card (blank line if there is none):
	        	Year 1	Year 2
	DSO	85	76
	DIO	45	38

  📊 Table:
         Year 1  Year 2
    ───  ──────  ──────
    DSO      85      76
    DIO      45      38
```

The table is stored with the card and shown again — aligned — every time the card is
reviewed, **together with the answer**. In the Markdown export it becomes a real
Markdown table.

### Flashcards with an image

A card can carry a **picture** (a diagram, a chart, a formula sheet). After the answer
(and the table, if there is one) you are asked for an image path and a caption:

```
Answer: Spot rates by maturity
Image path (blank for none): C:\Users\you\Pictures\curve.png
Caption (blank for none): Spot vs forward curve
  📷 Image attached: images/e3865f2a9bbd8fdc.png
```

- The path may be **pasted** (Windows Terminal puts it in quotes — the quotes are removed).
- The file is **copied** into `<data_root>/flashcards/images/` under a content-hash name,
  so the card keeps working when the data root moves. Only the relative path is stored.
- PNG, JPG, JPEG, WEBP and BMP are accepted (max 10 MB).
- The picture belongs to the **question**, so it is listed before the answer is revealed.

The picture is **never redrawn in the terminal** — a drawing of a diagram is not
reliable enough to study from (the labels inside it become unreadable). The card only
shows where the file is, and the picture itself is opened in the **image viewer of the system**:

```
  📷 1 image(s) attached

     📁 C:\Users\you\.cfa-prep\flashcards\images\e3865f2a9bbd8fdc.png
     🖼️  Spot vs forward curve
     (press 'o' to open it in the image viewer)
```

### Reviewing flashcards

Review the cards you've saved — see each question, reveal the answer, or skip to the
next card. **Running `flashcard` with no argument defaults to review** (use `--add`
to create cards instead):

```bash
cfa-prep flashcard             # review (default)
cfa-prep flashcard --review    # or: cfa-prep flashcard -r
```

You can optionally filter by **subject** (blank reviews all). For each card:

- `[Enter]` reveals the answer — **with it come the table and the picture** of the card
- `[n]` skips to the next card without revealing the answer
- `[b]` goes back to the previous card
- `[q]` quits the review

After the answer was revealed, these keys are added for a card **with an image**:

- `[o]` opens the picture in the image viewer of the system (the only way to see it)
- `[s]` prints the path of the picture (for `code <path>` or copying it)

The `[o]` option only shows up when the picture is still on the disk — a picture that
was deleted is reported as `⚠️ … (not found)` and there is nothing to open.

## BA II Plus Calculator

Launch an interactive emulator of the Texas Instruments **BA II Plus** financial
calculator used in the CFA exams:

```bash
cfa-prep baii
```

Type a command and optionally a value; use `HELP` for the command list and
`QUIT` to exit. Commands are kept short (no `/`) for fast entry:

| Command              | Description                                        |
| -------------------- | -------------------------------------------------- |
| `N` `IY` `PV` `PMT` `FV` `<v>` | Set a TVM register                     |
| `CPT <N\|IY\|PV\|PMT\|FV>`   | Solve a TVM register                  |
| `CF <amount> [freq]` | Add a cash flow (`CF0` is the first entry)          |
| `NPV <rate%>`        | Net present value at an annual rate                 |
| `IRR`                | Internal rate of return (annual %)                  |
| `STAT <x...>`        | One-variable statistics (mean, sample SD `Sx`)      |
| `STAT2 <x y...>`     | Two-variable statistics (slope, intercept, corr)    |
| `CHG <old> <new>`    | Percent change                                      |
| `RESET`              | Clear all registers                                 |
| `HELP` / `QUIT`      | Help / exit                                         |

You can also type a raw arithmetic expression for quick calculations
(`+ - * / // % **`, parentheses, and `^` for exponentiation are supported):

```
baii> 1+2             → = 3
baii> 2^10            → = 1,024
baii> 3*(4-1)^2       → = 27
baii> 100/3           → = 33.3333
```

Example session:

```
baii> PV 1000
baii> IY 5
baii> N 10
baii> PMT 0
baii> CPT FV          → FV = -1628.8946   (BA II Plus sign convention)
```

## Repository Layout

```
cfa-prep-cli/
├── README.md                    # This file
├── setup.sh                     # One-click setup script (Linux/macOS)
├── setup.ps1                    # One-click setup script (Windows/PowerShell)
├── pyproject.toml               # Packaging config (installs `cfa-prep` command)
├── .gitignore
├── cfa_prep/                    # The installable package
│   ├── __init__.py
│   ├── __main__.py              # enables `python -m cfa_prep`
│   ├── main.py                  # CLI entry point
│   ├── search.py                # Unified search (flashcards + mistake log)
│   ├── quiz_engine.py           # Quiz engine
│   ├── quiz_stats.py            # Quiz statistics, spaced-repetition scheduling, smart selection
│   ├── mistake_analyzer.py      # Mistake analyzer
│   ├── import_mistakes.py       # Import of the wrong answers of a quiz review
│   ├── progress_tracker.py      # Progress tracking
│   ├── flashcard_generator.py   # Manual flashcard management
│   ├── images.py                # Image attachment: copy the picture into the data root, open it in the viewer
│   ├── ips_builder.py           # IPS template building
│   ├── curriculum.py            # Curriculum module (subjects + topics per level)
│   ├── baii_calculator.py       # BA II Plus financial calculator emulator
│   └── utils.py                 # General utility functions (incl. data-root resolution)
└── tests/
    ├── run_all.py               # Standalone runner (works without pytest)
    ├── test_utils.py            # Data root, fuzzy match, context, keywords
    ├── test_config.py           # Settings and the data root (home.env)
    ├── test_curriculum.py       # Curriculum seed/load and normalization
    ├── test_mistake_analyzer.py # Mistake log, browsing, Ctrl+C, tables
    ├── test_import_mistakes.py  # Import of a quiz review into the mistake log
    ├── test_quiz.py             # Quiz engine, replay, stats
    ├── test_search.py           # Unified search
    ├── test_flashcard.py        # Flashcards and review
    ├── test_images.py           # Image attachment: copying the picture, cleaning a path, opening the viewer
    ├── test_progress.py         # Progress tracker
    ├── test_ips_builder.py      # IPS template builder
    ├── test_baii_calculator.py  # BA II Plus emulator
    └── test_tables.py           # Table parsing and aligned rendering
```

### Data Root Layout

Data files are stored under the configured data root (`~/.cfa-prep` by default).
Every folder belongs to one command:

| Folder | Command | Content |
| --- | --- | --- |
| `flashcards/` | `cfa-prep flashcard` | `flashcards.json` (manually added), `images/` (the pictures of the cards) |
| `mistakes/` | `cfa-prep mistake` | `mistakes.db` (auto-generated), `mistakes-export.json` (optional export) |
| `curriculum/` | `cfa-prep curriculum` | `curriculum.json` (subjects, modules, topics) |
| `progress/` | `cfa-prep recap` / `cfa-prep stats` | `progress.json`, `quiz_stats.json`, `quiz_sessions.json` |
| `templates/` | `cfa-prep ips` | IPS templates |
| `config/` | `cfa-prep config` | `settings.json`, `home.env` |

```
~/.cfa-prep/
├── mistakes/                 # Mistake log (mistakes.db — auto-generated)
├── progress/                 # Progress files (progress.json, quiz_stats.json, quiz_sessions.json — auto-generated)
├── flashcards/               # Flashcards (flashcards.json, manually added)
│   └── images/               # The pictures of the flashcards (manually added)
├── curriculum/               # Curriculum (curriculum.json)
├── templates/                # IPS templates
└── config/
    ├── settings.json         # Configuration (level, directory names)
    └── home.env              # Persisted data root (written by `config home <path>`)
```

## Running Tests

Install the dev dependencies (once), then run it from the project root:

```bash
pip install -e ".[dev]"   # installs pytest + pytest-cov as dev dependencies
python -m pytest
```

> Install into the **same interpreter** you run the tests with. A virtualenv that
> has no `pip` of its own (created by `uv`/`virtualenv`) can be set up with:
> `uv pip install --python <venv-python> -e ".[dev]"`.
> Running `python -m pytest` from a different interpreter than the one you installed
> into fails with `No module named pytest`.

### Test coverage

Coverage is provided by `pytest-cov` (installed by the `dev` extra):

```bash
python -m pytest --cov=cfa_prep --cov-report=term-missing   # terminal report
python -m pytest --cov=cfa_prep --cov-report=html            # HTML report in htmlcov/
python -m pytest --cov=cfa_prep --cov-report=xml             # CI-friendly XML
```

If `pytest-cov` is missing, install it into the same interpreter:

```bash
uv pip install --python <venv-python> pytest-cov   # or: <venv-python> -m pip install pytest-cov
```

Coverage defaults (`source = ["cfa_prep"]`, branch coverage, missing lines shown) are
configured in `[tool.coverage.*]` in `pyproject.toml`.

Pytest discovers tests in `tests/` (configured via `[tool.pytest.ini_options]`
in `pyproject.toml`, including the project-root `pythonpath` so imports resolve).
This is also what the VS Code Python Test Explorer uses to discover and run the
tests.

The suite is split by module: one test file per source module
(`test_mistake_analyzer.py`, `test_quiz.py`, `test_tables.py`, ...), so a failure
points straight at the module it comes from.

If you prefer to run the tests without pytest, use the standalone runner:

```bash
python tests/run_all.py
```

It walks every `tests/test_*.py` file, runs each `test_*` function and prints a
summary line (`Test results: N passed / M failed / T total`).

## Tech Stack

- **Language**: Python 3.10+
- **Runtime dependencies**: zero external dependencies, Python standard library only
- **Dev dependencies**: pytest, pytest-cov (for running/discovering the test suite and coverage)
- **Encoding**: UTF-8
- **Compatibility**: Windows / macOS / Linux

---

Built with CodeBuddy · CFA Prep CLI v1.0
