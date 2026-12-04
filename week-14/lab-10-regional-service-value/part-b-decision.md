# Part B — Decision and interpretation

## Main run comparison

| Run | Snapshot | Reference | Expected/reproduced decision | Main reason |
|---|---|---|---|---|
| Initial | 09:00 UTC | Candidate | HOLD | C04 missing; D2/P2 overlaps; D3/P3 has no effective rate |
| Recovered | 09:30 UTC | Candidate | HOLD | Late C03 revision 2 and C04 are now present; candidate rate defects remain |
| Recovered approved | 09:30 UTC | Approved | PASS | Complete selected ID set and exactly one approved rate per event |
| Repeat recovered approved | 09:30 UTC | Approved | PASS | Same facts and totals; new output folder prevents append/double-count |

## Interpretation of the three main attempts

The initial manifest expects C01–C04, but the initial snapshot contains only C01–C03. C02 is an exact retransmission, so it contributes one selected candidate and one replay. C04 is missing. Candidate D2/P2 has overlapping East and West records for the event date, while candidate D3/P3 starts on December 3 and therefore does not match December 2. These are reasons to HOLD, not to publish a partial total.

The recovered snapshot is as of 09:30 UTC. It includes C03 revision 2 (arrived 09:05) and C04 (arrived 09:10), both with event times before the 09:00 cutoff. C03 revision 2 is selected and revision 1 is superseded. The candidate reference still has an ambiguous D2/P2 match and missing D3/P3 matches, so this run remains HOLD.

The owner update identifies the approved reference: D2/P2 is West at 350 cents and D3/P3 is North at 500 cents on December 2. With the recovered events and approved reference, all four expected IDs have exactly one rate match. C02's duplicate is a replay; C03 revision 2 is selected and revision 1 superseded. The expected facts are:

| Event | Revision | Work order | Region | Units | Unit cents | Amount cents |
|---|---:|---|---|---:|---:|---:|
| C01 | 1 | W01 | East | 4 | 250 | 1,000 |
| C02 | 1 | W01 | West | 2 | 350 | 700 |
| C03 | 2 | W02 | North | 3 | 500 | 1,500 |
| C04 | 1 | W01 | North | 1 | 500 | 500 |
| **Total** | | | | **10** | | **3,700** |

Regional results: East has 1 fact, 4 units, 1,000 cents, and 1 distinct work order; West has 1 fact, 2 units, 700 cents, and 1 distinct work order; North has 2 facts, 4 units, 2,000 cents, and 2 distinct work orders. There are 2 distinct work orders globally. The sum of regional distinct counts is 4 because W01 spans all three regions; global distinct count is calculated across the whole fact table.

## Reconciliation and repeatability

The passing run must reconcile 4 facts to 4 selected event IDs and 3,700 report cents to 3,700 fact cents. Re-running the same inputs into a new folder must reproduce the same selected event IDs/revisions, fact rows, and report totals. The program refuses to write into a non-empty output folder, so a retry cannot append duplicate facts to an earlier run.

## Test evidence

- Same-revision conflict: the test copy changes the duplicate C02 revision 1 row's units from 2 to 9. The expected result is HOLD, C02 conflict errors, and no fact/report outputs.
- Effective-date boundary: the boundary test adds C05 on 2026-12-02 and C06 on 2026-12-03, both for D4/P4. Its rate is valid from 2026-12-02 inclusive to 2026-12-03 exclusive. C05 must match; C06 must have zero matches. The test manifest is adjusted to include both event IDs and a cutoff/as-of of 2026-12-03 09:00 UTC. The expected batch decision is HOLD because C06 is on the exclusive end date.

## Change from Part A and limitation

The implementation follows the proposed ordered release gate. One implementation detail is made explicit: output directories must be new or empty, and every attempt writes a self-contained summary and diagnostics. This is necessary to preserve earlier evidence and prevent accidental append behavior.

A limitation is that the program can test structural validity and effective-date uniqueness, but it cannot establish the truth of owner-provided rate data. The approved reference is accepted based on the supplied owner update; that approval process is outside this local pipeline.
