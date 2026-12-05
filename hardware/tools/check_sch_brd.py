"""Consistency check for an EAGLE/Fusion .sch + .brd pair.

Resolves every schematic pinref to pads through the library connects and
compares the result with the board's contactrefs; also compares parts
(package/value) and the <classes> block. Supply symbols (no package) are
skipped. Prints differences; exit code 1 if any.

    python hardware/tools/check_sch_brd.py "hardware/boards/<name>"   (no extension)
"""
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict


def sch_nets(root):
    connects, packages = {}, {}
    for lib in root.iter("library"):
        ln = lib.get("name")
        for ds in lib.iter("deviceset"):
            for dev in ds.iter("device"):
                key = (ln, ds.get("name"), dev.get("name") or "")
                packages[key] = dev.get("package")
                m = {}
                for c in dev.iter("connect"):
                    m[(c.get("gate"), c.get("pin"))] = c.get("pad").split()
                connects[key] = m
    parts = {}
    for p in root.iter("part"):
        key = (p.get("library"), p.get("deviceset"), p.get("device") or "")
        parts[p.get("name")] = (key, p.get("value"))
    nets = defaultdict(set)
    for net in root.iter("net"):
        for pr in net.iter("pinref"):
            key, _ = parts[pr.get("part")]
            if not packages.get(key):
                continue
            for pad in connects[key][(pr.get("gate"), pr.get("pin"))]:
                nets[net.get("name")].add((pr.get("part"), pad))
    pk = {n: (packages.get(k), v) for n, (k, v) in parts.items() if packages.get(k)}
    return nets, pk


def brd_nets(root):
    nets = defaultdict(set)
    for sig in root.iter("signal"):
        for c in sig.iter("contactref"):
            nets[sig.get("name")].add((c.get("element"), c.get("pad")))
    els = {e.get("name"): (e.get("package"), e.get("value")) for e in root.iter("element")}
    return nets, els


def main(stem):
    s = ET.parse(stem + ".sch").getroot()
    b = ET.parse(stem + ".brd").getroot()
    sn, sp = sch_nets(s)
    bn, bp = brd_nets(b)
    problems = []
    for name in sorted(set(sp) | set(bp)):
        a, c = sp.get(name), bp.get(name)
        if a is None or c is None:
            if a is not None:  # board-only parts (logos, labels) are normal
                problems.append(f"part {name}: in sch, missing on brd")
            continue
        # a schematic part without value= shows its device name; compare
        # values only when the schematic states one
        if a[0] != c[0] or (a[1] is not None and a[1] != c[1]):
            problems.append(f"part {name}: sch {a} vs brd {c}")
    # compare by pad set, ignoring net names that only differ on unconnected stubs
    s_by_pad = {pad: n for n, pads in sn.items() for pad in pads}
    b_by_pad = {pad: n for n, pads in bn.items() for pad in pads}
    for pad in sorted(set(s_by_pad) | set(b_by_pad)):
        if s_by_pad.get(pad) != b_by_pad.get(pad):
            problems.append(f"pad {pad}: sch net {s_by_pad.get(pad)} vs brd signal {b_by_pad.get(pad)}")
    sc = ET.tostring(s.find(".//classes")).decode()
    bc = ET.tostring(b.find(".//classes")).decode()
    if sc != bc:
        problems.append("classes block differs between sch and brd")
    for p in problems:
        print(p)
    print(f"{len(problems)} difference(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
