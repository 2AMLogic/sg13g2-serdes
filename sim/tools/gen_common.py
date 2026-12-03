"""Shared plumbing for the `klt sim` request generators (issue #305).

sim/tx/make_tb.py, sim/rx/tools/gen_requests.py and sim/bench/gen_r6_r20.py each
used to carry their own copy of these three helpers, so a request-schema change
needed the same edit in four envelopes. All three run with `python3 -I`, so
each puts this directory on sys.path itself, as for hbt_corners.
"""

import json
import os


def inline(netdir, cell):
    """The exported cell netlist `netdir/cell.spice` without its `**` header lines."""
    with open(os.path.join(netdir, cell + ".spice")) as f:
        return "".join(l for l in f if not l.startswith("**"))


def ngspice_request(
    netlist, lib, corners, analysis, measurements, timeout_s, **extra_options
):
    """The ngspice request envelope every bench uses, in a fixed key order.

    The committed `<name>.request.json` files are compared byte for byte
    (scripts/check-ci.sh, fresh_sim_decks), so the key order is part of the
    contract. `extra_options` override one of the three defaults in place or
    are appended after them.
    """
    opts = {"stage_model_inputs": True, "timeout_s": timeout_s, "keep_artifacts": False}
    opts.update(extra_options)
    return {
        "engine": "ngspice",
        "netlist": netlist,
        "models": {"pdk": "ihp-sg13g2", "lib": lib},
        "corners": corners,
        "analysis": analysis,
        "measurements": measurements,
        "options": opts,
    }


def write_request(outdir, name, request):
    """Write `outdir/name.request.json` (indent=2, trailing newline)."""
    with open(os.path.join(outdir, name + ".request.json"), "w") as f:
        json.dump(request, f, indent=2)
        f.write("\n")


def write_pair(outdir, name, deck, request):
    """Write `outdir/name.sp`, then its request through write_request."""
    with open(os.path.join(outdir, name + ".sp"), "w") as f:
        f.write(deck)
    write_request(outdir, name, request)
