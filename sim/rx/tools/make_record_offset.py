#!/usr/bin/env python3
"""Render a latch offset run from its archived inputs and klt reports (#457).

    python3 -I sim/rx/tools/make_record_offset.py <record-dir>

Every run gets diagnostics. Only a complete population with passing controls
and verified netlist identities can supply R8 with a sampler offset.
"""
import json
import math
import os
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from statistics import correlation, mean, stdev
import sys
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "sim/tools"))
from record_common import report_or_error, sha  # noqa: E402

POP, NOM, KA, INDEP = "latch_offset", "latch_offset_nom", "latch_offset_ka", "hbt_mismatch_indep"
REV, NOM_REV = "latch_offset_rev", "latch_offset_nom_rev"
STEMS = (POP, NOM, KA, INDEP, REV, NOM_REV)
UP, DN = "latch_offset_up_v", "latch_offset_dn_v"
LATCH_NETLIST = "design/rx/netlists/latch_cml.spice"
Z95 = 1.959964          # two-sided 95 % normal quantile
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101,
       19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056,
       27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042, 31: 2.040, 32: 2.037, 33: 2.035, 34: 2.032,
       35: 2.030, 40: 2.021, 45: 2.014, 50: 2.009, 60: 2.000, 80: 1.990, 120: 1.980}


def t95(df):
    """Two-sided 95 % Student-t quantile, interpolated from a table (1.96 beyond 120 df)."""
    if df in T95:
        return T95[df]
    if df > 120:
        return Z95
    keys = sorted(T95)
    lo = max(k for k in keys if k < df)
    hi = min(k for k in keys if k > df)
    return T95[lo] + (T95[hi] - T95[lo]) * (df - lo) / (hi - lo)


def stats(xs):
    """mean, sigma (n-1), 95 % CI of the mean (Student t) and of sigma (log-normal
    approximation, se(ln s) = 1/sqrt(2(n-1))), all in the unit of xs."""
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": xs[0] if xs else None, "sigma": None, "ci95_mean": None, "ci95_sigma": None}
    m = sum(xs) / n
    s = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    h = t95(n - 1) * s / math.sqrt(n)
    e = Z95 / math.sqrt(2 * (n - 1))
    return {"n": n, "mean": m, "sigma": s, "ci95_mean": [m - h, m + h],
            "ci95_sigma": [s * math.exp(-e), s * math.exp(e)]}


def mixture_sigma(midpoints, half_gaps):
    # Law of total variance: variation between dies plus the equal-weight
    # prior-state variance within each die. Only the between-die term uses n-1.
    return math.sqrt(stdev(midpoints) ** 2 + mean(x * x for x in half_gaps))


def paired_stats(up, down):
    mids = [(u + d) / 2 for u, d in zip(up, down)]
    gaps = [(u - d) / 2 for u, d in zip(up, down)]
    pooled = stats(mids)
    n = len(mids)
    pooled.update(n_dies=n, n=2 * n, ci95_sigma=None)
    if n >= 2:
        pooled["sigma"] = mixture_sigma(mids, gaps)
    if n >= 3:
        # Delete an entire die (both thresholds) for each jackknife replicate.
        sigmas = [mixture_sigma(mids[:i] + mids[i + 1:], gaps[:i] + gaps[i + 1:]) for i in range(n)]
        se = stdev(sigmas) * (n - 1) / math.sqrt(n)
        half_width = t95(n - 1) * se
        pooled["ci95_sigma"] = [max(0, pooled["sigma"] - half_width), pooled["sigma"] + half_width]
    return pooled


@dataclass
class Run:
    request: dict = field(default_factory=dict)
    report: dict = field(default_factory=dict)
    sections: dict = field(default_factory=dict)
    required_draws: set = field(default_factory=set)   # production (PVT, index) keys
    searches: dict = field(default_factory=dict)
    good: dict = field(default_factory=dict)   # (PVT, sample index) -> measurement values
    seeds: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    request_sha: str = ""
    deck_sha: str = ""

    @property
    def n(self):
        return self.request.get("monte_carlo", {}).get("n", 0)

    @property
    def tol_mv(self):
        return self.searches[UP]["tol"] * 1e3 if self.searches else None

    @property
    def ok(self):
        return bool(self.good) and not (self.errors or self.failed)


def request_sections(request):
    corners = request["corners"]
    units = corners.get("units")
    if units is None:  # independence probe uses process x temperature, no supply axis
        units = [{"process": p, "temperature_c": t} for p in corners["process"] for t in corners["temperature_c"]]
    result = {}
    for unit in units:
        p = unit["process"]
        vdd = unit.get("supply_v", {}).get("vdd")
        supply = "novdd" if vdd is None else f"{vdd:.3f}V"
        result[f"{p['name']}/{supply}/{unit['temperature_c']:g}C"] = [s["section"] for s in p["sections"]]
    return result


def check_production_request(run, stem):
    """Grade the archived submission against the checked-in production request."""
    path = Path(__file__).resolve().parents[1] / f"{stem}.request.json"
    production = json.loads(path.read_text())
    sections = request_sections(production)
    n = production["monte_carlo"]["n"]
    run.required_draws = {(cid, i) for cid in sections for i in range(n)}
    for cid, expected_sections in sections.items():
        if cid not in run.sections:
            run.errors.append(f"missing production corner {cid} ({n} draws)")
            continue
        if run.sections[cid] != expected_sections:
            run.errors.append(f"{cid}: submitted model sections differ from production")
        if type(run.n) is not int or run.n < n or (stem == POP and run.n != n):
            run.errors.append(f"{cid}: requested {run.n} draws, production requires {n}")
    for cid in sorted(run.sections.keys() - sections.keys()):
        run.errors.append(f"unexpected production corner {cid}")
    expected_searches = {m["name"]: m["search"] for m in production["measurements"] if "search" in m}
    if list(run.searches) != list(expected_searches):
        run.errors.append("missing or incorrect prior-state search order")
    for name, submitted in run.searches.items():
        expected = expected_searches[name]
        if submitted["source"] != expected["source"]:
            run.errors.append(f"{name}: each prior state requires its own test source ({expected['source']})")
        if submitted["tol"] > expected["tol"]:
            run.errors.append(f"{name}: search resolution exceeds the production limit of {expected['tol'] * 1e3:g} mV")
        for field in ("analysis", "predicate"):
            if submitted.get(field) != expected[field]:
                run.errors.append(f"{name}: readout {field} differs from production: "
                                  f"submitted {submitted.get(field)!r}, expected {expected[field]!r}")


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def requested_searches(measurements):
    if len({m["name"] for m in measurements}) != len(measurements):
        raise ValueError("duplicate measurement name in threshold request")
    searches = {m["name"]: m["search"] for m in measurements if "search" in m}
    if set(searches) != {UP, DN}:
        raise ValueError("request must specify both trip point searches")
    for name, spec in searches.items():
        if not isinstance(spec, dict):
            raise ValueError(f"{name}: missing request search settings")
        for key in ("lo", "hi", "tol"):
            if not finite(spec.get(key)):
                raise ValueError(f"{name}: missing or invalid request search {key}")
        if spec["lo"] >= spec["hi"] or spec["tol"] <= 0:
            raise ValueError(f"{name}: invalid request search bounds or resolution")
        if (not isinstance(spec.get("source"), str) or not spec["source"]
                or type(spec.get("max_iter")) is not int or spec["max_iter"] <= 0):
            raise ValueError(f"{name}: missing or invalid search source or iteration limit")
    return searches


def valid_search(search, spec, value):
    # The request contains the initial bracket. The per-unit report contains
    # the final bracket. klt reports the midpoint when bisection converges.
    lo, hi = search.get("lo"), search.get("hi")
    return (search.get("converged") is True and search.get("source") == spec["source"]
            and type(search.get("iterations")) is int and 0 < search["iterations"] <= spec["max_iter"]
            and finite(lo) and finite(hi) and spec["lo"] <= lo <= value <= hi <= spec["hi"]
            and hi - lo <= spec["tol"] * (1 + 1e-9)
            and math.isclose(value, (lo + hi) / 2, abs_tol=1e-12))


def read_units(run, first_write_sign):
    expected = {(cid, i) for cid in run.sections for i in range(run.n)}
    seen = set()
    used_seeds = set()
    used_mismatch = set()
    names = [m["name"] for m in run.request["measurements"]]
    for unit in run.report["corners"]:
        name = unit["corner_id"]
        cid, sep, suffix = name.rpartition("/mc")
        if not sep or not suffix.isdecimal():
            run.errors.append(f"unexpected unit {name}")
            continue
        key = (cid, int(suffix))
        if key not in expected or key in seen:
            run.errors.append(f"unexpected or duplicate unit {name}")
            continue
        seen.add(key)
        problems = [d["message"] for d in unit.get("diagnostics", []) if d.get("severity") == "error"]
        if unit.get("status") != "pass":
            problems.append(f"unit status {unit.get('status')}")
        mc = unit.get("monte_carlo") or {}
        seed = (mc.get("seed"), mc.get("mismatch_seed"))
        run.seeds[key] = seed
        if mc.get("sample_index") != key[1] or any(type(s) is not int for s in seed):
            problems.append("missing or inconsistent draw identity")
        if (cid, seed[0]) in used_seeds or (cid, seed[1]) in used_mismatch:
            problems.append("repeated random or mismatch seed at this PVT")
        used_seeds.add((cid, seed[0]))
        used_mismatch.add((cid, seed[1]))
        measurements = {m["name"]: m for m in unit.get("measurements", [])}
        values = {}
        for n in names:
            m = measurements.get(n, {})
            v = m.get("value")
            if m.get("status") != "pass" or not finite(v):
                problems.append(f"{n}: missing or failed measurement")
            elif n in run.searches and not valid_search(m.get("search") or {}, run.searches[n], v):
                problems.append(f"{n}: invalid or unconverged threshold search")
            elif run.searches and n == "latch_q_set_v" and first_write_sign * v <= 0:
                polarity = "positive" if first_write_sign > 0 else "negative"
                problems.append(f"{n}: expected a {polarity} first-write state, got {v:g} V")
            else:
                values[n] = v
        if problems:
            run.failed[key] = problems
        else:
            run.good[key] = values
    for key in sorted(expected - seen):
        run.failed[key] = ["missing unit"]


def load_run(out, stem, latch_sha):
    run = Run()
    inputs = out / "inputs"
    try:
        path = inputs / f"{stem}.request.json"
        run.request = json.loads(path.read_text())
        run.request_sha = sha(path)
        run.sections = request_sections(run.request)
        if stem != INDEP:
            run.searches = requested_searches(run.request["measurements"])
        names = {m["name"] for m in run.request["measurements"]}
        required = ({f"hbt_indep_ic{i}" for i in range(1, 5)} if stem == INDEP else
                    {UP, DN, "latch_q_set_v", "latch_qcm_v", "latch_ckcm_v", "latch_input_cm_v", "latch_diag_drive_error_v"})
        if required - names:
            raise ValueError(f"missing requested measurements: {sorted(required - names)}")
        deck = inputs / run.request["netlist"]
        run.deck_sha = sha(deck)
        if stem != INDEP and f"* latch_cml.spice sha256 {latch_sha}" not in deck.read_text().splitlines():
            run.errors.append("generated deck does not identify the archived canonical latch")
        report, error = report_or_error(out, stem)
        if report is None:
            raise ValueError(error)
        run.report = report
        env = report["environment"]
        if env.get("netlist_sha256") != run.deck_sha:
            run.errors.append("report netlist SHA-256 differs from the submitted deck")
        if report.get("status") != "pass":
            run.errors.append(f"report status {report.get('status')}")
        for k in ("n", "seed", "vary", "seed_scope"):
            if (env.get("monte_carlo") or {}).get(k) != run.request["monte_carlo"][k]:
                run.errors.append(f"reported monte_carlo.{k} differs from request")
        read_units(run, first_write_sign=1 if stem in (REV, NOM_REV) else -1)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        run.errors.append(str(exc))
    try:
        check_production_request(run, stem)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        run.errors.append(f"cannot verify production request: {exc}")
    return run


def corner_stats(pop, cid):
    values = [v for (c, _), v in pop.good.items() if c == cid]
    up, dn = ([v[n] * 1e3 for v in values] for n in (UP, DN))
    clock_cm = [v["latch_ckcm_v"] for v in values]
    return {"n_requested": pop.n, "n": len(values), "up_mv": stats(up), "dn_mv": stats(dn),
            "pooled_mv": paired_stats(up, dn), "hysteresis_mv": stats([u - d for u, d in zip(up, dn)]),
            "clock_cm_sigma_uv": stdev(clock_cm) * 1e6 if len(clock_cm) >= 2 else None,
            "input_cm_v": values[0]["latch_input_cm_v"] if values else None,
            "failed": [{"sample_index": i, "diagnostics": reasons} for (c, i), reasons in pop.failed.items() if c == cid],
            "seeds": [[i, *seed] for (c, i), seed in sorted(pop.seeds.items()) if c == cid]}


def negative_control(run):
    ranges = {}
    for name in (UP, DN):
        values = [v[name] * 1e3 for v in run.good.values()]
        ranges[name] = max(values) - min(values) if values else None
    ok = run.ok and len(run.good) >= 2 and all(r <= run.tol_mv for r in ranges.values())
    return {"n": len(run.good), "range_mv": ranges, "tol_mv": run.tol_mv, "ok": ok}


def known_answer(pop, ka, vos_mv):
    shifts, dq, unpaired = [], [], []
    for key, v in ka.good.items():
        base = pop.good.get(key)
        if base is None or ka.seeds[key] != pop.seeds[key]:
            cid, i = key
            reason = "missing valid population draw" if base is None else "draw seeds differ"
            unpaired.append(f"{cid}/mc{i}: {reason}")
            continue
        shifts.extend((v[name] - base[name]) * 1e3 for name in (UP, DN))
        dq.append(abs(v["latch_qcm_v"] - base["latch_qcm_v"]) * 1e3)
    error = max((abs(s + vos_mv) for s in shifts), default=None)
    shift_tol_mv = 2 * pop.tol_mv if pop.tol_mv is not None else None
    ok = (not pop.errors and ka.ok and len(dq) == len(ka.good) and len(dq) >= 2 and error is not None
          and shift_tol_mv is not None and error <= shift_tol_mv and max(dq) <= 0.05)
    return {"paired": len(dq), "unpaired": unpaired, "vos_mv": vos_mv, "mean_shift_mv": mean(shifts) if shifts else None,
            "max_abs_error_mv": error, "tol_mv": shift_tol_mv,
            "draw_fingerprint_max_dqcm_mv": max(dq, default=None), "ok": ok}


def order_control(forward, reverse, additional_pairs=()):
    """Check required draw pairs and any additional reversed draws."""
    pairs = []
    unpaired = []
    failures = []
    for key in sorted(reverse.required_draws.union(additional_pairs, reverse.good)):
        first = forward.good.get(key)
        swapped = reverse.good.get(key)
        if first is None or swapped is None or forward.seeds[key] != reverse.seeds[key]:
            unpaired.append(f"{key[0]}/mc{key[1]}")
            continue
        changes = []
        for name, direction in ((UP, "rising"), (DN, "falling")):
            change = (swapped[name] - first[name]) * 1e3
            changes.append(change)
            if abs(change) > forward.tol_mv * (1 + 1e-9):
                failures.append(f"{key[0]}/mc{key[1]} {direction} threshold changed by {change:+.6g} mV "
                                f"(limit {forward.tol_mv:g} mV)")
        pairs.append(changes)
    ok = (bool(pairs) and forward.ok and reverse.ok and forward.sections == reverse.sections
          and not (unpaired or failures))
    return {"paired": len(pairs), "unpaired": unpaired, "threshold_failures": failures,
            "max_abs_threshold_change_mv": max((abs(d) for pair in pairs for d in pair), default=None),
            "max_abs_midpoint_change_mv": max((abs(mean(pair)) for pair in pairs), default=None),
            "tol_mv": forward.tol_mv, "ok": ok}


def independence(run):
    cols = [[abs(v[f"hbt_indep_ic{i}"]) for v in run.good.values()] for i in range(1, 5)]
    n = len(run.good)
    corr, ratio_cv = [], []
    ic_cv = []
    if n >= 3 and all(min(c) > 0 for c in cols):
        ic_cv = [stdev(c) / mean(c) for c in cols]
        if min(ic_cv) > 0:
            for a, b in combinations(cols, 2):
                corr.append(correlation(a, b))
                ratios = [x / y for x, y in zip(a, b)]
                ratio_cv.append(stdev(ratios) / mean(ratios))
    ok = run.ok and len(corr) == 6 and max(map(abs, corr)) < 0.6 and min(ratio_cv) > 0.02
    return {"n": n, "ic_ua": [mean(c) * 1e6 for c in cols] if n else [], "ic_cv": ic_cv,
            "pair_correlation": corr, "pair_ratio_cv": ratio_cv, "ok": ok}


def readout_time(search):
    analysis = search.get("analysis")
    if not isinstance(analysis, dict) or analysis.get("kind") != "tran":
        return None
    args = analysis.get("args")
    fields = args.split() if isinstance(args, str) else []
    return fields[1] if len(fields) >= 2 else None


def summarize(out):
    issues = []
    inputs = out / "inputs"
    try:
        latch_sha = sha(inputs / "latch_cml.spice")
        pdk = json.loads((inputs / "pdk.json").read_text())
    except (OSError, ValueError) as exc:
        latch_sha, pdk = None, {}
        issues.append(str(exc))
    runs = {stem: load_run(out, stem, latch_sha) for stem in STEMS}
    pop, nom, ka, indep, rev, nom_rev = (runs[stem] for stem in STEMS)
    search = pop.searches.get(UP, {})
    bracket_mv = [search[k] * 1e3 for k in ("lo", "hi")] if search else None
    for run in runs.values():
        for spec in run.searches.values():
            if search and any(spec[k] != search[k] for k in ("lo", "hi", "tol")):
                run.errors.append("threshold searches use different bounds or resolution")

    corners = {cid: corner_stats(pop, cid) for cid in pop.sections}
    for cid, c in corners.items():
        for direction in ("up_mv", "dn_mv"):
            sd = c[direction]["sigma"]
            if pop.tol_mv is not None and (sd is None or sd <= pop.tol_mv):
                issues.append(f"{cid}: {direction} between-die sigma does not exceed search resolution")
        if c["pooled_mv"]["ci95_sigma"] is None:
            issues.append(f"{cid}: insufficient independent dies for pooled uncertainty")

    nominal_pairs = nom.good.keys() | nom.failed.keys()
    controls = {"negative": negative_control(nom),
                "known_answer": known_answer(pop, ka, 5.0),
                "independence": independence(indep),
                "order_mismatch": order_control(pop, rev),
                "order_nominal": order_control(nom, nom_rev, nominal_pairs)}
    dependencies = {"negative": (NOM,), "known_answer": (POP, KA), "independence": (INDEP,),
                    "order_nominal": (NOM, NOM_REV), "order_mismatch": (POP, REV)}
    for label, control in controls.items():
        control["errors"] = [f"{stem}: {error}" for stem in dependencies[label] for error in runs[stem].errors]
        if not control["ok"]:
            issues.append(f"{label} control failed")
    for stem, run in runs.items():
        issues.extend(f"{stem}: {message}" for message in run.errors)
        if run.failed:
            issues.append(f"{stem}: {len(run.failed)} missing or invalid draws")

    link = None
    if corners and not issues:
        default = max(corners, key=lambda cid: corners[cid]["pooled_mv"]["sigma"])
        widest = corners[default]["pooled_mv"]
        link = {"rule": "Use the simulated corner's pooled mean and sigma. For other R8 corners use the "
                        "simulated corner with the largest pooled sigma.",
                "default_corner": default, "mean_mv": widest["mean"], "sigma_mv": widest["sigma"]}
    return {
        "schema": 5, "issue": 457, "label": "simulated (latch mismatch Monte Carlo)",
        "qualified": link is not None, "diagnostics": issues,
        "latch_netlist": LATCH_NETLIST, "latch_netlist_sha256": latch_sha,
        "bench_netlist_sha256": pop.deck_sha, "pdk": pdk.get("release_tag"),
        "engine_version": pop.report.get("environment", {}).get("engine_version"),
        "monte_carlo": pop.request.get("monte_carlo"), "sections": pop.sections,
        "search": {"sources": {k: v["source"] for k, v in pop.searches.items()},
                   "analysis": search.get("analysis"), "bracket_mv": bracket_mv,
                   "readout": {k: readout_time(v) for k, v in pop.searches.items()},
                   "tol_mv": pop.tol_mv, "prior_state": {UP: 0, DN: 1}},
        "corners": corners, "controls": controls, "link": link,
        "runs": {stem: {"status": r.report.get("status"), "request_sha256": r.request_sha,
                        "deck_sha256": r.deck_sha, "valid": len(r.good),
                        "remote": r.report.get("environment", {}).get("remote"),
                        "failed": {f"{cid}/mc{i}": reasons for (cid, i), reasons in r.failed.items()}}
                 for stem, r in runs.items()},
    }


def fmt(x):
    return "n/a" if x is None else f"{x:.4g}"


def interval(pair):
    return "n/a" if pair is None else f"[{fmt(pair[0])}, {fmt(pair[1])}]"


def markdown(s):
    readout = s["search"]["readout"]
    lines = [
        "# RX latch input offset under mismatch (#457)", "",
        "**Simulated sizing evidence.** " + ("Qualified for R8." if s["qualified"] else "Unqualified for R8."),
        "", "## Method", "",
        "The quiescent code-7 CTLE with ideal resistors sets the data common mode, as in latch_regen.sp. "
        "The 5 GHz clock buffer and CTLE use nominal HBTs (mm_ok=0). Mismatch applies to the six latch HBTs "
        "and five rsil resistors. The PDK models HBT mismatch by a per-instance area factor "
        "agauss(1, 0.1, 1), independent of Nx.",
        f"The two bisections per die vary the differential input in {interval(s['search']['bracket_mv'])} mV "
        f"at {fmt(s['search']['tol_mv'])} mV resolution. The requested transient stop times are "
        f"`{readout.get(UP) or 'n/a'}` for the rising threshold and "
        f"`{readout.get(DN) or 'n/a'}` for the falling threshold. "
        "Every probe uses the same die. Qualification requires matched conditioning in both write orders "
        "and the production decision predicate, q > 0 at the 495 ps end-of-hold readout.",
        f"PDK {s['pdk']}, ngspice {s['engine_version']}. Submitted latch SHA-256 "
        f"`{s['latch_netlist_sha256']}`, population deck SHA-256 `{s['bench_netlist_sha256']}`. "
        "The submitted requests, decks and latch are archived in `inputs/`. Seeds, sections, hashes, "
        "job metadata and failed-unit diagnostics are in `offset-summary.json`.",
        "", "## Population", "",
        "Both prior states have equal weight. The 95% mean interval uses a Student-t interval on die "
        "midpoints. The pooled variance combines the sample variance between die midpoints and the mean "
        "within-die variance. Its sigma interval uses a delete-one-die jackknife standard error and "
        "a t critical value (lower bound zero). Directional intervals are in the summary.",
        "", "| Corner | Valid / requested dies | Up mean / sigma (mV) | Down mean / sigma (mV) | "
        "Pooled mean [95% CI] (mV) | Pooled sigma [95% CI] (mV) | Mean hysteresis (mV) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cid, c in s["corners"].items():
        u, d, p = c["up_mv"], c["dn_mv"], c["pooled_mv"]
        lines.append(f"| {cid} | {c['n']} / {c['n_requested']} | {fmt(u['mean'])} / {fmt(u['sigma'])} | "
                     f"{fmt(d['mean'])} / {fmt(d['sigma'])} | {fmt(p['mean'])} {interval(p['ci95_mean'])} | "
                     f"{fmt(p['sigma'])} {interval(p['ci95_sigma'])} | {fmt(c['hysteresis_mv']['mean'])} |")
    n, k, i = (s["controls"][key] for key in ("negative", "known_answer", "independence"))
    def verdict(control):
        if control["ok"]:
            return "**HOLDS**"
        if control["errors"]:
            return "**FAILS** (" + "; ".join(control["errors"]) + ")"
        return "**FAILS**"

    lines += ["", "## Controls", "",
              f"- Negative (plain sections) {verdict(n)}. {n['n']} valid draws. "
              f"Up/down ranges {fmt(n['range_mv'][UP])} / {fmt(n['range_mv'][DN])} mV "
              f"at {fmt(n['tol_mv'])} mV resolution.",
              f"- Known answer (+5 mV input) {verdict(k)}. {k['paired']} pairs matched by PVT, index and seeds. "
              f"Mean shift {fmt(k['mean_shift_mv'])} mV, maximum error {fmt(k['max_abs_error_mv'])} mV "
              f"(limit {fmt(k['tol_mv'])} mV). Maximum q common-mode difference "
              f"{fmt(k['draw_fingerprint_max_dqcm_mv'])} mV (limit 0.05 mV).",
              f"- Per-device independence {verdict(i)}. Four grounded-substrate HBTs at one bias, "
              f"{i['n']} valid draws. Each pair requires |correlation| < 0.6 and current-ratio CV > 0.02. "
              f"Maximum |correlation| {fmt(max(map(abs, i['pair_correlation']), default=None))}, "
              f"minimum ratio CV {fmt(min(i['pair_ratio_cv'], default=None))}."]
    for name, kind in (("order_nominal", "nominal"), ("order_mismatch", "mismatch")):
        control = s["controls"][name]
        lines.append(f"- Reversed writes ({kind}) {verdict(control)}. {control['paired']} seed-matched pairs, "
                     f"maximum absolute threshold change {fmt(control['max_abs_threshold_change_mv'])} mV "
                     f"(limit {fmt(control['tol_mv'])} mV). "
                     f"Maximum absolute midpoint change {fmt(control['max_abs_midpoint_change_mv'])} mV.")
    lines += ["", "## Run diagnostics", ""]
    for control_name in ("order_nominal", "order_mismatch"):
        for unit in s["controls"][control_name]["unpaired"]:
            lines.append(f"- {control_name}: {unit} has no valid same-die, opposite-write pair.")
        lines.extend(f"- {control_name}: {failure}" for failure in s["controls"][control_name]["threshold_failures"])
    for stem, run in s["runs"].items():
        lines.append(f"- {stem}: {run['status'] or 'no report'}, {run['valid']} valid units.")
        for unit, reasons in run["failed"].items():
            lines.append(f"  - {unit}: {', '.join(reasons)}")
    lines.extend(f"- Known-answer pair {reason}" for reason in k["unpaired"])
    lines.extend(f"- {message}" for message in s["diagnostics"])
    if s["qualified"]:
        link = s["link"]
        lines += ["", "## R8 input", "", link["rule"], "",
                  f"Default {link['default_corner']}, mean {fmt(link['mean_mv'])} mV, "
                  f"sigma {fmt(link['sigma_mv'])} mV. Sampler noise remains an assumption."]
    return "\n".join(lines) + "\n"


def main(argv):
    out = Path(argv[1])
    report = out / "record.md"
    target = out / "offset-summary.json"
    if report.exists() or target.exists():
        print(f"make_record_offset.py: refusing to overwrite existing evidence in {out}", file=sys.stderr)
        return 1
    summary = summarize(out)
    # Publish the machine-readable verdict last. Hard links create each
    # destination atomically and refuse an existing file even on a racing run.
    with TemporaryDirectory(dir=out) as tmp:
        staged = Path(tmp) / target.name
        staged.write_text(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n")
        staged_report = Path(tmp) / report.name
        staged_report.write_text(markdown(summary))
        os.link(staged_report, report)
        os.link(staged, target)
    print("make_record_offset.py:", "qualified for R8" if summary["qualified"] else "unqualified, see record.md")
    return 0 if summary["qualified"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
