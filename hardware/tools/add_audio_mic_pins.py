"""T-Rex Talker 3.1: grow the AUDIO header from 2x3 to 2x5 for a PDM microphone.

Edits both board pairs in hardware/boards/ (schematic and board together):

  AssistiveBaseFruit JamCompatible.{sch,brd}        (base, has the RP2350)
  DaughterBoardBaseAssistiveBaseFruit Jam.{sch,brd} (daughterboard)

The AUDIO header (MA03-2) sits at the same spot on both boards and passes
line-out, MICDET, NEOPIX and the speaker through. It becomes MA05-2_AUDIO:
pads 1-6 keep their exact positions and numbers, so no existing wiring
moves. Four new pads add one column outside each end:

          line-out end                           speaker end
    col x: -5.08     -2.54   0       +2.54      +5.08
    row -1.27: 7 MIC_DATA  1 OUTL  3 OUTR   5 SPKP   9 SPARE_IO
    row +1.27: 8 MIC_CLK   2 MICDET 4 NEOPIX 6 SPKN  10 (no connect)

Base-board sources (free RP2350 GPIOs, PIO can run PDM on any pin):
    MIC_CLK  = GPIO4 (board.D4)   net "D4/MIC_CLK"
    MIC_DATA = GPIO5 (board.D5)   net "D5/MIC_DATA"
    SPARE_IO = GPIO3 (board.D3)   net "D3/SPARE_IO"

Copper is NOT routed. Airwires are written so Fusion shows the new
connections. Known clearance conflicts to reroute by hand are listed in
hardware/v3.1_audio_header.md.

Run from the repo root:  python hardware/tools/add_audio_mic_pins.py
It refuses to run twice (checks for MA05-2_AUDIO).
"""
import math
import re
import sys
from pathlib import Path

BOARDS = Path(__file__).resolve().parents[1] / "boards"
BASE = "AssistiveBaseFruit JamCompatible"
DAUGHTER = "DaughterBoardBaseAssistiveBaseFruit Jam"

LIB = "trex_v31"
PKG = "MA05-2_AUDIO"
P = 2.54

# pad -> (x, y) in package coordinates; 1-6 identical to con-lstb MA03-2
PADS = {
    "1": (-P, -P / 2), "3": (0, -P / 2), "5": (P, -P / 2),
    "2": (-P, P / 2), "4": (0, P / 2), "6": (P, P / 2),
    "7": (-2 * P, -P / 2), "8": (-2 * P, P / 2),
    "9": (2 * P, -P / 2), "10": (2 * P, P / 2),
}
# symbol pins: odd on the right (x=+7.62), even on the left, like MA03-2;
# pins 1-6 keep their MA03-2 positions so existing net wires stay attached.
SYM_PINS = {
    "1": (7.62, -2.54), "3": (7.62, 0), "5": (7.62, 2.54),
    "2": (-7.62, -2.54), "4": (-7.62, 0), "6": (-7.62, 2.54),
    "7": (7.62, -5.08), "8": (-7.62, -5.08),
    "9": (7.62, 5.08), "10": (-7.62, 5.08),
}
# net per new pin, per board. Pin 10 is left unconnected on purpose.
NEW_NETS = {"7": "D5/MIC_DATA", "8": "D4/MIC_CLK", "9": "D3/SPARE_IO"}
BASE_RENAME = {"D5": "D5/MIC_DATA", "D4": "D4/MIC_CLK", "D3": "D3/SPARE_IO"}


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def package_xml():
    out = [f'<package name="{PKG}">',
           "<description>2x5 pin header, 2.54 mm. Pads 1-6 match MA03-2; "
           "7/8 outside the line-out end, 9/10 outside the speaker end.</description>"]
    # silkscreen outline: 5 columns, chamfered like con-lstb
    for i in range(5):
        cx = (i - 2) * P
        l, r = cx - 1.27, cx + 1.27
        out.append(f'<wire x1="{f(l + 0.635)}" y1="2.54" x2="{f(r - 0.635)}" y2="2.54" width="0.1524" layer="21"/>')
        out.append(f'<wire x1="{f(l + 0.635)}" y1="-2.54" x2="{f(r - 0.635)}" y2="-2.54" width="0.1524" layer="21"/>')
        out.append(f'<wire x1="{f(r - 0.635)}" y1="2.54" x2="{f(r)}" y2="1.905" width="0.1524" layer="21"/>')
        out.append(f'<wire x1="{f(r - 0.635)}" y1="-2.54" x2="{f(r)}" y2="-1.905" width="0.1524" layer="21"/>')
        out.append(f'<wire x1="{f(l)}" y1="1.905" x2="{f(l + 0.635)}" y2="2.54" width="0.1524" layer="21"/>')
        out.append(f'<wire x1="{f(l)}" y1="-1.905" x2="{f(l + 0.635)}" y2="-2.54" width="0.1524" layer="21"/>')
    out.append('<wire x1="-6.35" y1="1.905" x2="-6.35" y2="-1.905" width="0.1524" layer="21"/>')
    out.append('<wire x1="6.35" y1="1.905" x2="6.35" y2="-1.905" width="0.1524" layer="21"/>')
    for name in ("1", "3", "5", "7", "9", "2", "4", "6", "8", "10"):
        x, y = PADS[name]
        shape = "" if name == "1" else ' shape="octagon"'
        out.append(f'<pad name="{name}" x="{f(x)}" y="{f(y)}" drill="1.016"{shape}/>')
    out.append('<text x="-0.635" y="-4.191" size="1.27" layer="21" ratio="10">1</text>')
    out.append('<text x="-6.985" y="-4.191" size="1.27" layer="21" ratio="10">7</text>')
    out.append('<text x="6.604" y="0.635" size="1.27" layer="21" ratio="10">10</text>')
    out.append('<text x="-6.35" y="2.921" size="1.27" layer="25" ratio="10">&gt;NAME</text>')
    out.append('<text x="-1.27" y="-4.191" size="1.27" layer="27" ratio="10">&gt;VALUE</text>')
    for name, (x, y) in PADS.items():
        out.append(f'<rectangle x1="{f(x - 0.254)}" y1="{f(y - 0.254)}" x2="{f(x + 0.254)}" '
                   f'y2="{f(y + 0.254)}" layer="51"/>')
    out.append("</package>")
    return "\n".join(out)


def symbol_xml():
    out = [f'<symbol name="{PKG}">',
           '<wire x1="3.81" y1="-7.62" x2="-3.81" y2="-7.62" width="0.4064" layer="94"/>',
           '<wire x1="-3.81" y1="7.62" x2="-3.81" y2="-7.62" width="0.4064" layer="94"/>',
           '<wire x1="3.81" y1="-7.62" x2="3.81" y2="7.62" width="0.4064" layer="94"/>',
           '<wire x1="-3.81" y1="7.62" x2="3.81" y2="7.62" width="0.4064" layer="94"/>']
    for y in (-5.08, -2.54, 0, 2.54, 5.08):
        out.append(f'<wire x1="1.27" y1="{f(y)}" x2="2.54" y2="{f(y)}" width="0.6096" layer="94"/>')
        out.append(f'<wire x1="-2.54" y1="{f(y)}" x2="-1.27" y2="{f(y)}" width="0.6096" layer="94"/>')
    out.append('<text x="-3.81" y="-10.16" size="1.778" layer="96">&gt;VALUE</text>')
    out.append('<text x="-3.81" y="8.382" size="1.778" layer="95">&gt;NAME</text>')
    for name in ("1", "3", "5", "7", "9", "2", "4", "6", "8", "10"):
        x, y = SYM_PINS[name]
        r = ' rot="R180"' if x > 0 else ""
        out.append(f'<pin name="{name}" x="{f(x)}" y="{f(y)}" visible="pad" length="middle" '
                   f'direction="pas" swaplevel="1"{r}/>')
    out.append("</symbol>")
    return "\n".join(out)


def deviceset_xml():
    connects = "\n".join(f'<connect gate="1" pin="{n}" pad="{n}"/>'
                         for n in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10"))
    return (f'<deviceset name="{PKG}" prefix="SV" uservalue="yes">\n'
            "<description>AUDIO header, 2x5. MA03-2 plus mic/spare columns (T-Rex Talker 3.1).</description>\n"
            f'<gates>\n<gate name="1" symbol="{PKG}" x="0" y="0"/>\n</gates>\n'
            f'<devices>\n<device name="" package="{PKG}">\n<connects>\n{connects}\n</connects>\n'
            '<technologies>\n<technology name=""/>\n</technologies>\n</device>\n</devices>\n</deviceset>')


def add_library(s, sch):
    body = (f'<library name="{LIB}">\n<description>T-Rex Talker 3.1 local parts</description>\n'
            f"<packages>\n{package_xml()}\n</packages>\n")
    if sch:
        body += f"<symbols>\n{symbol_xml()}\n</symbols>\n<devicesets>\n{deviceset_xml()}\n</devicesets>\n"
    body += "</library>\n"
    i = s.index("</libraries>")
    return s[:i] + body + s[i:]


def write(path, s):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(s)


def sub1(pattern, repl, s, flags=0):
    new, n = re.subn(pattern, repl, s, count=1, flags=flags)
    if n != 1:
        sys.exit(f"pattern not found: {pattern[:80]}")
    return new


# ---------------------------------------------------------------- schematic
def edit_sch(path, rename):
    s = path.read_text(encoding="utf-8")
    if PKG in s:
        sys.exit(f"{path.name}: already converted")
    s = add_library(s, sch=True)
    s = sub1(r'<part name="AUDIO" library="con-lstb"[^>]*/>',
             f'<part name="AUDIO" library="{LIB}" deviceset="{PKG}" device="" value="MA05-2"/>', s)
    for old, new in rename.items():
        s, n = re.subn(rf'<net name="{re.escape(old)}"', f'<net name="{new}"', s)
        if n == 0:
            sys.exit(f"{path.name}: net {old} not found")

    # sheet holding the AUDIO instance
    sheets = list(re.finditer(r"<sheet>.*?</sheet>", s, re.S))
    sheet = next(m for m in sheets if 'instance part="AUDIO"' in m.group(0))
    sh = sheet.group(0)
    inst = re.search(r'<instance part="AUDIO" gate="1" x="([-\d.]+)" y="([-\d.]+)"[^>]*rot="R180"', sh)
    if not inst:
        sys.exit(f"{path.name}: AUDIO instance is not at R180 as expected")
    ix, iy = float(inst.group(1)), float(inst.group(2))
    for pin, net in NEW_NETS.items():
        px, py = SYM_PINS[pin]
        x, y = ix - px, iy - py              # R180
        dx = -10.16 if px > 0 else 10.16     # stub leaves the box outward
        lx = x + dx
        align = "" if dx < 0 else ' align="bottom-right"'
        seg = (f'<segment>\n<pinref part="AUDIO" gate="1" pin="{pin}"/>\n'
               f'<wire x1="{f(x)}" y1="{f(y)}" x2="{f(lx)}" y2="{f(y)}" width="0.1524" layer="91"/>\n'
               f'<label x="{f(lx)}" y="{f(y)}" size="1.27" layer="95"{align}/>\n</segment>\n')
        m = re.search(rf'<net name="{re.escape(net)}"[^>]*>\n', sh)
        if m:
            sh = sh[:m.end()] + seg + sh[m.end():]
        else:
            i = sh.index("</nets>")
            sh = sh[:i] + f'<net name="{net}" class="0">\n{seg}</net>\n' + sh[i:]
    s = s[:sheet.start()] + sh + s[sheet.end():]
    write(path, s)


# -------------------------------------------------------------------- board
def element_pad_xy(s, elem, pad):
    """World position of an element pad (handles R/MR rotation)."""
    e = re.search(rf'<element name="{re.escape(elem)}" library="([^"]+)"[^>]*package="([^"]+)"'
                  rf'[^>]*x="([-\d.]+)" y="([-\d.]+)"([^>]*)>', s)
    lib, pkg, ex, ey, rest = e.group(1), e.group(2), float(e.group(3)), float(e.group(4)), e.group(5)
    rm = re.search(r'rot="(M?)R([-\d.]+)"', rest)
    mir, ang = (rm.group(1) == "M", float(rm.group(2))) if rm else (False, 0.0)
    libm = re.search(rf'<library name="{re.escape(lib)}".*?</library>', s, re.S).group(0)
    pk = re.search(rf'<package name="{re.escape(pkg)}".*?</package>', libm, re.S).group(0)
    pm = re.search(rf'<(pad|smd) name="{re.escape(pad)}" x="([-\d.]+)" y="([-\d.]+)"', pk)
    x, y = float(pm.group(2)), float(pm.group(3))
    if mir:
        x = -x
    c, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return ex + x * c - y * si, ey + x * si + y * c, pm.group(1)


def edit_brd(path, rename, source_elem):
    s = path.read_text(encoding="utf-8")
    if PKG in s:
        sys.exit(f"{path.name}: already converted")
    s = add_library(s, sch=False)
    s = sub1(r'<element name="AUDIO" library="con-lstb"[^>]*package="MA03-2"[^>]*?'
             r'value="ma03-2"( base_value="ma03-2")?',
             f'<element name="AUDIO" library="{LIB}" package="{PKG}" value="MA05-2"', s)
    for old, new in rename.items():
        s = sub1(rf'<signal name="{re.escape(old)}"', f'<signal name="{new}"', s)
    ax, ay = map(float, re.search(r'<element name="AUDIO"[^>]*x="([-\d.]+)" y="([-\d.]+)"', s).groups())
    for pin, net in NEW_NETS.items():
        px, py = PADS[pin]
        x, y = ax + px, ay + py
        cref = f'<contactref element="AUDIO" pad="{pin}"/>\n'
        m = re.search(rf'<signal name="{re.escape(net)}"[^>]*>\n', s)
        if m:
            add = cref
            if source_elem:
                src = re.search(rf'<contactref element="{source_elem}" pad="([^"]+)"/>',
                                s[m.end():s.index("</signal>", m.end())])
                sx, sy, kind = element_pad_xy(s, source_elem, src.group(1))
                ext = "1-16"  # header pad is through-hole
                add += (f'<wire x1="{f(sx)}" y1="{f(sy)}" x2="{f(x)}" y2="{f(y)}" width="0" '
                        f'layer="19" extent="{ext}"/>\n')
            s = s[:m.end()] + add + s[m.end():]
        else:
            i = s.index("</signals>")
            s = s[:i] + f'<signal name="{net}">\n{cref}</signal>\n' + s[i:]
    write(path, s)


def main():
    edit_sch(BOARDS / f"{BASE}.sch", BASE_RENAME)
    edit_brd(BOARDS / f"{BASE}.brd", BASE_RENAME, source_elem="X4")
    edit_sch(BOARDS / f"{DAUGHTER}.sch", {})
    edit_brd(BOARDS / f"{DAUGHTER}.brd", {}, source_elem=None)
    print("done")


if __name__ == "__main__":
    main()
