#!/usr/bin/env python3
"""news-image-20261203: Thursday 3 December 2026 world news in one image.

Stdlib only, no network. Draws a 1024x1024 broadsheet PNG to /output/entry.png.
Photos are real CC file photos (Wikimedia Commons) stored under assets/ as
small PNGs; they are decoded here with a tiny pure-Python PNG reader and
blitted into the frame. Everything else is drawn with a hand-made 5x7 font.
Deterministic: two runs write identical bytes.
"""
import os
import struct
import sys
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

PAPER = (247, 243, 232)
INK = (17, 17, 17)
RULE = (17, 17, 17)
MUTE = (90, 86, 76)
TAG_COLORS = {
    "CONFIRMED": (30, 122, 52),
    "OFFICIAL": (29, 78, 216),
    "REPORTED": (180, 83, 9),
    "CLAIM": (185, 28, 28),
}
WHITE = (255, 255, 255)
BAND = (232, 226, 210)


# ---------------------------------------------------------------- PNG decode
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(path):
    """Decode a non-interlaced 8-bit PNG (color type 2 RGB or 6 RGBA)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a png: " + path
    pos = 8
    idat = b""
    width = height = None
    ctype = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype4 = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype4 == b"IHDR":
            width, height, depth, ctype, _comp, _filt, inter = struct.unpack(
                ">IIBBBBB", chunk)
            assert depth == 8 and inter == 0, "unsupported png"
            assert ctype in (2, 6), "unsupported color type"
        elif ctype4 == b"IDAT":
            idat += chunk
        elif ctype4 == b"IEND":
            break
        pos += 12 + length
    raw = zlib.decompress(idat)
    ch = 3 if ctype == 2 else 4
    stride = width * ch
    out = bytearray(width * height * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 255
        for x in range(width):
            o = (y * width + x) * 3
            s = x * ch
            out[o] = line[s]
            out[o + 1] = line[s + 1]
            out[o + 2] = line[s + 2]
        prev = line
    return width, height, bytes(out)


def write_png(path, width, height, rgb):
    """Encode RGB bytes as a PNG (color type 2, filter 0 rows)."""
    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        return c + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits. Uppercase only; lowercase maps to uppercase.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}

CHAR_W = 6  # 5 px glyph + 1 px gap, at scale 1


def text_w(s, scale=1):
    return len(s) * CHAR_W * scale - scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                o = base + (xx - x0) * 3
                self.px[o] = color[0]
                self.px[o + 1] = color[1]
                self.px[o + 2] = color[2]

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def text(self, x, y, s, color=INK, scale=1):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += CHAR_W * scale
                continue
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += CHAR_W * scale
        return cx

    def text_center(self, cx, y, s, color=INK, scale=1):
        self.text(cx - text_w(s, scale) // 2, y, s, color, scale)

    def blit(self, x, y, w, h, rgb):
        for yy in range(h):
            dst = ((y + yy) * self.w + x) * 3
            src = yy * w * 3
            self.px[dst:dst + w * 3] = rgb[src:src + w * 3]


def wrap(text, max_w, scale=1):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            cand = (line + " " + word).strip()
            if text_w(cand, scale) <= max_w or not line:
                line = cand
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- stories
# (region, headline, tag) — tag: CONFIRMED / OFFICIAL / REPORTED / CLAIM.
# Every story happened or was first reported on Thu 3 Dec 2026.
# REPORTED means first reported today; the event may be late 2 Dec.
STORIES = [
    ("E ASIA", "KIM ENDS BEIJING VISIT AFTER FIRST STATE TRIP TO CHINA IN 15 YEARS", "REPORTED"),
    ("E ASIA", "XI PLEDGES STRONGER ECONOMIC AND DIPLOMATIC TIES WITH N KOREA", "OFFICIAL"),
    ("E ASIA", "CHINA GIVES EX SICHUAN VICE GOVERNOR DEATH WITH REPRIEVE", "REPORTED"),
    ("E ASIA", "PENTAGON CONFIRMS CHINA TESTED A SPACE WEAPON AMID ARMS RACE FEARS", "REPORTED"),
    ("E ASIA", "DUTCH PM CALLS US PLAN TO CURB ASML CHIP EXPORTS EXTREMELY UNWISE", "REPORTED"),
    ("E ASIA", "US HOUSE TO VOTE NEXT WEEK ON BANNING CHINESE CARS THROUGH 2042", "REPORTED"),
    ("E ASIA", "TAIPEI PROSECUTORS RAID OFFICES IN BRIBERY PROBE, 4 SUMMONED", "CONFIRMED"),
    ("E ASIA", "NVIDIA'S TOP SERVERS REACHED CHINESE FIRMS, 3 LINKED TO HUANG LE", "REPORTED"),
    ("S ASIA", "LOK SABHA PASSES DELIMITATION BILL, 363 VOTES, 850 SEATS, 33% WOMEN", "REPORTED"),
    ("S ASIA", "RAJYA SABHA ADJOURNED TILL 11 AM AS DELIMITATION DEBATE CONTINUES", "CONFIRMED"),
    ("S ASIA", "TWO MORE AAP MLAS QUIT AND SWITCH TO BJP AHEAD OF 2027 PUNJAB POLLS", "REPORTED"),
    ("S ASIA", "BJP MLA'S SON ACCUSED OF SHOOTING RTI ACTIVIST DEAD AT WEDDING", "REPORTED"),
    ("S ASIA", "TATA SONS APPROVES RS 11,500 CRORE INFUSION FOR AIR INDIA", "REPORTED"),
    ("S ASIA", "PAKISTAN PM MEETS PUTIN IN MOSCOW ON STRONGER COOPERATION", "CONFIRMED"),
    ("W EUROPE", "UK PARLIAMENT BANS SMART GLASSES OVER PRIVACY CONCERNS", "REPORTED"),
    ("W EUROPE", "UK SUMMONS CHINESE AMBASSADOR OVER STUN BATON THREAT CLAIM", "OFFICIAL"),
    ("W EUROPE", "POVERTY IN FRANCE HITS 20 YEAR HIGH BEFORE PRESIDENTIAL VOTE", "REPORTED"),
    ("W EUROPE", "FRANCE EXPELS TWO RUSSIANS WHO FLEW DRONE OVER LES INVALIDES", "CONFIRMED"),
    ("W EUROPE", "PROXIMUS EMAIL OUTAGE HITS 400,000 USERS IN BELGIUM", "CONFIRMED"),
    ("EU", "FRANCE AND GERMANY PRESS EU TO LOCK IN 2027 BUDGET BEFORE YEAR END", "OFFICIAL"),
    ("EU", "EU SPACE SECURITY EXERCISE STRA-X ENDS AFTER 3 DAY SATELLITE DRILL", "CONFIRMED"),
    ("E EUROPE", "ESTONIA CLOSES BORDER WITH RUSSIA INDEFINITELY OVER SABOTAGE FEARS", "REPORTED"),
    ("E EUROPE", "RUSSIAN STRIKE ON KYIV DAMAGES BRITISH AMBASSADOR'S RESIDENCE", "REPORTED"),
    ("E EUROPE", "UKRAINE HITS TWO S-400 AIR DEFENCE SYSTEMS INSIDE RUSSIA", "REPORTED"),
    ("E EUROPE", "UKRAINE RETAKES 875 KM AND 37 PLACES, KYIV SAYS", "CLAIM"),
    ("E EUROPE", "RUBIO WARNS UKRAINE WAR COULD ESCALATE AS US WEIGHS NEXT STEPS", "OFFICIAL"),
    ("E EUROPE", "ROMANIA'S DIPLOMAT ELECTED TO LEAD NEXT ICC ASSEMBLY", "CONFIRMED"),
    ("E EUROPE", "DEADLY RUSSIAN STRIKES HIT UKRAINE AS FIFTH WAR WINTER OPENS", "REPORTED"),
    ("MIDEAST", "TRUMP CLEARS SYRIA TO RECEIVE US MILITARY ASSISTANCE", "OFFICIAL"),
    ("MIDEAST", "EISENKOT CLOSE TO FORMING NEW COALITION AS ISRAEL'S PM", "REPORTED"),
    ("MIDEAST", "SETTLERS ATTACK TWO CHURCHES IN THE OCCUPIED WEST BANK", "REPORTED"),
    ("MIDEAST", "IDF OPENS WEST BANK OPERATION AFTER SETTLERS ATTACK CHURCHES", "REPORTED"),
    ("MIDEAST", "LEBANON EXTRADITES EX ASSAD ADVISER TO FRANCE OVER SARIN ATTACKS", "REPORTED"),
    ("MIDEAST", "BOARD OF PEACE HANDS GAZA DEMANDS TO ISRAEL AFTER ISF ENTRY", "REPORTED"),
    ("MIDEAST", "ISRAEL HOLDS FIRST SUCCESSFUL ARROW 4 INTERCEPTOR TEST FLIGHT", "REPORTED"),
    ("MIDEAST", "BRENT TOPS $96 AS HORMUZ SHIPPING FEARS LIFT OIL", "REPORTED"),
    ("USA", "TRUMP URGES CONGRESS TO PASS $1.5TN DEFENCE BUDGET", "OFFICIAL"),
    ("USA", "SUPREME COURT WEIGHS STATE BANS ON ASSAULT RIFLES", "REPORTED"),
    ("USA", "US AIR TRAFFIC SYSTEM IS FAILING, SECRETARY TELLS SENATE", "OFFICIAL"),
    ("USA", "EPSTEIN FILES BILL HEADS TO TRUMP'S DESK AFTER SENATE PASSAGE", "REPORTED"),
    ("USA", "SCHUMER WINS SENATE LEADERSHIP VOTE AS MAJORITY LEADER", "CONFIRMED"),
    ("USA", "LA FACES FLASH FLOOD WARNINGS AS WINTER STORM NEARS", "REPORTED"),
    ("CANADA", "GOVERNMENT NETWORKS HIT IN SUSPECTED AI ENABLED CYBERATTACK", "REPORTED"),
    ("AFRICA", "BOAT CAPSIZES OFF MAURITANIA, 50 DEAD, DOZENS MISSING", "REPORTED"),
    ("AFRICA", "SENEGAL ASKS TIKTOK TO PULL MIGRANT BOAT CLIPS", "REPORTED"),
    ("AFRICA", "3,000 DISPLACED IN 24 HOURS IN SUDAN'S BLUE NILE, IOM SAYS", "REPORTED"),
    ("GLOBAL", "UN FINDS GROUNDS ISRAEL MAY HAVE COMMITTED WAR CRIMES IN LEBANON", "OFFICIAL"),
    ("GLOBAL", "UNESCO LISTS LITHUANIA AND UKRAINE CHRISTMAS EVE RITES AS HERITAGE", "CONFIRMED"),
]

LEADS = [
    ("photo1.png", "KIM ENDS BEIJING VISIT",
     "FIRST STATE VISIT TO CHINA IN 15 YEARS",
     "FILE PHOTO: BEIJING SKYLINE, CC BY 2.0, F. ANZOLA"),
    ("photo2.png", "INDIA VOTES 850 SEATS",
     "LOK SABHA PASSES BILL 363-166",
     "FILE PHOTO: PARLIAMENT HOUSE DELHI, CC BY-SA 4.0"),
    ("photo3.png", "STORM BEARS DOWN ON LA",
     "FLASH FLOOD WARNINGS AS WINTER STORM NEARS",
     "FILE PHOTO: LIGHTNING STORM OVER OCEAN, CC BY-SA 4.0"),
]

NUMBERS = [
    ("363", "VOTES IN LOK SABHA"),
    ("850", "SEATS IN NEW HOUSE"),
    ("$1.5TN", "US DEFENCE ASK"),
    ("$96", "BRENT PER BARREL"),
    ("50", "DEAD OFF MAURITANIA"),
    ("400,000", "PROXIMUS USERS OUT"),
]

REGIONS = [("E ASIA", 8), ("S ASIA", 6), ("W EUROPE", 5), ("EU", 2),
           ("E EUROPE", 7), ("MIDEAST", 8), ("USA", 6), ("CANADA", 1),
           ("AFRICA", 3), ("GLOBAL", 2)]

TIMELINE = [
    ("00:14", "MOSCOW: PUTIN MEETS PAKISTAN PM"),
    ("00:55", "PARIS: FRANCE EXPELS TWO RUSSIANS"),
    ("05:30", "NEW DELHI: RAJYA SABHA ADJOURNS"),
    ("14:00", "GENEVA: CHESS GAME 8 BEGINS"),
]


def draw_tag(cv, x_right, y, tag):
    w = text_w(tag, 1) + 8
    x = x_right - w
    cv.rect(x, y - 1, w, 9, TAG_COLORS[tag])
    cv.text(x + 4, y, tag, WHITE, 1)
    return x


def draw_story(cv, x, y, num, region, headline, tag):
    cv.text(x, y, "%02d %s" % (num, region), INK, 1)
    draw_tag(cv, x + 320, y, tag)
    lines = wrap(headline, 320, 1)[:2]
    for i, ln in enumerate(lines):
        cv.text(x, y + 9 + i * 9, ln, INK, 1)


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    cv = Canvas(W, H, PAPER)
    cv.rect(0, 0, W, H, PAPER)
    cv.rect(0, 0, W, 4, INK)
    cv.rect(0, H - 4, W, 4, INK)

    # masthead
    cv.text_center(W // 2, 14, "THE WORLD IN ONE DAY", INK, 3)
    cv.text_center(W // 2, 42, "THURSDAY 3 DECEMBER 2026", INK, 2)
    cv.text_center(W // 2, 68, "48 STORIES - 10 REGIONS - EVERY STORY DATED",
                   MUTE, 1)
    cv.hline(16, 88, 992, RULE, 2)

    # big number strip
    cv.rect(16, 94, 992, 42, BAND)
    cell = 992 // 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = 16 + i * cell
        if i:
            cv.vline(cx, 94, 42, MUTE, 1)
        cv.text_center(cx + cell // 2, 100, num, INK, 2)
        cv.text_center(cx + cell // 2, 120, label, MUTE, 1)
    cv.hline(16, 136, 992, RULE, 1)

    # leads: 3 big featured photos
    for i, (photo, head, sub, credit) in enumerate(LEADS):
        x = 16 + i * 340
        w, h, rgb = read_png(os.path.join(base, "assets", photo))
        cv.blit(x, 142, w, h, rgb)
        cv.text(x, 322, head, INK, 1)
        cv.text(x, 331, sub, MUTE, 1)
        cv.text(x, 340, credit, MUTE, 1)
    cv.hline(16, 352, 992, RULE, 1)

    # region count strip
    parts = ["%s %d" % r for r in REGIONS]
    cv.text_center(W // 2, 358, " - ".join(parts) + " = 48", INK, 1)
    cv.hline(16, 372, 992, RULE, 1)

    # story columns, 16 per column
    col_x = [16, 352, 688]
    for idx, (region, headline, tag) in enumerate(STORIES):
        col = idx // 16
        row = idx % 16
        draw_story(cv, col_x[col], 380 + row * 30, idx + 1, region,
                   headline, tag)

    # UTC timeline
    ty = 866
    cv.text(16, ty, "UTC TIMELINE", INK, 1)
    cv.text(16, ty + 10, TIMELINE[0][0] + " " + TIMELINE[0][1] + "    " +
            TIMELINE[1][0] + " " + TIMELINE[1][1], INK, 1)
    cv.text(16, ty + 19, TIMELINE[2][0] + " " + TIMELINE[2][1] + "    " +
            TIMELINE[3][0] + " " + TIMELINE[3][1], INK, 1)
    cv.hline(16, 890, 992, RULE, 1)

    # date check box
    cv.rect(16, 896, 992, 62, BAND)
    cv.text(24, 902, "DATE CHECK 3 DEC 2026", INK, 1)
    for i, ln in enumerate(wrap(
            "EVERY STORY ABOVE HAPPENED OR WAS FIRST REPORTED ON 3 DEC. "
            "REPORTED MEANS FIRST REPORTED TODAY; THE EVENT MAY BE LATE "
            "2 DEC.", 976, 1)):
        cv.text(24, 913 + i * 9, ln, INK, 1)
    for i, ln in enumerate(wrap(
            "LEFT OUT: BUFFETT DIED 1 DEC - IND V NZ TEST DRAWN 1 DEC - "
            "CHESS GAME 7 PLAYED 2 DEC - CHAMPIONS LEAGUE MATCHDAY 5 "
            "PLAYED 25 NOV - YEN BROKE 160 ON 2 DEC - GERMANY SPACE PLAN "
            "REPORTED 2 DEC - NVIDIA ON CAPITOL HILL 2 DEC.", 976, 1)):
        cv.text(24, 931 + i * 9, ln, INK, 1)

    # legend + sources
    cv.text(16, 966, "CONFIRMED = EVENT VERIFIED TODAY - OFFICIAL = "
            "GOVERNMENT OR UN STATEMENT - REPORTED = FIRST REPORTED "
            "TODAY - CLAIM = ONE SIDE ONLY, UNVERIFIED", INK, 1)
    cv.text(16, 978, "SOURCES: REUTERS, ANI, BBC, CHESS.COM, FIDE, AFP "
            "VIA WIRES. PHOTOS: WIKIMEDIA COMMONS FILE PHOTOS, NOT FROM "
            "3 DEC.", MUTE, 1)
    cv.text(16, 990, "THE WORLD IN ONE DAY - THURSDAY 3 DECEMBER 2026 - "
            "48 STORIES, 10 REGIONS", MUTE, 1)

    os.makedirs("/output", exist_ok=True)
    size = write_png(OUT, W, H, bytes(cv.px))
    print("wrote %s %d bytes" % (OUT, size))
    assert size <= 1048576, "over 1 MiB"


if __name__ == "__main__":
    main()
