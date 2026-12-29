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
        if path and PurePosixPath(path).name == "r3_cmc.osdi":
            digest = module.get("sha256")
            if digest and re.fullmatch(r"[0-9a-f]{64}", digest):
                return digest
    return None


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
