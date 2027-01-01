"""Checks used before reporting R9 termination results."""
from itertools import product
import hashlib
import json
import math
from pathlib import PurePosixPath
import re
from statistics import mean, variance


def loaded_r3_digest(environment):
    """Use the executor's digest, including klt's cross-shard consensus on batch."""
    batch = (environment.get("backend") or {}).get("resolved") == "batch"
    field = "osdi_preload_runner_resolved" if batch else "osdi_preload"
    for module in environment.get(field) or []:
        path = module.get("entry" if batch else "name")
        if isinstance(path, dict):
            path = path.get("pdk_relative")
        if isinstance(path, str) and PurePosixPath(path).name == "r3_cmc.osdi":
            digest = module.get("sha256")
            if isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest):
                return digest
    return None


def matches_circuit(environment, expected_files):
    """Check the deck and includes together; a CTLE change alters the pad loading."""
    closure = {item.get("path"): item.get("sha256")
               for item in environment.get("netlist_closure") or [] if item.get("scope") == "repo"}
    return closure == expected_files


def request_digest(request):
    """klt 0.10.0 single-job receipt digest. The CLI capacity wait is submission-only."""
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def matches_submission(report, submitted, expected, receipt):
    """Bind the full request, including section selections, to the reported fleet job."""
    env = report["environment"]
    remote = env.get("remote") or {}
    job = remote.get("job_id")
    return ((env.get("backend") or {}).get("resolved") == "batch"
            and bool(job) and receipt.get("job_id") == job
            and receipt.get("request_sha256") == request_digest(submitted) == request_digest(expected)
            and receipt.get("unit_count") == report["corner_count"] == len(report["corners"])
            and receipt.get("netlist_sha256") == env["netlist_sha256"]
            and receipt.get("netlist_closure") == [{"sha256": item["sha256"]}
                                                   for item in env["netlist_closure"][1:]]
            and receipt.get("state") == remote.get("state") in ("done", "failed"))


def _axis_rows(columns):
    """klt zips the columns within one supply or parameter axis."""
    names = sorted(columns)
    if not names:
        return [()]
    rows = zip(*(columns[k] for k in names), strict=True)
    return [tuple(zip(names, values)) for values in rows]


def complete_population(report, request):
    """Require each requested R9 coordinate exactly once, including its draw index."""
    mc = request.get("monte_carlo", {})
    observed = report["environment"].get("monte_carlo") or {}
    if (report.get("errored") != 0 or bool(mc) != bool(observed)
            or any(observed.get(key) != value for key, value in mc.items())):
        return False
    axes = request["corners"]
    if axes.keys() - {"process", "temperature_c", "supply_v", "params"}:
        return False
    expected = set(product((p["name"] for p in axes["process"]), axes["temperature_c"],
                           _axis_rows(axes.get("supply_v", {})), _axis_rows(axes.get("params", {})),
                           range(mc["n"]) if mc else [None]))
    corners = report.get("corners", [])
    if any(not isinstance(c.get("supply_v"), dict) or c.get("options") or c.get("variant")
           for c in corners):
        return False
    actual = {(c.get("process"), c.get("temperature_c"), tuple(sorted(c["supply_v"].items())),
               tuple(sorted((c.get("params") or {}).items())), (c.get("monte_carlo") or {}).get("sample_index"))
              for c in corners}
    return bool(expected) and len(corners) == len(expected) and actual == expected


GRID_UM = 0.005   # SG13G2 drawing grid: layout rules section 3.1, every feature on 5 nm


def on_drawing_grid(length_um):
    """True when a drawn dimension in um is a whole number of 5 nm grid steps."""
    steps = length_um / GRID_UM
    return abs(steps - round(steps)) < 1e-6


def window_edges(deck):
    """Per p11x edge: (strip width um, body rsh ohm/sq, contact rz ohm at 27 C), from the deck.

    Check the generated window bench's active statements and fixed leg geometry.
    """
    statements = []
    for raw in deck.splitlines()[1:]:  # SPICE reserves the first line for the title.
        line = re.split(r"\s+(?:\$|;|//)", raw, maxsplit=1)[0].strip().lower()
        if not line or line.startswith("*"):
            continue
        if line == ".end":
            break
        if line.startswith("+") and statements:
            statements[-1] += " " + line[1:].lstrip()
        else:
            statements.append(line)

    params = [line for line in statements if line.split(maxsplit=1)[0] == ".param"]

    def parameter(name, expression):
        assignments = [line for line in params if re.search(rf"\b{name}\s*=", line)]
        if len(assignments) == 1:
            match = re.fullmatch(rf"\.param\s+{name}\s*=\s*{expression}", assignments[0])
            if match:
                return tuple(map(float, match.groups()))
        raise ValueError(f"p.11 window deck requires one active .param {name} with the generated expression")

    number = r"(\d+(?:\.\d+)?)"
    width_lo, width_delta = parameter("p11w", rf"{number}\s*-\s*{number}\s*\*\s*p11x")
    sheet_lo, sheet_delta = parameter("p11sheet", rf"{number}\s*\+\s*{number}\s*\*\s*p11x")
    reference, = parameter("rsh_rppd", rf"p11sheet\s*\*\s*{number}\s*/\s*p11w")
    contact_ref, = parameter("p11rzspec", rf"35e-6\s*\*\s*{number}\s*/\s*p11w")
    if reference != 2.006 or contact_ref != reference:
        raise ValueError("p.11 window body and contacts must both use the 2.006 um target width")

    drawn_width = 2.0
    expected_geometry = {f"w={drawn_width:g}u", "l=0.505u", "m=2", "b=0", "rzspec=p11rzspec"}
    tokens = [re.sub(r"\s*=\s*", "=", line).split() for line in statements]
    for leg, pads in (("xrtp", ("padp", "rtp_sense")), ("xrtn", ("padn",))):
        instances = [parts for parts in tokens if parts[0] == leg]
        if len(instances) != 1:
            raise ValueError(f"p.11 window deck requires one active {leg.upper()} instance")
        instance = instances[0]
        if (len(instance) != 5 + len(expected_geometry) or instance[1] not in pads
                or instance[2:5] != ["vcm", "0", "rppd"] or set(instance[5:]) != expected_geometry):
            raise ValueError(f"{leg.upper()} must use the window rppd geometry and rzspec=p11rzspec")

    edges = {}
    for x in (0, 1):
        width = width_lo - x * width_delta
        sheet = sheet_lo + x * sheet_delta
        edges[x] = width, sheet * reference / width, 35 * contact_ref / width / drawn_width
    return edges


def single_leg_expectation(rsh, rz, width, length, strips, temperature):
    """First-order R and variance for one rppd instance of the pinned mismatch card (µm, Ω)."""
    drawn = width + 0.006   # wrapper's W input to r3_cmc; sw_mmgeo=0
    effective = drawn + 0.006   # model xw
    dt = temperature - 27
    body = rsh * length / (effective * strips) * (1 + dt * (170e-6 + dt * 0.4e-6))
    contacts = 2 * rz / strips * (1 - dt * 950e-6)
    # Linearize exp(delta_rsh) * (L + delta_l) / (W + delta_w).
    # Each independent gauss(1,1,1) has mean 1 and variance 1.
    shifts = (body * 0.015 / math.sqrt(strips * length * drawn),
              body * 0.01 / (length * math.sqrt(strips * drawn)),
              -body * 0.01 / (effective * math.sqrt(strips * length)))
    return contacts + body + sum(shifts), sum(s * s for s in shifts)


def single_leg_check(currents, expected_mean, expected_variance):
    """Compare 0.5 V / |I(XRtp)| with the card, allowing four sampling standard errors."""
    if len(currents) < 2 or any(i is None or not math.isfinite(i) or i <= 0 for i in currents):
        return None
    values = [0.5 / i for i in currents]
    avg, var, n = mean(values), variance(values), len(values)
    ok = (abs(avg - expected_mean) <= 4 * math.sqrt(expected_variance / n)
          and abs(var - expected_variance) <= 4 * expected_variance * math.sqrt(2 / (n - 1)))
    return avg, var, ok


def control_detected(report):
    """The negative leg fault must trip the differential grade on the high-Z side."""
    corners = report.get("corners", [])
    if len(corners) != 1 or report.get("errored") != 0 or report.get("status") != "fail":
        return False
    readings = {item["name"]: item for item in corners[0]["measurements"]}
    diff = readings.get("pad_idiff_0p1g_a", {})
    current = diff.get("value")
    positive = readings.get("positive_pad_current_a", {}).get("value")
    return (diff.get("status") == "fail" and current is not None and 0 < current < 1/110
            and positive is not None and 1/110 <= positive <= 1/90)
