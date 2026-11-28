from pathlib import Path
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
NAVY = (9, 18, 38)
PANEL = (16, 29, 54)
WHITE = (245, 247, 250)
MUTED = (170, 185, 207)

# Five columns by seven rows; only glyphs used by this poster are included.
FONT = {
'A': ('01110','10001','10001','11111','10001','10001','10001'),
'B': ('11110','10001','10001','11110','10001','10001','11110'),
'C': ('01111','10000','10000','10000','10000','10000','01111'),
'D': ('11110','10001','10001','10001','10001','10001','11110'),
'E': ('11111','10000','10000','11110','10000','10000','11111'),
'F': ('11111','10000','10000','11110','10000','10000','10000'),
'G': ('01111','10000','10000','10111','10001','10001','01111'),
'H': ('10001','10001','10001','11111','10001','10001','10001'),
'I': ('11111','00100','00100','00100','00100','00100','11111'),
'J': ('00111','00010','00010','00010','10010','10010','01100'),
'K': ('10001','10010','10100','11000','10100','10010','10001'),
'L': ('10000','10000','10000','10000','10000','10000','11111'),
'M': ('10001','11011','10101','10101','10001','10001','10001'),
'N': ('10001','11001','10101','10011','10001','10001','10001'),
'O': ('01110','10001','10001','10001','10001','10001','01110'),
'P': ('11110','10001','10001','11110','10000','10000','10000'),
'Q': ('01110','10001','10001','10001','10101','10010','01101'),
'R': ('11110','10001','10001','11110','10100','10010','10001'),
'S': ('01111','10000','10000','01110','00001','00001','11110'),
'T': ('11111','00100','00100','00100','00100','00100','00100'),
'U': ('10001','10001','10001','10001','10001','10001','01110'),
'V': ('10001','10001','10001','10001','10001','01010','00100'),
'W': ('10001','10001','10001','10101','10101','10101','01010'),
'X': ('10001','10001','01010','00100','01010','10001','10001'),
'Y': ('10001','10001','01010','00100','00100','00100','00100'),
'Z': ('11111','00001','00010','00100','01000','10000','11111'),
'0': ('01110','10001','10011','10101','11001','10001','01110'),
'1': ('00100','01100','00100','00100','00100','00100','01110'),
'2': ('01110','10001','00001','00010','00100','01000','11111'),
'3': ('11110','00001','00001','01110','00001','00001','11110'),
'4': ('00010','00110','01010','10010','11111','00010','00010'),
'5': ('11111','10000','10000','11110','00001','00001','11110'),
'6': ('01110','10000','10000','11110','10001','10001','01110'),
'7': ('11111','00001','00010','00100','01000','01000','01000'),
'8': ('01110','10001','10001','01110','10001','10001','01110'),
' ': ('00000',)*7,
'/': ('00001','00010','00010','00100','01000','01000','10000'),
'-': ('00000','00000','00000','11111','00000','00000','00000'),
',': ('00000','00100','00100','00000','00100','00100','00000'),
'.': ('00000','00000','00000','00000','00000','00100','00100'),
'$': ('00100','01111','10100','01110','00101','11110','00100'),
'+': ('00000','00100','00100','11111','00100','00100','00000'),
"'": ('00100','00100','00000','00000','00000','00000','00000'),
}

INK = (8, 15, 32)
PALE = (255, 248, 226)

pixels = bytearray(WIDTH * HEIGHT * 3)
for i in range(0, len(pixels), 3):
    pixels[i:i+3] = bytes(NAVY)

def rect(x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(WIDTH, x + w), min(HEIGHT, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        pos = (yy * WIDTH + x0) * 3
        pixels[pos:pos + len(row)] = row

def dot(x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        pos = (y * WIDTH + x) * 3
        pixels[pos:pos+3] = bytes(color)

def circle(cx, cy, radius, color, outline=None, thickness=4):
    outer, inner = radius * radius, max(0, radius-thickness) ** 2
    for yy in range(cy-radius, cy+radius+1):
        for xx in range(cx-radius, cx+radius+1):
            d = (xx-cx)**2 + (yy-cy)**2
            if d <= outer:
                if outline is not None and d >= inner:
                    dot(xx, yy, outline)
                elif color is not None:
                    dot(xx, yy, color)

def thick_line(x0, y0, x1, y1, color, width=4):
    dx, dy = abs(x1-x0), abs(y1-y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx-dy
    while True:
        rect(x0-width//2, y0-width//2, width, width, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2*err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy

def triangle(points, color):
    (x1,y1),(x2,y2),(x3,y3)=points
    lo, hi = min(y1,y2,y3), max(y1,y2,y3)
    def edge(a,b,y):
        if a[1] == b[1]:
            if y == a[1]:
                return min(a[0],b[0]), max(a[0],b[0])
            return None
        if y < min(a[1],b[1]) or y > max(a[1],b[1]):
            return None
        x = a[0] + (y-a[1])*(b[0]-a[0])/(b[1]-a[1])
        return x,x
    for y in range(lo,hi+1):
        hits=[]
        for a,b in (((x1,y1),(x2,y2)),((x2,y2),(x3,y3)),((x3,y3),(x1,y1))):
            h=edge(a,b,y)
            if h is not None: hits.extend(h)
        if hits:
            rect(int(min(hits)),y,int(max(hits))-int(min(hits))+1,1,color)

def draw_text(value, x, y, scale, color, bold=False):
    for char in value:
        glyph = FONT[char]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    px, py = x + gx*scale, y + gy*scale
                    rect(px, py, scale, scale, color)
                    if bold:
                        rect(px+scale, py, scale, scale, color)
                        rect(px, py+scale, scale, scale, color)
        x += (7 if bold else 6)*scale

def wrap(value, max_chars):
    words=value.split(' ')
    lines=[]
    line=''
    for word in words:
        candidate=word if not line else line+' '+word
        if len(candidate)>max_chars and line:
            lines.append(line)
            line=word
        else:
            line=candidate
    if line: lines.append(line)
    return lines

# Editorial masthead with strict grid lines and a restrained color system.
rect(48, 40, 8, 76, (48, 229, 194))
draw_text('THE WORLD TODAY - NOVEMBER 27, 2026', 78, 64, 3, WHITE, True)
rect(864, 42, 112, 8, (255, 207, 64))
rect(894, 59, 82, 8, (255, 93, 94))
rect(924, 76, 52, 8, (164, 113, 255))
rect(954, 93, 22, 8, (48, 229, 194))
rect(48, 143, 928, 3, (63, 86, 121))
draw_text('FIVE DISPATCHES / ONE CONNECTED WORLD', 48, 153, 1, (173, 193, 222))

stories = [
    ('EUROPE - HYBRID WAR WARNING', 'Thinktank warns of mass-casualty event amid rising Russian sabotage.', (38, 143, 255), (255, 214, 73)),
    ('MIDDLE EAST - NAVAL BLOCKADE', 'US enforces blockade on Iranian ports; Iran denies Kuwait drone strike.', (255, 75, 98), (255, 194, 72)),
    ('GLOBAL ECONOMY - TARIFFS SHAKE MARKETS', 'US tariff proposals on 14 economies spark global market swings.', (255, 145, 39), (255, 222, 82)),
    ('ASIA-PACIFIC - ASEAN UNITY CALL', "Singapore DPM urges Asean unity; Moody's upgrades Vietnam rating.", (159, 91, 255), (66, 221, 189)),
    ('UN AGENDA - END CHILD MARRIAGE', 'World marks first UN day to end child, early and forced marriage.', (31, 194, 157), (255, 104, 76)),
]
lefts=(48,528)
tops=(194,442,690)
card_w,card_h=448,222

def draw_card(index,story):
    headline,summary,accent,detail=story
    if index == 4:
        x,y,width=48,690,928
    else:
        x,y,width=lefts[index%2],tops[index//2],card_w
    rect(x+6,y+7,width,card_h,INK)
    rect(x,y,width,card_h,PANEL)
    rect(x,y,width,4,accent)
    rect(x,y+4,4,card_h-4,accent)
    number='%02d' % (index+1)
    draw_text(number,x+23,y+22,4,accent,True)
    # Abstract bars add movement without illustrative or cartoon imagery.
    for k in range(4):
        rect(x+width-102+k*18,y+29,8,28 if k%2==0 else 16,detail)
    rect(x+width-102,y+66,79,2,(63,86,121))
    title_x=x+118
    max_headline=16 if width < 600 else 65
    for n,line in enumerate(wrap(headline,max_headline)):
        draw_text(line,title_x,y+26+n*24,2,WHITE,True)
    rect(x+24,y+107,width-48,1,(63,86,121))
    max_summary=57 if width < 600 else 112
    for n,line in enumerate(wrap(summary.upper().replace(';',','),max_summary)):
        draw_text(line,x+25,y+126+n*15,1,(194,207,226))
    rect(x+24,y+card_h-14,68+index*8,3,accent)

for i,story in enumerate(stories):
    draw_card(i,story)

rect(48, 934, 928, 3, (63,86,121))
draw_text('WORLD BRIEFING / NOVEMBER 27 2026', 48, 954, 2, WHITE, True)
rect(48, 990, 928, 6, (48,229,194))

# PNG: RGB, filter type 0 per row, fixed zlib compression level, no metadata chunks.
raw = bytearray()
stride = WIDTH * 3
for y in range(HEIGHT):
    raw.append(0)
    start = y * stride
    raw.extend(pixels[start:start + stride])
def chunk(kind, data):
    body = kind + data
    return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
png = bytearray(b'\x89PNG\r\n\x1a\n')
png.extend(chunk(b'IHDR', struct.pack('>IIBBBBB', WIDTH, HEIGHT, 8, 2, 0, 0, 0)))
png.extend(chunk(b'IDAT', zlib.compress(bytes(raw), 9)))
png.extend(chunk(b'IEND', b''))
output_dir = Path(os.environ.get('MAKEFUN_OUTPUT_DIR') or 'output')
output_dir.mkdir(parents=True, exist_ok=True)
(output_dir / 'entry.png').write_bytes(png)





