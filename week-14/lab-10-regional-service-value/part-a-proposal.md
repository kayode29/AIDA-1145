# Part A — Technical solution proposal

## 1. Ordered pipeline and release boundary

1. **Load and identify inputs** — read one manifest, one event snapshot, and one rate-reference version. Record all three paths, batch ID, cutoff, and snapshot-as-of values.
2. **Validate source rows** — require the event columns, nonempty identifiers, positive integer revision/units, exact UTC timestamp syntax, event time at/before cutoff, and arrival time at/before snapshot-as-of. Output: row-level validation evidence.
3. **Classify retransmissions and revisions** — collapse exact same-event/same-revision repeats into one candidate plus replay rows. Treat distinct valid rows for the same event/revision as a conflict; all distinct candidates for that event ID become errors. For conflict-free IDs, select the highest revision and mark lower revisions superseded.
4. **Reconcile IDs and row accounting** — compare selected IDs with the manifest's exact expected-ID set; report missing and unexpected IDs separately. Check `input rows = selected + superseded + replays + errors`.
5. **Validate and match rates** — validate required reference fields, non-negative integer rates, and `valid_from < valid_to`. Match each selected event on `(depot_id, service_id)` and event date with `valid_from <= event_date < valid_to`. Record zero and multiple matches explicitly.
6. **Release gate** — HOLD if any source error/conflict, ID discrepancy, invalid reference, zero/multiple rate match, or failed reconciliation exists. A held run keeps summaries and diagnostics but creates no facts or report.
7. **Build and reconcile outputs** — only after the gate passes, create one fact per selected event ID and aggregate regional fact count, units, cents, and distinct work orders. Reconcile fact count and cents. Preserve each run in a separate output directory.

The release boundary is after all source, ID, reference, and match checks. Recovery never overwrites the first attempt; each run has its own output folder and input provenance.

## 2. Grain, keys, and event handling

The fact grain is one selected version of one event ID. `event_id` identifies the business event; `(event_id, revision)` identifies a version. `work_order` is a grouping attribute and is not the fact key. A work order may span events and regions.

The event-time cutoff answers whether work occurred by 09:00 UTC. `arrived_at_utc` is checked against the manifest snapshot-as-of time. Therefore an event at 08:50 arriving at 09:10 is excluded from the 09:00 snapshot but can be included in a 09:30 recovered snapshot.

An exact duplicate of all supplied fields for the same event and revision is a replay: keep one candidate and classify extra copies as replays. If distinct valid rows share an event ID and revision, classify all distinct candidates for that event ID as errors and select no version for it. Otherwise select the highest valid revision; lower revisions are superseded. Invalid rows are errors. Every input row is accounted for exactly once:

`input rows = selected events + superseded rows + replays + error rows`

## 3. Effective-dated reference matching

Join using both `depot_id` and `service_id`, plus the event's UTC date. A rate is effective when `valid_from <= event_date < valid_to`. Exactly one row must match. Zero matches and multiple matches are both release blockers and are recorded by event ID before facts are built.

Boundary example: if a rate has `valid_from = 2026-12-02` and `valid_to = 2026-12-03`, an event dated 2026-12-02 matches (inclusive start), while an event dated 2026-12-03 does not (exclusive end). Adjacent periods can meet at a boundary without overlapping.

## 4. Test plan

| Test | Input/change | Expected result | Evidence |
|---|---|---|---|
| Exact replay | Supplied C02 revision 1 appears twice identically | One candidate selected; extra row replay | `row_classifications.csv`, summary |
| Higher revision | Recovered C03 revision 2 has later valid revision than revision 1 | Revision 2 selected; revision 1 superseded | recovered classifications and fact table |
| Same-revision conflict | Change one duplicate C02 revision 1 copy's units | C02 conflict; HOLD; no facts/report | conflict test summary and classifications |
| Missing expected ID | Use initial snapshot, which lacks C04 | C04 listed missing; HOLD | initial summary |
| Overlapping rates | Candidate D2/P2 rows overlap on 2026-12-02 | C02 has multiple matches; HOLD | candidate match diagnostics |
| Missing rate | Candidate D3/P3 starts 2026-12-03 but event date is 2026-12-02 | C03/C04 zero matches; HOLD | candidate match diagnostics |
| Effective-date boundary | Test events exactly on 2026-12-02 start and 2026-12-03 end of D4/P4 period | Start event matches; end event has zero matches; HOLD | boundary match diagnostics and summary |

## 5. Calculations, checks, and limitation

For each selected event, `amount_cents = units * matched unit_cents`. The regional report groups facts by region and calculates fact count, sum of units, sum of amount cents, and distinct work orders in that region. Global distinct work orders are calculated from the entire fact set, not by adding regional distinct counts. A work order present in multiple regions counts once in each such region but once globally.

Release checks require fact count to equal selected event IDs and regional report cents to equal the sum of fact cents. Currency is stored as integer cents to avoid floating-point rounding.

Practical limitation: this pipeline validates the supplied schema, timestamps, identifiers, revisions, and effective-date logic, but it cannot independently prove that a source owner or pricing owner supplied truthful business information. Owner confirmation and controlled reference approval remain necessary.
