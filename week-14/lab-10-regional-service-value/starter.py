"""Auditable regional service-value release pipeline (Python standard library only)."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

EVENT_FIELDS = ["event_id", "revision", "work_order", "depot_id", "service_id",
                "units", "event_time_utc", "arrived_at_utc"]
RATE_FIELDS = ["depot_id", "service_id", "region", "unit_cents", "valid_from", "valid_to"]
UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

def parse_utc(value):
    if not UTC_RE.fullmatch(value or ""):
        raise ValueError("timestamp must be YYYY-MM-DDTHH:MM:SSZ")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")

def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def load_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)

def run(manifest_path, events_path, rates_path, output_path):
    manifest_path, events_path, rates_path, output = map(Path, (manifest_path, events_path, rates_path, output_path))
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Output folder is not empty: {output}. Use a new folder for every attempt.")
    output.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cutoff = parse_utc(manifest["cutoff_utc"])
    asof = parse_utc(manifest["snapshot_as_of_utc"])
    expected = set(manifest["expected_ids"])
    event_headers, raw_events = load_csv(events_path)
    rate_headers, raw_rates = load_csv(rates_path)

    classifications = []
    valid_by_id_rev = defaultdict(list)
    errors = []
    for n, row in enumerate(raw_events, start=2):
        reasons = []
        if not set(EVENT_FIELDS).issubset(event_headers):
            reasons.append("missing_required_columns")
        for field in ["event_id","work_order","depot_id","service_id"]:
            if not (row.get(field) or "").strip():
                reasons.append(f"empty_{field}")
        try:
            revision = int(row.get("revision", ""))
            if revision <= 0: reasons.append("revision_not_positive")
        except Exception:
            revision = None
            reasons.append("revision_not_integer")
        try:
            units = int(row.get("units", ""))
            if units <= 0: reasons.append("units_not_positive")
        except Exception:
            units = None
            reasons.append("units_not_integer")
        try:
            event_time = parse_utc(row.get("event_time_utc", ""))
            if event_time > cutoff: reasons.append("event_after_cutoff")
        except Exception:
            event_time = None
            reasons.append("invalid_event_time")
        try:
            arrived = parse_utc(row.get("arrived_at_utc", ""))
            if arrived > asof: reasons.append("arrival_after_snapshot_as_of")
        except Exception:
            arrived = None
            reasons.append("invalid_arrived_at")
        item = {"row_number": n, **{k: row.get(k, "") for k in EVENT_FIELDS}}
        if reasons:
            classifications.append({**item, "classification":"error", "reason":";".join(sorted(set(reasons)))})
            errors.append(f"row {n}: {';'.join(sorted(set(reasons)))}")
        else:
            valid_by_id_rev[(row["event_id"], revision)].append((item, tuple(row.get(k,"") for k in EVENT_FIELDS)))

    # Collapse exact retransmissions first. A conflict at any revision invalidates that event ID.
    unique_groups = defaultdict(list)
    conflict_ids = set()
    for key, entries in valid_by_id_rev.items():
        by_signature = {}
        for item, sig in entries:
            by_signature.setdefault(sig, []).append(item)
        if len(by_signature) > 1:
            conflict_ids.add(key[0])
        for sig, copies in by_signature.items():
            unique_groups[key].append(copies[0])
            for replay in copies[1:]:
                classifications.append({**replay, "classification":"replay", "reason":"exact_duplicate_of_same_event_revision"})

    selected = []
    superseded = []
    for (event_id, revision), uniques in unique_groups.items():
        for item in uniques:
            if event_id in conflict_ids:
                classifications.append({**item, "classification":"error", "reason":"same_event_revision_conflict"})
                errors.append(f"{event_id}: conflicting valid rows for same revision")
            else:
                item2 = {**item, "_revision_int": revision}
                selected.append(item2)

    selected_by_id = {}
    for item in selected:
        eid = item["event_id"]
        if eid not in selected_by_id or item["_revision_int"] > selected_by_id[eid]["_revision_int"]:
            if eid in selected_by_id:
                old = selected_by_id[eid]
                superseded.append({**old, "classification":"superseded", "reason":"lower_revision"})
            selected_by_id[eid] = item
        else:
            superseded.append({**item, "classification":"superseded", "reason":"lower_revision"})
    selected = list(selected_by_id.values())
    for item in selected:
        classifications.append({k:v for k,v in item.items() if not k.startswith("_")} | {"classification":"selected", "reason":"highest_valid_revision"})
    for item in superseded:
        classifications.append({k:v for k,v in item.items() if not k.startswith("_")})

    selected_ids = {r["event_id"] for r in selected}
    missing = sorted(expected - selected_ids)
    unexpected = sorted(selected_ids - expected)

    # Validate every reference row; invalid reference data is a release blocker.
    rate_problems = []
    valid_rates = []
    if not set(RATE_FIELDS).issubset(rate_headers):
        rate_problems.append("missing_required_rate_columns")
    for n, row in enumerate(raw_rates, start=2):
        reasons = []
        for field in ["depot_id","service_id","region"]:
            if not (row.get(field) or "").strip(): reasons.append(f"empty_{field}")
        try:
            cents = int(row.get("unit_cents",""))
            if cents < 0: reasons.append("unit_cents_negative")
        except Exception:
            cents = None
            reasons.append("unit_cents_not_nonnegative_integer")
        try:
            start = date.fromisoformat(row.get("valid_from",""))
            end = date.fromisoformat(row.get("valid_to",""))
            if start >= end: reasons.append("valid_from_not_before_valid_to")
        except Exception:
            start = end = None
            reasons.append("invalid_effective_date")
        if reasons:
            rate_problems.append(f"rate row {n}: {';'.join(reasons)}")
        else:
            valid_rates.append({**row, "_cents":cents, "_start":start, "_end":end})

    matches = []
    zero_ids, multiple_ids = [], []
    for event in sorted(selected, key=lambda x:x["event_id"]):
        event_date = event["event_time_utc"][:10]
        d = date.fromisoformat(event_date)
        found = [r for r in valid_rates if r["depot_id"] == event["depot_id"]
                 and r["service_id"] == event["service_id"] and r["_start"] <= d < r["_end"]]
        if len(found) == 0: zero_ids.append(event["event_id"])
        if len(found) > 1: multiple_ids.append(event["event_id"])
        matches.append({"event_id":event["event_id"],"revision":event["revision"],
                        "depot_id":event["depot_id"],"service_id":event["service_id"],
                        "event_date":event_date,"match_count":len(found),
                        "matched_regions":";".join(r["region"] for r in found),
                        "matched_unit_cents":";".join(str(r["_cents"]) for r in found),
                        "status":"unique" if len(found)==1 else ("missing" if not found else "ambiguous")})

    row_counts = Counter(r["classification"] for r in classifications)
    accounting_ok = len(raw_events) == sum(row_counts[k] for k in ["selected","superseded","replay","error"])
    reasons = []
    if errors: reasons.append("source_row_errors_or_revision_conflicts")
    if missing: reasons.append("missing_expected_event_ids")
    if unexpected: reasons.append("unexpected_selected_event_ids")
    if zero_ids: reasons.append("zero_rate_matches")
    if multiple_ids: reasons.append("multiple_rate_matches")
    if rate_problems: reasons.append("invalid_rate_reference")
    if not accounting_ok: reasons.append("row_accounting_failed")

    summary = {
        "batch_id":manifest.get("batch_id"),"manifest":str(manifest_path),"events":str(events_path),"rates":str(rates_path),
        "cutoff_utc":manifest["cutoff_utc"],"snapshot_as_of_utc":manifest["snapshot_as_of_utc"],
        "input_rows":len(raw_events),"row_classification_counts":{k:row_counts.get(k,0) for k in ["selected","superseded","replay","error"]},
        "selected_ids":sorted(selected_ids),"selected_id_count":len(selected_ids),"missing_ids":missing,"unexpected_ids":unexpected,
        "zero_match_event_ids":zero_ids,"zero_match_count":len(zero_ids),"multiple_match_event_ids":multiple_ids,
        "multiple_match_count":len(multiple_ids),"invalid_reference_problems":rate_problems,
        "row_accounting_equation":f"{len(raw_events)} = {row_counts.get('selected',0)} + {row_counts.get('superseded',0)} + {row_counts.get('replay',0)} + {row_counts.get('error',0)}",
        "row_accounting_pass":accounting_ok,"release_status":"PASS" if not reasons else "HOLD","hold_reasons":reasons
    }
    write_csv(output/"row_classifications.csv", classifications,
              ["row_number"]+EVENT_FIELDS+["classification","reason"])
    write_csv(output/"rate_match_diagnostics.csv", matches,
              ["event_id","revision","depot_id","service_id","event_date","match_count","matched_regions","matched_unit_cents","status"])
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    if reasons:
        return summary

    facts = []
    for event in selected:
        m = next(r for r in matches if r["event_id"] == event["event_id"])
        rate = next(r for r in valid_rates if r["depot_id"] == event["depot_id"] and
                    r["service_id"] == event["service_id"] and r["_start"] <= date.fromisoformat(m["event_date"]) < r["_end"])
        facts.append({"event_id":event["event_id"],"revision":event["revision"],"work_order":event["work_order"],
                      "depot_id":event["depot_id"],"service_id":event["service_id"],"event_date":m["event_date"],
                      "region":rate["region"],"units":int(event["units"]),"unit_cents":rate["_cents"],
                      "amount_cents":int(event["units"])*rate["_cents"]})
    facts.sort(key=lambda x:x["event_id"])
    regional = []
    for region in sorted({f["region"] for f in facts}):
        subset = [f for f in facts if f["region"] == region]
        regional.append({"region":region,"fact_count":len(subset),"units":sum(f["units"] for f in subset),
                         "total_cents":sum(f["amount_cents"] for f in subset),
                         "distinct_work_orders":len({f["work_order"] for f in subset})})
    global_distinct = len({f["work_order"] for f in facts})
    facts_cents = sum(f["amount_cents"] for f in facts)
    report_cents = sum(r["total_cents"] for r in regional)
    reconciliations = {"fact_count_equals_selected_ids":len(facts)==len(selected_ids),
                       "report_cents_equals_fact_cents":report_cents==facts_cents,
                       "fact_count":len(facts),"selected_id_count":len(selected_ids),
                       "facts_total_cents":facts_cents,"regional_report_total_cents":report_cents,
                       "global_distinct_work_orders":global_distinct}
    if not all([reconciliations["fact_count_equals_selected_ids"],reconciliations["report_cents_equals_fact_cents"]]):
        summary["release_status"]="HOLD"
        summary["hold_reasons"].append("fact_or_report_reconciliation_failed")
        (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
        return summary
    write_csv(output/"fact_table.csv",facts,list(facts[0].keys()) if facts else
              ["event_id","revision","work_order","depot_id","service_id","event_date","region","units","unit_cents","amount_cents"])
    write_csv(output/"regional_report.csv",regional,["region","fact_count","units","total_cents","distinct_work_orders"])
    (output/"reconciliations.json").write_text(json.dumps(reconciliations,indent=2)+"\n",encoding="utf-8")
    return summary

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate and release a regional service-value report.")
    parser.add_argument("manifest")
    parser.add_argument("events")
    parser.add_argument("rates")
    parser.add_argument("output")
    args = parser.parse_args()
    result = run(args.manifest,args.events,args.rates,args.output)
    print(json.dumps({"release_status":result["release_status"],"hold_reasons":result["hold_reasons"],
                      "row_classification_counts":result["row_classification_counts"],
                      "missing_ids":result["missing_ids"],"zero_match_event_ids":result["zero_match_event_ids"],
                      "multiple_match_event_ids":result["multiple_match_event_ids"]},indent=2))
