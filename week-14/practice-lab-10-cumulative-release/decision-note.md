# Practice Lab 10 — Cumulative Release Decision Note

## 1. Initial run — HOLD

The initial source contained four rows, but event A04 was missing. The pipeline selected three events and identified one replay. The candidate site reference produced one ambiguous match and one missing match.

## 2. Recovered source with candidate reference — HOLD

The recovered source contained six rows. Revision 2 of A03 superseded revision 1, and A04 arrived. However, the candidate reference still produced one ambiguous match and two missing matches.

## 3. Recovered source with approved reference — PASS

The recovered source and approved reference produced PASS. Each selected event matched exactly one approved site:
- A01: 1 match
- A02: 1 match
- A03: 1 match
- A04: 1 match

Regional totals:
- East: 600 cents
- North: 1,200 cents
- West: 600 cents
- Total: 2,400 cents

## 4. Row accounting

Every input row was accounted for exactly once:
- Initial: 4 = 3 selected + 0 superseded + 1 replay + 0 errors.
- Recovered: 6 = 4 selected + 1 superseded + 1 replay + 0 errors.
- Conflict: 6 = 3 selected + 1 superseded + 0 replays + 2 errors.

## 5. Repeatability

The repeat run produced the same PASS result and matching SHA-256 hashes for the manifest, source, and reference. The facts.csv comparison showed no differences.

## 6. Conflict test — HOLD

Two A02 records had the same event ID and revision but different units. Both were classified as errors. The pipeline returned HOLD and did not create facts.csv or region_report.csv.

## 7. Final decision and limitation

The report can be released for this exercise only using the recovered source and approved reference. All four selected events matched exactly once and reconciled to 2,400 cents.

This is a small local practice example. Hashes and row counts help verify repeatability and accounting, but do not independently prove source authenticity or correctness. The exercise does not provide production-grade orchestration, network retry, transactional publication, or concurrent-writer protection.
