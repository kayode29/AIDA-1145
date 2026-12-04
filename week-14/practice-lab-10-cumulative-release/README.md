# Practice Lab 10: Can the morning operations report be released?

**AIDA 1145 · fully worked, ungraded practice · cumulative pipeline assessment**

A retail operations team wants a 9:00 a.m. regional workload-value report. The source delivers event versions over time; site assignments are maintained in a separate reference file. A successful join or a plausible grand total is not enough: missing events, retries, late updates, and reference gaps can each change the decision.

This practice combines ingestion, validation, transformation, analytical modeling, testing, observability, and recovery. The supplied code is complete. Run it, inspect its evidence, and explain *why* each run is held or passed. The graded lab is a distinct case that you will implement yourself.

## What you will produce

Retain for your own review:

1. An initial run summary, row ledger, and reference-match diagnostics.
2. A second run using the later event snapshot but the original reference, showing which problem remains.
3. A recovered passing summary, ledger, diagnostics, fact table, and regional report.
4. A repeated passing run and a negative-test run, with their evidence.
5. A short decision note connecting the evidence to the release decision and identifying a limitation.

Practice is ungraded. Follow your instructor's directions if a practice push is requested.

## Prepare the files

Use Python 3.10 or later. Python's built-in SQLite and standard library are sufficient; no database server, API, network access, or paid package is needed to run the exercise. All data is fictional.

If you already have the private instructor practice repository, pull its current version after checking your local changes. Otherwise, after accepting your course invitation:

```bash
git clone https://github.com/stem-ai-studio-classroom/AIDA_1145_Practical_Lab_Examples.git
cd AIDA_1145_Practical_Lab_Examples/week-14/practice-lab-10-cumulative-release
```

Open a terminal in this lab folder. On Windows, `py` may replace `python`. Students can pull from the instructor repository but do not push their work to it.

| File | Meaning |
|---|---|
| `data/initial.csv`, `manifest_initial.json` | First snapshot, through 09:00. |
| `data/recovered.csv`, `manifest_recovered.json` | Later snapshot, through 09:30, for the same event-time reporting cutoff. |
| `data/site_candidate.csv`, `site_approved.csv` | First and corrected site-to-region reference versions. |
| `data/source_update.md` | The source/reference owner's explanation. |
| `pipeline.py` | Complete Python and SQLite solution. |
| `expected/` | Example run evidence and passing outputs. |

Each command needs a **new output folder**. The program refuses to overwrite an existing attempt. Use another folder name on a repeat; never erase evidence merely to make a command work.

## 1. Read the contract and select the fact grain

A fact represents **one selected version of one event ID**. A snapshot may include an identical replay or a later revision. Under this exercise's rules, validation occurs first. An exact repeat of the same normalized event fields and revision is a replay. For an ID with no conflicting valid rows, the highest valid revision is selected; lower valid revisions are superseded. If two valid rows for the same ID and revision disagree, all distinct valid candidate versions for that ID are errors, and the batch is held. Identical extra copies remain replays. An invalid input row is an error even if another row for its ID is valid.

Account for each input row once:

```text
input = selected events + superseded rows + replays + error rows
```

The manifest identifies the expected event IDs, the reporting cutoff, and the snapshot as-of time. An event is in scope when `event_time_utc <= cutoff_utc` and its version has `arrived_at_utc <= snapshot_as_of_utc`. An arrival **after** the cutoff can still represent an event that happened **before** it. The expected-ID set must equal the selected-ID set; matching counts alone can hide a missing and an unexpected ID.

The selected event's `site_id` is matched to the site history using the event's date and a half-open interval:

```text
valid_from <= event_date < valid_to
```

Each selected event must have **exactly one** matching site version. Zero matches can omit a fact; multiple matches can duplicate it. All selected IDs, valid rows, reference matches, row accounting, and total reconciliation must pass before a report is released.

## 2. Diagnose the first snapshot

```bash
python pipeline.py data/manifest_initial.json data/initial.csv data/site_candidate.csv runs/initial
```

Read `runs/initial/summary.json`, `row_ledger.csv`, and `join_diagnostics.csv`. The initial source has 4 rows: 3 selected events, 1 replay, 0 superseded rows, and 0 errors. A04 is missing from the selected-ID set. A02 has **two** site matches and A03 has **zero**. The run is `HOLD`; there must be no `facts.csv` or `region_report.csv` in this folder.

```text
4 input rows = 3 selected + 0 superseded + 1 replay + 0 errors
```

The selected source value is 1,600 cents, but it is a diagnostic subtotal, not a complete published report. An ordinary inner join would duplicate A02's 600 cents and drop A03's 400 cents, producing 1,800 cents for the partial source. The two errors can conceal one another in a grand total; inspect match counts and event IDs, not just the sum.

## 3. Separate the arrival problem from the reference problem

The source owner supplies a later snapshot and a reference correction. First test the recovered events against the **old** reference:

```bash
python pipeline.py data/manifest_recovered.json data/recovered.csv data/site_candidate.csv runs/recovered-old-reference
```

The recovered source has 6 rows: 4 selected, 1 superseded, 1 replay, and 0 errors. A03 revision 2 replaces revision 1 for the fact; A04 is now present. Both arrived after 09:00 but occurred before the 09:00 event-time cutoff and arrived by the later 09:30 snapshot. The selected-ID set is complete, but the candidate reference still gives A02 two matches and A03/A04 zero matches. The run remains `HOLD` and writes no report.

This experiment isolates the two dependencies. A corrected source does not automatically repair an overlapping or incomplete reference table.

## 4. Run with the approved reference

```bash
python pipeline.py data/manifest_recovered.json data/recovered.csv data/site_approved.csv runs/recovered-approved
```

Inspect the new summary, ledger, match diagnostics, `facts.csv`, and `region_report.csv`. Expect 4 selected facts, no missing or ambiguous matches, and `PASS`.

The calculated event amount is integer cents:

```text
amount_cents = selected units × selected unit_cents
A03 revision 2 = 2 × 400 = 800 cents
```

The passing regional totals are East **600**, West **600**, and North **1,200** cents: **2,400 cents** in total. The selected-event total must equal the fact and report total. Four selected IDs produce four fact rows. The SHA-256 hashes in the summary identify the exact manifest, source, and reference bytes used; they do not prove the data is truthful or authenticate its origin.

## 5. Follow the code and the release gate

Trace `pipeline.py` in this order:

1. Read and fingerprint the manifest, event snapshot, and reference. Validate required columns and the expected-ID list.
2. Parse UTC timestamps, validate each row, classify replays and conflicts, and select the highest valid revision for each conflict-free ID. The ledger identifies the source line and its classification.
3. Compare selected IDs with the manifest and reconcile every input row. An error, missing ID, unexpected ID, or failed ledger holds the batch.
4. Load site histories into local SQLite. For each selected event, find the site rows whose half-open interval contains its event date. Save match counts even when a run is held.
5. Build facts only for unique matches. Release a fact table and regional report only after all gates pass and the report amount equals the selected-event amount.

A processing attempt can exit normally after recording `HOLD`. Read the summary's `status` and `failures`; a process exit code alone is not the business release decision. If a fatal input or reference error occurs before matching, a summary and any ledger evidence accumulated so far are still written, but final counts or join diagnostics may not be available.

## 6. Test repeatability and a failure

Repeat the passing command with `runs/repeat` as the output. Compare selected counts, facts, totals, and input hashes with `runs/recovered-approved`. Identical inputs should produce the same business output without appending a second copy of the batch.

For a negative test, copy `data/recovered.csv` to a new file and append a row with the **same event ID and revision as A02 but a different units value**, leaving all other fields the same. Run the copy with the recovered manifest and approved reference into `runs/conflict`. The run must hold, classify the conflict, and produce no report. Keep the original source unchanged. Record the command and evidence in your notes.

## 7. Write the decision note

Explain the initial hold, why the later events alone did not fix the reference, and which evidence supports the final release. Include the row ledger equation, reference match counts, final cents, and a limitation.

**Model decision:** Hold the first run because A04 is missing and the candidate site history produces both ambiguous and missing matches. The recovered snapshot includes the late-arriving revision and missing event but still fails with the old reference. With the source-owner-approved reference, four selected events each match once and reconcile to 2,400 cents, so the report can be released for this exercise. The result relies on the manifest and reference being correct; hashes and row counts cannot establish that independently.

This local example is designed for a small batch. It does not provide network retry, source authentication, a durable orchestration service, transactional publication, or concurrent-writer protection. A larger deployment needs controls appropriate to its actual requirements.

## Troubleshooting

If Python is not found, try `py --version`. If an input is missing, confirm your current folder and the command paths. If an output folder already exists, choose a new name. If a run holds, read `summary.json` and `row_ledger.csv` before changing anything; preserve the supplied source files and test with copies.
