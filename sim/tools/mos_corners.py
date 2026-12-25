"""Shared MOS process pairings and model inputs for the SG13G2 MOS benches.

sim/tx/make_tb.py and sim/rx/tools/gen_requests.py each used to carry their own
copy of these, so a model-path, preload or pairing correction needed the same
edit in both generators. Both run with `python3 -I`, so each puts this
directory on sys.path itself, as for hbt_corners.
"""

from hbt_corners import CAP_LIB, HBT_LIB

MOS_LIB = "libs.tech/ngspice/models/cornerMOSlv.lib"
RES_LIB = "libs.tech/ngspice/models/cornerRES.lib"
OSDI = ["$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi/" + f
        for f in ("psp103.osdi", "psp103_nqs.osdi", "r3_cmc.osdi", "mosvar.osdi")]
# (corner name, MOS section, HBT / CAP / RES section) the MOS corner is ganged
# with. fs / sf have no HBT skew, so they ride the typical HBT/CAP/RES.
PAIRING = (("tt_typ", "tt", "typ"), ("ff_bcs", "ff", "bcs"), ("ss_wcs", "ss", "wcs"),
           ("fs_typ", "fs", "typ"), ("sf_typ", "sf", "typ"))


def mos_processes(debug=False):
    """The ordered process dictionaries of the MOS benches, or the first in debug."""
    return [{"name": name, "sections": [
        {"lib": MOS_LIB, "section": "mos_" + mos},
        {"lib": HBT_LIB, "section": "hbt_" + other},
        {"lib": CAP_LIB, "section": "cap_" + other},
        {"lib": RES_LIB, "section": "res_" + other}]}
        for name, mos, other in (PAIRING[:1] if debug else PAIRING)]
