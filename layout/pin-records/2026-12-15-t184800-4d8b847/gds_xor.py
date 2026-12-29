"""Geometric XOR of two GDS files' flattened top cells, per layer.

usage: gds_xor.py A.gds B.gds [top]
Prints one line per layer that differs: layer, polygon count of A^B, and the
signed area delta (B - A) in um^2. Prints "IDENTICAL" when no layer differs.
"""
import sys
import klayout.db as kdb


def load(path, top=None):
    ly = kdb.Layout()
    ly.read(path)
    cell = ly.cell(top) if top else ly.top_cell()
    return ly, cell


def regions(ly, cell):
    out = {}
    for layer in ly.layer_indexes():
        info = ly.get_info(layer)
        reg = kdb.Region(cell.begin_shapes_rec(layer))
        out[(info.layer, info.datatype)] = reg
    return out


a_path, b_path = sys.argv[1], sys.argv[2]
top = sys.argv[3] if len(sys.argv) > 3 else None
la, ca = load(a_path, top)
lb, cb = load(b_path, top)
ra, rb = regions(la, ca), regions(lb, cb)
if la.dbu != lb.dbu:
    sys.exit(f"DBU differs: {la.dbu} vs {lb.dbu}; refusing to compare database units")
any_diff = False
for key in sorted(set(ra) | set(rb)):
    xa = ra.get(key, kdb.Region())
    xb = rb.get(key, kdb.Region())
    xor = xa ^ xb
    if xor.is_empty() and xa.area() == xb.area():
        continue
    any_diff = True
    d_area = (xb.area() - xa.area()) * la.dbu * la.dbu
    print(f"layer {key[0]}/{key[1]}: xor_polygons={xor.count()} area_delta_um2={d_area:+.6f} "
          f"only_in_A={xa - xb} only_in_B={xb - xa}")
print("IDENTICAL" if not any_diff else "DIFFERS")
