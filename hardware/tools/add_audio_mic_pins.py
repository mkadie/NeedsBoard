"""T-Rex Talker 3.1: add PDM microphone + spare pins.

Run from the repo root on the pre-mic boards (commit 80d964e):

    python hardware/tools/add_audio_mic_pins.py

Edits both board pairs in hardware/boards/ (schematic and board together):

  AssistiveBaseFruit JamCompatible.{sch,brd}        (base, has the RP2350)
  DaughterBoardBaseAssistiveBaseFruit Jam.{sch,brd} (daughterboard)

1. AUDIO header, both boards: 2x3 MA03-2 -> 2x5 MA05-2_AUDIO with normal
   numbering. Pads 1-6 stay where they are; 7/8 and 9/10 continue past
   5/6 (speaker end), so the gap to the base socket on the left is kept.

       x:    66.929  69.469  72.009  74.549  77.089
       y 8.255:  1 OUTL  3 OUTR  5 SPK+  7 MIC_CLK   9 SPARE_IO
       y 10.795: 2 MICDET 4 NEOPIX 6 SPK- 8 MIC_DATA 10 NC

2. U$5 expansion connector, daughterboard: 1x17 -> 1x20 (MA20).
   18 MIC_CLK, 19 MIC_DATA, 20 SPARE_IO, continuing past pin 17 (SPEAK-).
   Pin 20 lands at x=90.17, past the old right edge (85.725).

3. Daughterboard outline: everything right of x=70 moves right by
   OUTLINE_SHIFT so the longer U$5 fits.

Base-board sources (free RP2350 GPIOs; PDM runs on PIO, any pin works):
    MIC_CLK = GPIO4 (board.D4), MIC_DATA = GPIO5 (board.D5),
    SPARE_IO = GPIO3 (board.D3).

Copper is not routed. Airwires are written so Fusion shows every new
connection. See hardware/v3.1_audio_header.md for what needs rerouting.
"""
import math
import re
import sys
from pathlib import Path

BOARDS = Path(__file__).resolve().parents[1] / "boards"
BASE = "AssistiveBaseFruit JamCompatible"
DAUGHTER = "DaughterBoardBaseAssistiveBaseFruit Jam"

LIB = "trex_v31"
AUD = "MA05-2_AUDIO"
EXP = "MA20"
P = 2.54
OUTLINE_SHIFT = 6.985   # 92.71 mm right edge; U$5 body ends at 91.44

MIC_CLK, MIC_DATA, SPARE = "D4/MIC_CLK", "D5/MIC_DATA", "D3/SPARE_IO"
AUDIO_NEW = {"7": MIC_CLK, "8": MIC_DATA, "9": SPARE}      # 10 left NC
U5_NEW = {"18": MIC_CLK, "19": MIC_DATA, "20": SPARE}
BASE_RENAME = {"D4": MIC_CLK, "D5": MIC_DATA, "D3": SPARE}

# AUDIO pads: column k (0..4) at x=-2.54+k*2.54; odd pins y=-1.27, even +1.27
AUD_PADS = {str(2 * k + 1 + r): (-P + k * P, (-P / 2, P / 2)[r]) for k in range(5) for r in (0, 1)}
# AUDIO symbol: odd pins on the right, even on the left, y = (k-1)*2.54
AUD_PINS = {str(2 * k + 1 + r): ((7.62, -7.62)[r], (k - 1) * P) for k in range(5) for r in (0, 1)}


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def write(path, s):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(s)


def sub1(pattern, repl, s):
    new, n = re.subn(pattern, repl, s, count=1)
    if n != 1:
        sys.exit(f"pattern not found: {pattern[:90]}")
    return new


def silk_box(x0, y0, x1, y1):
    return "\n".join(
        f'<wire x1="{f(a)}" y1="{f(b)}" x2="{f(c)}" y2="{f(d)}" width="0.1524" layer="21"/>'
        for a, b, c, d in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)))


# ------------------------------------------------------------ library parts
def aud_package():
    out = [f'<package name="{AUD}">',
           "<description>2x5 header, 2.54 mm. Pads 1-6 match MA03-2; 7-10 continue past 5/6.</description>",
           silk_box(-3.81, -2.54, 8.89, 2.54)]
    for n in map(str, range(1, 11)):
        x, y = AUD_PADS[n]
        shape = "" if n == "1" else ' shape="octagon"'
        out.append(f'<pad name="{n}" x="{f(x)}" y="{f(y)}" drill="1.016"{shape}/>')
        out.append(f'<rectangle x1="{f(x - .254)}" y1="{f(y - .254)}" x2="{f(x + .254)}" y2="{f(y + .254)}" layer="51"/>')
    out += ['<text x="-3.175" y="-4.191" size="1.27" layer="21" ratio="10">1</text>',
            '<text x="9.144" y="0.635" size="1.27" layer="21" ratio="10">10</text>',
            '<text x="-3.81" y="2.921" size="1.27" layer="25" ratio="10">&gt;NAME</text>',
            '<text x="1.27" y="-4.191" size="1.27" layer="27" ratio="10">&gt;VALUE</text>',
            "</package>"]
    return "\n".join(out)


def aud_symbol():
    out = [f'<symbol name="{AUD}">',
           '<wire x1="-3.81" y1="-5.08" x2="3.81" y2="-5.08" width="0.4064" layer="94"/>',
           '<wire x1="3.81" y1="-5.08" x2="3.81" y2="10.16" width="0.4064" layer="94"/>',
           '<wire x1="3.81" y1="10.16" x2="-3.81" y2="10.16" width="0.4064" layer="94"/>',
           '<wire x1="-3.81" y1="10.16" x2="-3.81" y2="-5.08" width="0.4064" layer="94"/>']
    for k in range(5):
        y = (k - 1) * P
        out.append(f'<wire x1="1.27" y1="{f(y)}" x2="2.54" y2="{f(y)}" width="0.6096" layer="94"/>')
        out.append(f'<wire x1="-2.54" y1="{f(y)}" x2="-1.27" y2="{f(y)}" width="0.6096" layer="94"/>')
    out += ['<text x="-3.81" y="-7.62" size="1.778" layer="96">&gt;VALUE</text>',
            '<text x="-3.81" y="10.922" size="1.778" layer="95">&gt;NAME</text>']
    for n in map(str, range(1, 11)):
        x, y = AUD_PINS[n]
        r = ' rot="R180"' if x > 0 else ""
        out.append(f'<pin name="{n}" x="{f(x)}" y="{f(y)}" visible="pad" length="middle" direction="pas" swaplevel="1"{r}/>')
    out.append("</symbol>")
    return "\n".join(out)


def exp_package():
    out = [f'<package name="{EXP}">',
           "<description>1x20 header, 2.54 mm. Pads 1-17 match SSIRacing MA17.</description>",
           silk_box(0, 0, 20 * P, P)]
    for i in range(1, 21):
        x = 1.27 + (i - 1) * P
        out.append(f'<pad name="{i}" x="{f(x)}" y="1.27" drill="1.016" shape="octagon"/>')
        out.append(f'<rectangle x1="{f(x - .254)}" y1="1.016" x2="{f(x + .254)}" y2="1.524" layer="51"/>')
    out += ['<text x="0.762" y="-1.651" size="1.27" layer="21" ratio="10">1</text>',
            '<text x="50.673" y="4.064" size="1.27" layer="21" ratio="10" rot="R180">20</text>',
            '<text x="0" y="2.921" size="1.27" layer="25" ratio="10">&gt;NAME</text>',
            '<text x="5.08" y="-1.651" size="1.27" layer="27" ratio="10">&gt;VALUE</text>',
            "</package>"]
    return "\n".join(out)


def exp_symbol():
    bottom = -19 * P - P
    out = [f'<symbol name="{EXP}">',
           f'<wire x1="3.81" y1="2.54" x2="7.62" y2="2.54" width="0.4064" layer="94"/>',
           f'<wire x1="7.62" y1="2.54" x2="7.62" y2="{f(bottom)}" width="0.4064" layer="94"/>',
           f'<wire x1="7.62" y1="{f(bottom)}" x2="3.81" y2="{f(bottom)}" width="0.4064" layer="94"/>',
           f'<wire x1="3.81" y1="{f(bottom)}" x2="3.81" y2="2.54" width="0.4064" layer="94"/>',
           '<text x="11.43" y="5.08" size="1.778" layer="96" rot="R180">&gt;VALUE</text>',
           f'<text x="11.43" y="{f(bottom - .762)}" size="1.778" layer="95" rot="R180">&gt;NAME</text>',
           '<text x="1.778" y="0.762" size="1.27" layer="94">1</text>']
    for i in range(1, 21):
        y = -(i - 1) * P
        out.append(f'<wire x1="5.08" y1="{f(y)}" x2="6.35" y2="{f(y)}" width="0.6096" layer="94"/>')
        out.append(f'<pin name="{i}" x="0" y="{f(y)}" visible="pad" length="middle" direction="pas" swaplevel="1"/>')
    out.append("</symbol>")
    return "\n".join(out)


def deviceset(name, gate, pins, desc):
    connects = "\n".join(f'<connect gate="{gate}" pin="{n}" pad="{n}"/>' for n in pins)
    return (f'<deviceset name="{name}" uservalue="yes">\n<description>{desc}</description>\n'
            f'<gates>\n<gate name="{gate}" symbol="{name}" x="0" y="0"/>\n</gates>\n'
            f'<devices>\n<device name="" package="{name}">\n<connects>\n{connects}\n</connects>\n'
            '<technologies>\n<technology name=""/>\n</technologies>\n</device>\n</devices>\n</deviceset>')


def add_library(s, sch, with_exp):
    pk = [aud_package()] + ([exp_package()] if with_exp else [])
    body = f'<library name="{LIB}">\n<description>T-Rex Talker 3.1 local parts</description>\n<packages>\n' \
           + "\n".join(pk) + "\n</packages>\n"
    if sch:
        sy = [aud_symbol()] + ([exp_symbol()] if with_exp else [])
        ds = [deviceset(AUD, "1", map(str, range(1, 11)), "AUDIO header 2x5 (T-Rex Talker 3.1)")]
        if with_exp:
            ds.append(deviceset(EXP, "G$1", map(str, range(1, 21)), "Expansion header 1x20 (T-Rex Talker 3.1)"))
        body += "<symbols>\n" + "\n".join(sy) + "\n</symbols>\n<devicesets>\n" + "\n".join(ds) + "\n</devicesets>\n"
    body += "</library>\n"
    i = s.index("</libraries>")
    return s[:i] + body + s[i:]


# ---------------------------------------------------------------- schematic
def add_segments(s, part, gate, pin_xy, nets):
    """Add a pinref + stub + label segment for each new pin.

    pin_xy(pin) -> (x, y, dx): sheet position of the pin and stub direction.
    """
    sheets = list(re.finditer(r"<sheet>.*?</sheet>", s, re.S))
    sheet = next(m for m in sheets if f'<instance part="{part}"' in m.group(0))
    sh = sheet.group(0)
    for pin, net in nets.items():
        x, y, dx = pin_xy(sh, pin)
        lx = x + dx
        align = "" if dx < 0 else ' align="bottom-right"'
        seg = (f'<segment>\n<pinref part="{part}" gate="{gate}" pin="{pin}"/>\n'
               f'<wire x1="{f(x)}" y1="{f(y)}" x2="{f(lx)}" y2="{f(y)}" width="0.1524" layer="91"/>\n'
               f'<label x="{f(x + dx * 0.75)}" y="{f(y)}" size="1.27" layer="95"{align}/>\n</segment>\n')
        m = re.search(rf'<net name="{re.escape(net)}"[^>]*>\n', sh)
        if m:
            sh = sh[:m.end()] + seg + sh[m.end():]
        else:
            i = sh.index("</nets>")
            sh = sh[:i] + f'<net name="{net}" class="0">\n{seg}</net>\n' + sh[i:]
    return s[:sheet.start()] + sh + s[sheet.end():]


def audio_pin_xy(sh, pin):
    m = re.search(r'<instance part="AUDIO" gate="1" x="([-\d.]+)" y="([-\d.]+)"[^>]*rot="R180"', sh)
    if not m:
        sys.exit("AUDIO instance is not at R180 as expected")
    ix, iy = float(m.group(1)), float(m.group(2))
    px, py = AUD_PINS[pin]
    return ix - px, iy - py, (-10.16 if px > 0 else 10.16)   # R180


def u5_pin_xy(sh, pin):
    m = re.search(r'<instance part="U\$5" gate="G\$1" x="([-\d.]+)" y="([-\d.]+)"', sh)
    ix, iy = float(m.group(1)), float(m.group(2))
    return ix, iy - (int(pin) - 1) * P, -30.48       # same stub as pins 1-17


def edit_sch(path, rename, daughter):
    s = path.read_text(encoding="utf-8")
    if LIB in s:
        sys.exit(f"{path.name}: already converted (start from commit 80d964e)")
    s = add_library(s, sch=True, with_exp=daughter)
    s = sub1(r'<part name="AUDIO" library="con-lstb"[^>]*/>',
             f'<part name="AUDIO" library="{LIB}" deviceset="{AUD}" device="" value="MA05-2"/>', s)
    for old, new in rename.items():
        s, n = re.subn(rf'<net name="{re.escape(old)}"', f'<net name="{new}"', s)
        if n == 0:
            sys.exit(f"{path.name}: net {old} not found")
    s = add_segments(s, "AUDIO", "1", audio_pin_xy, AUDIO_NEW)
    if daughter:
        s = sub1(r'<part name="U\$5" library="SSIRacing"[^>]*/>',
                 f'<part name="U$5" library="{LIB}" deviceset="{EXP}" device="" value="MA20-1"/>', s)
        s = add_segments(s, "U$5", "G$1", u5_pin_xy, U5_NEW)
        # NAME label sat where pin 18 now is; move it below pin 20
        m = re.search(r'(<instance part="U\$5" gate="G\$1" x="[-\d.]+" y=")([-\d.]+)"', s)
        iy = float(m.group(2))
        s, n = re.subn(
            r'(<instance part="U\$5"[^>]*>\n(?:<attribute[^>]*>\n)*?<attribute name="NAME" x="[-\d.]+" y=")[-\d.]+"',
            lambda mm: mm.group(1) + f'{f(iy - 19 * P - 3.3)}"', s, count=1)
        if n != 1:
            sys.exit("U$5 NAME attribute not found")
    write(path, s)


# -------------------------------------------------------------------- board
def element_pad_xy(s, elem, pad):
    e = re.search(rf'<element name="{re.escape(elem)}" library="([^"]+)"[^>]*package="([^"]+)"'
                  rf'[^>]*x="([-\d.]+)" y="([-\d.]+)"([^>]*)>', s)
    lib, pkg, ex, ey, rest = e.group(1), e.group(2), float(e.group(3)), float(e.group(4)), e.group(5)
    rm = re.search(r'rot="(M?)R([-\d.]+)"', rest)
    mir, ang = (rm.group(1) == "M", float(rm.group(2))) if rm else (False, 0.0)
    libm = re.search(rf'<library name="{re.escape(lib)}".*?</library>', s, re.S).group(0)
    pk = re.search(rf'<package name="{re.escape(pkg)}".*?</package>', libm, re.S).group(0)
    pm = re.search(rf'<(?:pad|smd) name="{re.escape(pad)}" x="([-\d.]+)" y="([-\d.]+)"', pk)
    x, y = float(pm.group(1)), float(pm.group(2))
    if mir:
        x = -x
    c, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return ex + x * c - y * si, ey + x * si + y * c


def contacts(s, sig):
    m = re.search(rf'<signal name="{re.escape(sig)}"[^>]*>.*?</signal>', s, re.S)
    return re.findall(r'<contactref element="([^"]+)" pad="([^"]+)"/>', m.group(0)) if m else []


def add_contact(s, sig, elem, pad):
    """Add elem.pad to signal sig with an airwire from the nearest existing pad."""
    x, y = element_pad_xy(s, elem, pad)
    near = [(math.hypot(px - x, py - y), px, py) for e, p in contacts(s, sig)
            for px, py in [element_pad_xy(s, e, p)]]
    add = f'<contactref element="{elem}" pad="{pad}"/>\n'
    if near:
        _, px, py = min(near)
        add += (f'<wire x1="{f(px)}" y1="{f(py)}" x2="{f(x)}" y2="{f(y)}" width="0" '
                f'layer="19" extent="1-16"/>\n')
    m = re.search(rf'<signal name="{re.escape(sig)}"[^>]*>\n', s)
    if m:
        return s[:m.end()] + add + s[m.end():]
    i = s.index("</signals>")
    return s[:i] + f'<signal name="{sig}">\n{add}</signal>\n' + s[i:]


def shift_outline(s, x_from, dx):
    """Move every board-outline (layer 20) coordinate right of x_from by dx."""
    def fix(m):
        w = m.group(0)
        for k in ("x1", "x2"):
            w = re.sub(rf'{k}="([-\d.]+)"',
                       lambda mm: f'{k}="{f(float(mm.group(1)) + dx) if float(mm.group(1)) > x_from else mm.group(1)}"', w)
        return w
    plain = re.search(r"<plain>.*?</plain>", s, re.S)
    p = re.sub(r'<wire [^>]*layer="20"[^>]*/>', fix, plain.group(0))
    return s[:plain.start()] + p + s[plain.end():]


def edit_brd(path, rename, daughter):
    s = path.read_text(encoding="utf-8")
    if LIB in s:
        sys.exit(f"{path.name}: already converted (start from commit 80d964e)")
    s = add_library(s, sch=False, with_exp=daughter)
    s = sub1(r'<element name="AUDIO" library="con-lstb"[^>]*package="MA03-2"[^>]*?'
             r'value="ma03-2"( base_value="ma03-2")?',
             f'<element name="AUDIO" library="{LIB}" package="{AUD}" value="MA05-2"', s)
    for old, new in rename.items():
        s = sub1(rf'<signal name="{re.escape(old)}"', f'<signal name="{new}"', s)
    for pad, net in AUDIO_NEW.items():
        s = add_contact(s, net, "AUDIO", pad)
    if daughter:
        s = sub1(r'<element name="U\$5" library="SSIRacing"[^>]*package="MA17" value="MA17-1"',
                 f'<element name="U$5" library="{LIB}" package="{EXP}" value="MA20-1"', s)
        for pad, net in U5_NEW.items():
            s = add_contact(s, net, "U$5", pad)
        s = shift_outline(s, 70.0, OUTLINE_SHIFT)
    write(path, s)


def main():
    edit_sch(BOARDS / f"{BASE}.sch", BASE_RENAME, daughter=False)
    edit_brd(BOARDS / f"{BASE}.brd", BASE_RENAME, daughter=False)
    edit_sch(BOARDS / f"{DAUGHTER}.sch", {}, daughter=True)
    edit_brd(BOARDS / f"{DAUGHTER}.brd", {}, daughter=True)
    print("done")


if __name__ == "__main__":
    main()
