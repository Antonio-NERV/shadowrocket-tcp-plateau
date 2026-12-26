"""Rebuild the study offline. Only de-identified CSV files are read."""
import argparse
import csv
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
PATHS = ("default", "http", "hy", "xr")
CUTOFF = 500
SCHEMAS = {
    "sockets": "t_s est syn peer_est all_est tool_est client_syn relay_syn",
    "probes": "round t_s path offset_ms rc status connect_ms tls_ms total_ms verify",
    "incident": "t_ms event value",
}
EVENTS = {"route_rows", "executor_up", "tcp_ok", "hy_ok", "xr_ok"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name):
    """Reject unknown columns, malformed rows and non-finite metrics."""
    keys = SCHEMAS[name].split()
    with (ROOT / "data" / (name + ".csv")).open(encoding="ascii", newline="") as f:
        reader = csv.reader(f)
        require(next(reader) == keys, "Unexpected columns in " + name)
        rows = []
        for i, values in enumerate(reader, 2):
            context = f"Invalid {name} row {i}"
            require(len(values) == len(keys), context)
            row = {}
            for key, value in zip(keys, values):
                if key in ("path", "event"):
                    require(value in (PATHS if key == "path" else EVENTS), context)
                    row[key] = value
                else:
                    n = float(value) if key.endswith("_ms") and key != "t_ms" else int(value)
                    require(math.isfinite(n) and (key in {"t_ms", "t_s", "offset_ms"} or n >= 0), context)
                    row[key] = n
            rows.append(row)
    require(rows, "Empty table " + name)
    return rows


def describe(values):
    return dict(min=min(values), median=median(values), max=max(values))


def runs(frames, accept, strict=True):
    """Group adjacent qualifying rows. Strict runs also break at missing seconds."""
    groups = []
    previous_ok = False
    for row in frames:
        ok = accept(row)
        if ok:
            if not previous_ok or (strict and row["t_s"] != groups[-1]["end_s"] + 1):
                groups.append(dict(start_s=row["t_s"], frames=0))
            groups[-1].update(end_s=row["t_s"], frames=groups[-1]["frames"] + 1)
        previous_ok = ok
    return groups


def band(rows):
    return {
        "frames": len(rows),
        "est": describe([r["est"] for r in rows]),
        "syn": describe([r["syn"] for r in rows]),
        "tool_est": describe([r["tool_est"] for r in rows]),
        **{k + "_positive": sum(r[k] > 0 for r in rows) for k in ("syn", "client_syn", "relay_syn")},
    }


def socket_summary(frames):
    times = [r["t_s"] for r in frames]
    require(times == sorted(set(times)) and times[0] == 0, "Duplicate or unordered frame")
    require(all(r["all_est"] >= r["est"] + r["peer_est"] for r in frames), "Overlapping counts")
    high = [r for r in frames if r["est"] >= CUTOFF]
    low = [r for r in frames if r["est"] < CUTOFF]
    peak = max(r["est"] for r in frames)
    at_peak = [r for r in frames if r["est"] == peak]
    wider = [r["est"] + r["peer_est"] for r in frames]
    return {
        "frames": len(frames), "span_s": times[-1],
        "missing_seconds": sorted(set(range(times[-1] + 1)) - set(times)),
        "cutoff": CUTOFF, "high": band(high), "lower": band(low),
        "high_histogram": dict(sorted(Counter(r["est"] for r in high).items())),
        "peak": peak, "at_peak": len(at_peak),
        "longest_peak_run_frames": max(g["frames"] for g in runs(frames, lambda r: r["est"] == peak)),
        "adjacent_high_groups": runs(frames, lambda r: r["est"] >= CUTOFF, False),
        "gap_free_high_runs": runs(frames, lambda r: r["est"] >= CUTOFF),
        "peak_with_peer": max(wider), "with_peer_above_512": sum(n > 512 for n in wider),
        "all_est_at_filtered_peak": describe([r["all_est"] for r in at_peak]),
    }


def success(p):
    return p["rc"] == 0 and p["status"] == 200 and p["verify"] == 0


def compare(frames, probes):
    """Keep all rounds. Only use a snapshot in the default start's clock second."""
    by_second = {f["t_s"]: f for f in frames}
    groups = defaultdict(dict)
    for p in probes:
        g = groups[p["round"]]
        require(p["path"] not in g, "Repeated path in round")
        g[p["path"]] = p
    joined = []
    for number, g in sorted(groups.items()):
        require(set(g) in (set(PATHS), set(PATHS) - {"http"}), "Incomplete round")
        t = g["default"]["t_s"]
        require(all(p["t_s"] == t for p in g.values()), "Inconsistent round times")
        frame = by_second.get(t)
        row = dict(round=number, t_s=t, est=None, syn=None, band="unmatched")
        if frame is not None:
            row.update(est=frame["est"], syn=frame["syn"],
                       band="high" if frame["est"] >= CUTOFF else "lower")
        for key in PATHS:
            row[key + "_ok"] = int(success(g[key])) if key in g else None
        joined.append(row)

    def counts(rows):
        return {k: dict(ok=sum(r[k + "_ok"] == 1 for r in rows),
                        n=sum(r[k + "_ok"] is not None for r in rows)) for k in PATHS}

    paired = [r for r in joined if r["http_ok"] is not None]
    summary = {
        "requests": len(probes), "rounds": len(groups), "all": counts(joined),
        "complete": counts(paired),
        "by_band_all": {b: counts([r for r in joined if r["band"] == b])
                        for b in ("high", "lower", "unmatched")},
        "http_offset_ms": describe([p["offset_ms"] for p in probes if p["path"] == "http"]),
        "default_failed_complete_rounds": [r["round"] for r in paired if not r["default_ok"]],
        "xr_failed_complete_rounds": [r["round"] for r in paired if not r["xr_ok"]],
    }
    return summary, joined


def earlier(events):
    by_event = defaultdict(list)
    for r in events:
        by_event[r["event"]].append((r["t_ms"], r["value"]))
    states = sorted(by_event["executor_up"])
    start = next(t for t, v in states if v == 0)
    end = next(t for t, v in states if v == 1 and t > start)
    routes = sorted(by_event["route_rows"])
    require([t for t, _ in routes] == [-2000, -1000, 0], "Unexpected burst window")
    metrics = {}
    for k in ("tcp_ok", "hy_ok", "xr_ok"):
        values = [v for t, v in by_event[k] if start <= t < end]
        metrics[k] = dict(ok=sum(values), n=len(values))
    return dict(route_rows=sum(v for _, v in routes), first_failure_ms=start, next_up_ms=end,
                interval_ms=end - start, checks_during_interval=metrics)


def build():
    from charts import render

    frames, probes, events = (load(name) for name in ("sockets", "probes", "incident"))
    paths, joined = compare(frames, probes)
    metrics = dict(sockets=socket_summary(frames), paths=paths, earlier_incident=earlier(events))
    table = io.StringIO()
    writer = csv.DictWriter(table, fieldnames=list(joined[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(joined)
    files = {"results/summary.json": json.dumps(metrics, indent=2) + "\n",
             "results/rounds.csv": table.getvalue()}
    files.update({"figures/" + name: svg for name, svg in render(frames, probes).items()})
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare files without writing")
    args = parser.parse_args()
    mismatches = []
    for name, text in build().items():
        path = ROOT / name
        expected = text.encode("utf-8")
        if args.check:
            if not path.is_file() or path.read_bytes() != expected:
                mismatches.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
    if mismatches:
        raise SystemExit("Missing or stale files: " + ", ".join(mismatches))
    print("Tables and SVGs verified." if args.check else "Rebuilt results/ and figures/*.svg.")


if __name__ == "__main__":
    main()
