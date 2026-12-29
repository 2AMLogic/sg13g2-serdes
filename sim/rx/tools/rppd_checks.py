"""Checks used before reporting R9 Monte Carlo results."""
from pathlib import PurePosixPath
import re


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


def complete_population(report, request):
    """Require the declared draws at each edge before calculating a sample spread."""
    mc = request["monte_carlo"]
    observed = report["environment"].get("monte_carlo") or {}
    if report.get("errored") != 0 or any(observed.get(key) != value for key, value in mc.items()):
        return False
    edges = request["corners"].get("params", {}).get("p11x", [None])
    expected = {(edge, i) for edge in edges for i in range(mc["n"])}
    corners = report["corners"]
    actual = {((c.get("params") or {}).get("p11x"), (c.get("monte_carlo") or {}).get("sample_index"))
              for c in corners}
    return len(corners) == len(expected) and actual == expected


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
