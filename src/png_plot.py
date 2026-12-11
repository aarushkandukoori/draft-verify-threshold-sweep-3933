"""Tiny pure-Python PNG plotter, used only when matplotlib is not installed.

Part of a toy illustration on synthetic data. Draws grayscale line plots with
a 5x7 bitmap font and writes a PNG using only zlib and struct, so the demo
always produces results/figure.png.
"""

import struct
import zlib

# 5x7 glyphs: 7 rows, each row two hex digits, bit 0x10 is the left column.
FONT = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E",
    "D": "1E11111111111E", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E",
    "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
    "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211",
    "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "1111111111 0A04".replace(" ", ""), "W": "1111111515150A",
    "X": "11110A040A1111", "Y": "11110A04040404", "Z": "1F01020408101F",
    "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010204081F",
    "3": "1F02040201110E", "4": "02060A121F0202", "5": "1F101E0101110E",
    "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E",
    "9": "0E11110F01020C", ".": "00000000000C0C", "-": "0000001F000000",
    "(": "02040808080402", ")": "08040202020408", "/": "00010204081000",
    ":": "000C0C000C0C00", "=": "00001F001F0000", ",": "00000000000C04",
    " ": "00000000000000",
}

# Line dash pattern and marker kind per series (black and white friendly).
STYLES = [(None, "filled"), ((10, 6), "hollow"), ((3, 4), "cross")]


def text_width(s, scale=1):
    """Pixel width of a string in the bitmap font."""
    return (len(s) * 6 - 1) * scale


class Canvas:
    """8-bit grayscale canvas, 255 is white and 0 is black."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(b"\xff" * (w * h))

    def dot(self, x, y, v=0, r=0):
        """Fill a square of half-size r centred on (x, y)."""
        x, y = int(round(x)), int(round(y))
        for yy in range(y - r, y + r + 1):
            if 0 <= yy < self.h:
                for xx in range(x - r, x + r + 1):
                    if 0 <= xx < self.w:
                        self.px[yy * self.w + xx] = v

    def line(self, x0, y0, x1, y1, v=0, r=0, dash=None, phase=0):
        """Draw a (possibly dashed) line. Returns the dash phase to continue."""
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            if dash is None or (phase + i) % (dash[0] + dash[1]) < dash[0]:
                t = i / n
                self.dot(x0 + t * (x1 - x0), y0 + t * (y1 - y0), v, r)
        return phase + n

    def text(self, x, y, s, scale=1, v=0, vertical=False):
        """Draw text. Horizontal text starts at top-left (x, y). Vertical text
        reads bottom to top starting at (x, y)."""
        x, y = int(round(x)), int(round(y))
        for k, ch in enumerate(s.upper()):
            rows = FONT.get(ch)
            if rows is None:
                continue
            for r in range(7):
                bits = int(rows[2 * r:2 * r + 2], 16)
                for c in range(5):
                    if not bits & (0x10 >> c):
                        continue
                    gx = k * 6 + c
                    for dy in range(scale):
                        for dx in range(scale):
                            if vertical:
                                px, py = x + r * scale + dx, y - gx * scale - dy
                            else:
                                px, py = x + gx * scale + dx, y + r * scale + dy
                            if 0 <= px < self.w and 0 <= py < self.h:
                                self.px[py * self.w + px] = v

    def save(self, path, dpi=120):
        """Write the canvas as a grayscale PNG."""
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)  # filter type: none
            raw += self.px[y * self.w:(y + 1) * self.w]

        def chunk(tag, data):
            body = tag + data
            crc = zlib.crc32(body) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + body + struct.pack(">I", crc)

        ppm = int(round(dpi / 0.0254))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 0, 0, 0, 0))
               + chunk(b"pHYs", struct.pack(">IIB", ppm, ppm, 1))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)


def _marker(cv, x, y, kind):
    """Draw a filled square, hollow square or cross marker."""
    if kind == "filled":
        cv.dot(x, y, 0, 3)
    elif kind == "hollow":
        cv.dot(x, y, 0, 3)
        cv.dot(x, y, 255, 1)
    else:
        cv.line(x - 4, y - 4, x + 4, y + 4, 0, 1)
        cv.line(x - 4, y + 4, x + 4, y - 4, 0, 1)


def _panel(cv, box, panel, legend):
    """Draw one panel (axes, ticks, series, labels, optional legend)."""
    bx0, by0, bx1, by1 = box
    xa, xb = panel["xlim"]
    ya, yb = panel["ylim"]

    def sx(x):
        return bx0 + (x - xa) / (xb - xa) * (bx1 - bx0)

    def sy(y):
        return by1 - (y - ya) / (yb - ya) * (by1 - by0)

    for x0, y0, x1, y1 in [(bx0, by0, bx1, by0), (bx1, by0, bx1, by1),
                           (bx1, by1, bx0, by1), (bx0, by1, bx0, by0)]:
        cv.line(x0, y0, x1, y1)
    for i in range(6):
        xv = xa + i * (xb - xa) / 5.0
        px = sx(xv)
        cv.line(px, by1, px, by1 + 5)
        lab = "%.1f" % xv
        cv.text(px - text_width(lab) / 2, by1 + 9, lab)
        yv = ya + i * (yb - ya) / 5.0
        py = sy(yv)
        cv.line(bx0 - 5, py, bx0, py)
        lab = "%.2f" % yv
        cv.text(bx0 - 8 - text_width(lab), py - 3, lab)
    if panel.get("hline") is not None:
        py = sy(panel["hline"])
        cv.line(bx0, py, bx1, py, 150, 0, (6, 4))
    for (_, xs, ys), (dash, kind) in zip(panel["series"], STYLES):
        pts = [(sx(x), sy(y)) for x, y in zip(xs, ys)]
        phase = 0
        for p, q in zip(pts, pts[1:]):
            phase = cv.line(p[0], p[1], q[0], q[1], 0, 1, dash, phase)
        for px, py in pts:
            _marker(cv, px, py, kind)
    mid_x = (bx0 + bx1) / 2
    cv.text(mid_x - text_width(panel["title"]) / 2, by0 - 14, panel["title"])
    cv.text(mid_x - text_width(panel["xlabel"]) / 2, by1 + 24, panel["xlabel"])
    cv.text(bx0 - 52, (by0 + by1) / 2 + text_width(panel["ylabel"]) / 2,
            panel["ylabel"], vertical=True)
    if legend:
        top = by1 - 16 * len(panel["series"]) - 4
        for k, ((label, _, _), (dash, kind)) in enumerate(zip(panel["series"], STYLES)):
            y = top + 16 * k + 4
            cv.line(bx0 + 10, y, bx0 + 40, y, 0, 1, dash)
            _marker(cv, bx0 + 25, y, kind)
            cv.text(bx0 + 48, y - 3, label)


def draw(panels, title, path, width=900, height=600):
    """Draw two side-by-side panels with a title and save as PNG."""
    cv = Canvas(width, height)
    cv.text(width / 2 - text_width(title, 2) / 2, 14, title, 2)
    boxes = [(95, 60, 430, 515), (560, 60, 890, 515)]
    for k, (box, panel) in enumerate(zip(boxes, panels)):
        _panel(cv, box, panel, legend=(k == 0))
    cv.save(path)
