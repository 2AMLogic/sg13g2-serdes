#!/usr/bin/env python3
"""Read the routed ctle cell back with the IHP foundry extractor and adapt it for the F4 AC bench (issue #484).

    source scripts/env.sh
    .venv/bin/python -I sim/bench/extract_ctle.py --gds <ctle.gds> --out <record-dir>

The curated engine does not extract the CTLE's HBTs, so this runs the pinned IHP-Open-PDK v0.3.0
foundry runner `run_lvs.py --net_only --no_simplify` on the leaf, as layout/analog/rx/check_resistors.py
does for the resistors. That mode extracts devices and connectivity only: no interconnect resistance
or capacitance is extracted, and none is added here.

Writes into --out:
  ctle_extracted.cir                 the raw foundry extraction, as run_lvs.py wrote it
  run_lvs.log                        the runner's summary log (KLayout version, switches, outcome)
  ctle_extracted.spice               the simulator adapter: `.subckt ctle <ports in the schematic order>` and
                                     every foundry card as a call of the pinned ngspice subcircuit
                                     (Q$n -> XQn, R$n -> XRn, C$n -> XCn; nodes and parameters unchanged)
  f4_ctle_ac_extracted.sp            sim/bench/f4_ctle_ac.sp with only the .include line changed
  f4_ctle_ac_extracted.request.json  sim/bench/f4_ctle_ac_dense.request.json with the netlist renamed, a
                                     cornerRES.lib section ganged to each process and the r3_cmc.osdi preload
  extraction.json                    provenance: source GDS, extractor and model hashes, the device census
                                     and the binding of every schematic device to its extracted cards

The adapter refuses a cell whose 13 ports, 22 HBT terminal groups with their finger counts, 14 resistors
or two MIMs do not account for every schematic device and every extracted card. Everything here is a
bench input, not a result: no limits, nothing recorded.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

bench = pathlib.Path(__file__).resolve().parent
repo = bench.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
sys.path.insert(0, str(bench))
import gen_f4  # noqa: E402
from gen_common import write_request  # noqa: E402

CELL = "ctle"
SCHEMATIC = repo / "design/rx/netlists" / (CELL + ".spice")
DENSE_DECK = bench / "f4_ctle_ac.sp"
SCHEMATIC_INCLUDE = ".include ../../design/rx/netlists/ctle.spice"
RAW, LOG, SUBCKT, DECK, REQUEST, INFO = ("ctle_extracted.cir", "run_lvs.log", "ctle_extracted.spice",
                                         "f4_ctle_ac_extracted.sp", "f4_ctle_ac_extracted", "extraction.json")
RUN_LVS, LVS_DECK = "klayout/tech/lvs/run_lvs.py", "klayout/tech/lvs/sg13g2.lvs"
MODELS = "ngspice/models/"
RES_LIB = "libs.tech/" + MODELS + "cornerRES.lib"
OSDI = "ngspice/osdi/r3_cmc.osdi"
MODEL_LIBS = ("cornerHBT.lib", "cornerCAP.lib", "cornerDIO.lib", "cornerRES.lib")
HBT, RESISTORS, MIM, SUBSTRATE = "npn13G2", {"rsil", "rppd"}, "cap_cmim", "vss"
ARGS = ["--net_only", "--no_simplify"]
CARD = re.compile(r"^([QRC])\$(\d+)\s+(\S.*)$")
KVERSION = re.compile(r"Your Klayout version is: *(.*)")


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def kv(tokens):
    return dict(t.split("=", 1) for t in tokens if "=" in t)


def pdk_variant():
    return json.loads((repo / "sim/pdk.json").read_text())["variant"]


def osdi_preload():
    return ["$PDK_ROOT/%s/libs.tech/%s" % (pdk_variant(), OSDI)]


def schematic(text):
    """Ports, HBTs, resistors and MIMs of design/rx/netlists/ctle.spice."""
    ports, hbts, resistors, mims = None, [], [], []
    for line in text.splitlines():
        t = line.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0] == ".subckt":
            if t[1] != CELL:
                raise ValueError(f"{SCHEMATIC.name}: unexpected subcircuit {t[1]}")
            ports = t[2:]
        elif t[0].startswith(("XQ", "XS")) and t[5] == HBT:
            hbts.append(dict(schematic=t[0], c=t[1], b=t[2], e=t[3], sub=t[4], nx=int(kv(t[6:])["Nx"])))
        elif t[0].startswith("XC") and MIM in t:
            mims.append(dict(schematic=t[0], a=t[1], b=t[2]))
        elif t[0].startswith("R") and kv(t[4:]) in ({}, {"m": "1"}):
            resistors.append(dict(schematic=t[0], a=t[1], b=t[2], ohm=float(t[3])))
        elif t[0] != ".ends":
            raise ValueError(f"{SCHEMATIC.name}: unsupported card {line!r}")
    if ports is None:
        raise ValueError(f"{SCHEMATIC.name}: no .subckt {CELL}")
    return dict(ports=ports, hbts=hbts, resistors=resistors, mims=mims)


def parse_raw(text):
    """The raw extraction's .SUBCKT header and every device card, in file order."""
    top, cards = None, []
    for line in text.splitlines():
        t = line.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0].upper() == ".SUBCKT":
            top = t[1:]
        elif t[0].upper() == ".ENDS":
            continue
        else:
            match = CARD.match(line.strip())
            if match is None:
                raise ValueError(f"unexpected extracted card {line!r}")
            kind, num, rest = match.groups()
            tokens = rest.split()
            n_params = len(kv(tokens))
            if n_params == 0 or len(tokens) - n_params < 2:
                raise ValueError(f"unexpected extracted card {line!r}")
            cards.append(dict(kind=kind, num=int(num), model=tokens[len(tokens) - n_params - 1],
                              nodes=tokens[:len(tokens) - n_params - 1], params=kv(tokens), line=line.strip()))
    if top is None or not cards:
        raise ValueError("raw extraction carries no .SUBCKT or no device card")
    return top, cards


def call(card):
    """The simulator name of an extracted card: Q$7 -> XQ7. The foundry's Q/R/C prefixes would select ngspice's
    built-in devices; every card here is a call of a PDK subcircuit, so each takes the X prefix."""
    return "X" + card["kind"] + str(card["num"])


def subckt_text(ports, cards):
    lines = [f".subckt {CELL} {' '.join(ports)}"]
    lines += [call(c) + " " + CARD.match(c["line"]).group(3) for c in cards]
    return "\n".join(lines + [f".ends {CELL}"]) + "\n"


def bind(top, cards, sch):
    """Account every extracted card for a schematic device; -> (subcircuit text, census).

    HBTs are grouped by their C/B/E/substrate terminals and the group's finger count
    (Nx x m summed over its cards) must equal the schematic instance's Nx. The foundry
    may swap a resistor's or MIM's two ends, so those are paired by their net set.
    """
    if top != [CELL]:
        raise ValueError(f"raw extraction is of {top}, expected a port-less {CELL}")
    devices = sch["hbts"] + sch["resistors"] + sch["mims"]
    nets = {n for c in cards for n in c["nodes"]}
    sch_nets = set(sch["ports"]) | {v for d in devices for k, v in d.items() if k in ("c", "b", "e", "sub", "a")}
    if missing := sorted(set(sch["ports"]) - nets):
        raise ValueError(f"ports {missing} are not extracted nets")
    if extra := sorted(nets - sch_nets):
        raise ValueError(f"extracted nets {extra} are not schematic nets")

    groups = {}
    for c in cards:
        if c["kind"] != "Q":
            continue
        if c["model"] != HBT or len(c["nodes"]) != 4:
            raise ValueError(f"{c['line']!r}: expected a four-terminal {HBT}")
        groups.setdefault(tuple(c["nodes"]), []).append(c)
    hbts = []
    for d in sch["hbts"]:
        group = groups.pop((d["c"], d["b"], d["e"], d["sub"]), [])
        fingers = sum(int(c["params"]["Nx"]) * int(c["params"]["m"]) for c in group)
        if fingers != d["nx"]:
            raise ValueError(f"{d['schematic']}: {fingers} extracted fingers on "
                             f"{d['c']}/{d['b']}/{d['e']}/{d['sub']}, schematic Nx={d['nx']}")
        hbts.append(dict(d, fingers=fingers, cards=[call(c) for c in group]))
    if groups:
        raise ValueError(f"extracted HBTs on {list(groups)} match no schematic instance")

    def paired(kind, models, substrate, devices):
        found = {}
        for c in cards:
            if c["kind"] != kind:
                continue
            ends = frozenset(c["nodes"][:2])
            if (c["model"] not in models or len(c["nodes"]) != 2 + substrate
                    or substrate and c["nodes"][2] != SUBSTRATE):
                raise ValueError(f"{c['line']!r}: unexpected {kind} card")
            if len(ends) != 2 or ends in found:
                raise ValueError(f"{c['line']!r}: shorted or duplicated device terminals")
            found[ends] = c
        rows = []
        for d in devices:
            c = found.pop(frozenset((d["a"], d["b"])), None)
            if c is None:
                raise ValueError(f"{d['schematic']}: no extracted device between {d['a']} and {d['b']}")
            rows.append(dict({k: v for k, v in d.items() if k not in ("a", "b")}, nets=[d["a"], d["b"]],
                             extracted=call(c), model=c["model"], params=c["params"]))
        if found:
            raise ValueError(f"extracted {kind} cards {[call(c) for c in found.values()]} match no schematic device")
        return rows

    resistors, mims = paired("R", RESISTORS, 1, sch["resistors"]), paired("C", {MIM}, 0, sch["mims"])
    census = dict(
        ports=list(sch["ports"]),
        nets=dict(extracted=len(nets), ports=len(sch["ports"]), internal=len(nets - set(sch["ports"]))),
        hbts=dict(groups=len(hbts), fingers=sum(r["fingers"] for r in hbts), instances=hbts),
        resistors=dict(count=len(resistors), instances=resistors),
        mims=dict(count=len(mims), instances=mims))
    return subckt_text(sch["ports"], cards), census


def extract_deck():
    """The dense bench with the schematic include swapped for the extracted subcircuit."""
    deck = DENSE_DECK.read_text()
    if deck.count(SCHEMATIC_INCLUDE) != 1:
        raise ValueError(f"{DENSE_DECK.name}: expected exactly one {SCHEMATIC_INCLUDE!r}")
    return deck.replace(SCHEMATIC_INCLUDE, f".include {SUBCKT}")


def extract_request():
    """The dense request on the extracted deck, with the sections its physical resistors need."""
    request = json.loads(json.dumps(gen_f4.ctle_request()))     # tuples -> lists
    request["netlist"] = DECK
    for process in request["corners"]["process"]:
        process["sections"].append(dict(lib=RES_LIB, section="res_" + process["name"].removeprefix("hbt_")))
    request["options"]["osdi_preload"] = osdi_preload()
    return request


def foundry_extract(gds, run_dir, tech):
    """Run the pinned foundry runner; -> (raw netlist path, summary log text)."""
    subprocess.run([sys.executable, str(tech / RUN_LVS), "--layout", str(gds), "--topcell", CELL,
                    "--run_dir", str(run_dir), *ARGS], check=True, stdout=sys.stderr)
    logs = sorted(run_dir.glob("lvs_run_*.log"), key=lambda p: p.stat().st_mtime)
    return run_dir / f"{gds.stem}_extracted.cir", logs[-1].read_text()


def resistor_models(models):
    """Sheet resistances per corner section and temperature coefficients of the two resistor models."""
    tc = {}
    text = (models / "resistors_mod.lib").read_text()
    for name, model in (("rmod_rsil", "rsil"), ("res_rppd", "rppd")):
        params = dict(re.findall(r"(\w+)\s*=\s*(\S+)", text.split(f".model {name} r3_cmc", 1)[1].split(".ends", 1)[0]))
        tc[model] = dict(tc1_per_c=float(params["tc1"]), tc2_per_c2=float(params["tc2"]))
    rsh = {}
    for section, body in re.findall(r"\.LIB\s+(res_\w+)\n(.*?)\.ENDL", (models / "cornerRES.lib").read_text(), re.S):
        if section in ("res_typ", "res_bcs", "res_wcs"):
            params = dict(re.findall(r"\.param\s+(rsh_\w+)\s*=\s*([\d.]+)", body))
            rsh[section.removeprefix("res_")] = {k.removeprefix("rsh_"): float(v) for k, v in params.items()}
    return dict(temperature_coefficients=tc, sheet_resistance_ohm_per_square=rsh)


def ngspice_version():
    banner = subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout
    found = re.search(r"ngspice-(\d+)", banner)
    return found.group(1) if found else None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--gds", required=True, type=pathlib.Path, help="the routed ctle leaf")
    parser.add_argument("--out", required=True, type=pathlib.Path, help="record directory to write into")
    parser.add_argument("--run-dir", type=pathlib.Path, help="keep the runner's working directory here")
    args = parser.parse_args()
    tech = pathlib.Path(os.environ["PDK_ROOT"]).resolve() / pdk_variant() / "libs.tech"
    gds, out = args.gds.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for name in (RAW, LOG, SUBCKT, DECK, REQUEST + ".request.json", INFO):
        if (out / name).exists():
            raise FileExistsError(f"{out / name}: extraction records are append-only")
    run_dir = args.run_dir or pathlib.Path(tempfile.mkdtemp(prefix="ctle-extract-"))
    raw, log = foundry_extract(gds, run_dir / CELL, tech)
    for root, tag in ((str(run_dir), "<run-dir>"), (os.environ["PDK_ROOT"], "$PDK_ROOT"), (str(repo), "<repo>")):
        log = log.replace(root, tag)
    raw_text = raw.read_text()
    text, census = bind(*parse_raw(raw_text), schematic(SCHEMATIC.read_text()))
    (out / RAW).write_text(raw_text)
    (out / LOG).write_text(log)
    (out / SUBCKT).write_text(text)
    (out / DECK).write_text(extract_deck())
    write_request(out, REQUEST, extract_request())
    version = KVERSION.search(log)
    models = tech / MODELS
    info = dict(
        cell=CELL,
        source_gds=dict(path=gds.relative_to(repo).as_posix(), sha256=sha(gds)),
        extractor=dict(runner="IHP-Open-PDK " + RUN_LVS, pdk=pdk_variant(),
                       release=json.loads((repo / "sim/pdk.json").read_text())["release_tag"],
                       args=["--layout", gds.name, "--topcell", CELL, *ARGS],
                       run_lvs_sha256=sha(tech / RUN_LVS), lvs_deck_sha256=sha(tech / LVS_DECK),
                       klayout_version=version.group(1).strip() if version else None,
                       interconnect_parasitics="None extracted (--net_only extracts devices and connectivity only): "
                                               "no interconnect resistance or capacitance is extracted or added"),
        raw_extraction=dict(path=RAW, sha256=sha(out / RAW), log=LOG, top=[CELL], ports=[]),
        card_map="Q$n -> XQn, R$n -> XRn, C$n -> XCn: subcircuit calls of the pinned ngspice models; "
                 "nodes and parameters unchanged",
        simulator_input=dict(
            subckt=dict(path=SUBCKT, sha256=sha(out / SUBCKT)),
            deck=dict(path=DECK, sha256=sha(out / DECK), base="sim/bench/f4_ctle_ac.sp",
                      change=f"{SCHEMATIC_INCLUDE} -> .include {SUBCKT}"),
            request=dict(path=REQUEST + ".request.json", sha256=sha(out / (REQUEST + ".request.json")),
                         base="sim/bench/f4_ctle_ac_dense.request.json",
                         change="netlist renamed; cornerRES.lib section res_typ/bcs/wcs ganged to hbt_typ/bcs/wcs; "
                                "options.osdi_preload r3_cmc.osdi")),
        census=census,
        model_sections_added=dict(
            **{lib: sha(models / lib) for lib in MODEL_LIBS},
            osdi_preload=osdi_preload(), osdi_sha256=sha(tech / OSDI), resistor_models=resistor_models(models)),
        tools=dict(klt=json.loads((repo / "layout/toolchain.json").read_text())["klt_install"],
                   ngspice=ngspice_version()))
    (out / INFO).write_text(json.dumps(info, indent=1, sort_keys=True) + "\n")
    print(f"{out}: {len(census['ports'])} ports, {census['hbts']['groups']} HBT groups / "
          f"{census['hbts']['fingers']} fingers, {census['resistors']['count']} resistors, "
          f"{census['mims']['count']} MIMs")


if __name__ == "__main__":
    main()
