# Graded Lab 10: Release a regional service-value report

**AIDA 1145 · Lab 10 · cumulative graded lab · one submission**

A service company needs a regional value report for work performed by 9:00 a.m. Its event source sends retries and revisions; its rate catalog changes over time. The first snapshot is incomplete and the first reference may produce missing or ambiguous joins. Management wants a defensible report, not a plausible number assembled from partial data.

Design, implement, test, and explain a pipeline that produces a report only when its inputs and reconciliation checks support release. You must preserve evidence of the earlier failures and distinguish event counts from work-order counts.

**Schedule:** This lab is remote; no in-class attendance is required. Complete Parts A and B and submit them together by **Thursday, December 3, 2026 at 11:59 p.m.** You may submit early. Keep both parts in one lab folder and make one D2L submission for this lab.

After reviewing final project progress, I have arranged Labs 9 and 10 for remote work so you can manage your time. I recommend completing both labs early, then focusing on your final project. Lab 9 is due November 26; Lab 10, the final lab, is due December 3.

## Inputs and tools

| File | Purpose |
|---|---|
| `data/events_initial.csv`, `manifest_initial.json` | First event snapshot and batch expectations. |
| `data/events_recovered.csv`, `manifest_recovered.json` | Later snapshot, same event-time cutoff. |
| `data/rates_candidate.csv` | First effective-dated depot/service reference. |
| `data/rates_approved.csv` | Corrected reference identified by the owner. |
| `data/source_update.md` | Source and reference owner's explanation. |
| `starter.py` | Optional, deliberately incomplete scaffold. |

Use Python 3 and either its built-in SQLite or an instructor-approved local SQL tool. The supplied data and its dates are fictional and are used for this exercise. No live API, external database server, credentials, or paid service is required. Preserve the provided inputs; create separate test copies.

## Business rules

1. The fact grain is **one selected version of one event ID**. A work order may contain multiple event IDs and span multiple regions. Event IDs, work orders, and fact rows are different concepts.
2. Validate required columns; nonempty event, work-order, depot, and service identifiers; positive integer revisions and units; and UTC timestamps in `YYYY-MM-DDTHH:MM:SSZ` form. A row's event time must be at or before the manifest cutoff; its arrival must be at or before the snapshot as-of time. An event that occurred before the cutoff may arrive later and be present only in the recovered snapshot.
3. For each `(event_id, revision)`, an exact repeat of all supplied fields is a retransmission. Retain one candidate and classify extra identical rows as replays. If valid rows for the same event and revision differ, the event ID has a conflict: classify all its distinct valid candidate rows as errors, retain identical extra copies as replays, select no version for that ID, and hold. Invalid rows are errors independently; an error anywhere holds the batch.
4. For an event ID without a conflict, select the highest valid revision and classify lower distinct valid revisions as superseded. Do not select the last row simply because it appears last. Account for every input row once:

   ```text
   input rows = selected events + superseded rows + replays + error rows
   ```

5. Compare selected event IDs with the **exact expected-ID set** in the manifest. Identify missing and unexpected IDs separately. A count match by itself does not prove completeness.
6. Match every selected event to **exactly one** rate record on `(depot_id, service_id, event date)` using `valid_from <= event_date < valid_to`. Validate that the reference's rate is a non-negative integer, required fields are present, and start is earlier than end. Report zero-match and multiple-match event IDs before building facts; do not let an inner join silently remove unmatched events or choose a reference row arbitrarily.
7. A held batch must retain a run summary, row classifications, and available match diagnostics, but must not contain a released fact table or report. Hold if any source error or conflict, missing/unexpected event ID, missing/ambiguous rate match, invalid reference, or failed reconciliation exists. Use a different output folder for each attempt.
8. For a passing batch, each selected fact uses the uniquely matched reference's region and rate:

   ```text
   fact_amount_cents = selected units × matched unit_cents
   ```

   Produce a fact table and regional report with fact count, units, total cents, and distinct work orders **within each region**. Also provide the **global distinct work-order count**. Reconcile the fact count to selected IDs and the report cents to the sum of fact cents. A work order appearing in multiple regions counts once in each relevant regional count but once globally; regional distinct counts are not additive.

Use the owner-provided update and approved reference for recovery. Do not infer the corrected rate from a desired result. Record enough information to identify the manifest, source, and reference used in every attempt.

## Part A — technical solution proposal

Complete `part-a-proposal.md`. This is a design proposal; finished code is not required for Part A. Provide:

1. A pipeline diagram or ordered stage list with inputs, outputs, dependencies, and the release boundary. Explain how the earlier attempt remains inspectable after recovery.
2. Fact grain and keys; event-time cutoff versus arrival and snapshot time; replay, revision, and conflict rules; and the row-accounting equation.
3. Effective-dated matching logic for the two-part depot/service key, including both zero-match and multiple-match diagnostics and an exact date-boundary example.
4. A test table with **at least seven** cases: identical replay, higher revision, same-revision conflict, missing expected ID, overlapping rate intervals, missing rate, and an event or reference date at its inclusive/exclusive boundary. For each, state the input/change, expected result, and evidence.
5. The calculations and checks for facts, regional totals, and distinct work orders. Explain why a sum of region-level distinct counts might differ from the global count. State one practical limitation of your proposed design.

Keep the original proposal in the final folder. If your design changes, explain the reason in Part B rather than rewriting the proposal.

## Part B — implement, test, and interpret

Use the optional starter or your own documented implementation. If using its command-line interface, implement the placeholders and run commands in this form:

```bash
python starter.py data/manifest_initial.json data/events_initial.csv data/rates_candidate.csv runs/initial
python starter.py data/manifest_recovered.json data/events_recovered.csv data/rates_approved.csv runs/recovered
```

On Windows, `py` may replace `python`. Document any different interface in `run-instructions.md`.

1. Run the **initial event snapshot with the candidate reference**. Save a machine-readable summary naming each input, cutoff/as-of times, row-classification counts, missing/unexpected IDs, zero/multiple match counts, release status and reasons. Save row-level classifications and per-event reference-match diagnostics. Explain all reasons to hold; do not publish a partial report.
2. Run the **recovered event snapshot with the candidate reference** in a separate folder. Explain which issue the late arrivals resolve and which reference problems remain. Preserve both attempts.
3. Run the **recovered event snapshot with the approved reference** in a third folder. Save the same evidence plus the passing fact table and regional report. Explain the selected revision, exact matching, fact and monetary reconciliations, region-level work-order counts, and global distinct work-order count.
4. Run the passing inputs again under a new output folder. Compare selected IDs/revisions, counts, facts, and report totals. Demonstrate that retrying does not append or double-count the batch.
5. Create **separate test copies** for a same-event/same-revision conflict and an effective-date boundary. Explain the expected classification or match before running each test; save test inputs and observed evidence. The conflict must hold. For the boundary, clearly specify the expected half-open interval result and any manifest adjustment needed for an added event.
6. Provide `run-instructions.md` with exact setup and commands. In `part-b-decision.md`, compare all three main runs, cite the evidence files and totals, explain any change from Part A, and state at least one limitation of the inputs, checks, or implementation.

## Deliverables and one submission

Include `part-a-proposal.md`, runnable code and any SQL, original supplied inputs, test-copy inputs, `run-instructions.md`, summaries and row/match evidence for all main and test runs, the passing fact table and regional report, repeat-run evidence, and `part-b-decision.md` in one lab folder. Use clear filenames so another person can follow and reproduce your reasoning. Do not include credentials or unrelated data.

Copy the graded starter into your assigned **private student course repository**. Complete both parts in that folder, commit meaningful work and push, then verify the files on GitHub. Submit **one** private repository link through the D2L Lab 10 assignment. Do not push to either instructor source repository. Part A and Part B are mandatory components of this one lab, not separate submissions. The instructor applies the existing approved assessment criteria and grade item.
