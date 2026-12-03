"""Apply rev A review fixes to gardennode.kicad_pcb (text edits, then KiCad refills zones).
usage: python3 review_fixes.py in.kicad_pcb out.kicad_pcb

1. Antenna keep-out widened from 1.5 mm to 14 mm on the left of the module (both layers);
   the two GND stitching vias that fall inside the new area are removed.
2. U1 (BQ24074) exposed pad: 3 thermal vias instead of 1; paste windows moved off the vias.
3. Pin-1 marker added next to U4 (ESP32-C6 module).
4. GND stitching vias that sat under silkscreen legends removed.
"""
import re, sys, uuid

src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
log = []
uid = lambda: str(uuid.uuid4())

def sub1(pat, rep, text, what):
    new, n = re.subn(pat, rep, text, count=1, flags=re.S)
    assert n == 1, f'{what}: pattern not found'
    log.append(what)
    return new

# ---------------------------------------------------------------- 1. antenna keep-out
KX0, KY_EXT = 107.0, 55.0   # J8 courtyard ends at x=106.4; C6/C7 and EN/GND vias start at y=55.27
s = sub1(r'\(xy 119\.5 49\.5\)\s*\(xy 150\.5 49\.5\)\s*\(xy 150\.5 56\.2\)\s*\(xy 119\.5 56\.2\)',
         f'(xy {KX0} 49.5) (xy 150.5 49.5) (xy 150.5 56.2) (xy 119.5 56.2) (xy 119.5 {KY_EXT}) (xy {KX0} {KY_EXT})',
         s, f'antenna keep-out: left edge moved from x=119.5 to x={KX0} mm (F.Cu and B.Cu)')
for x, y in [(117.95, 51.95), (111.95, 51.95)]:
    s = sub1(rf'\n  \(via \(at {x} {y}\) \(size 0\.6\) \(drill 0\.3\) \(layers "F\.Cu" "B\.Cu"\) \(net 1\) \(tstamp [0-9a-f-]+\)\)',
             '', s, f'removed GND stitching via at ({x}, {y}) inside new keep-out')

# ---------------------------------------------------------------- 2. U1 thermal vias + paste
s = sub1(r'\n  \(via \(at 77 63\) \(size 0\.6\) \(drill 0\.3\) \(layers "F\.Cu" "B\.Cu"\) \(net 1\) \(tstamp [0-9a-f-]+\)\)',
         ''.join(f'\n  (via (at {x} {y}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1) (tstamp {uid()}))'
                 for x, y in [(77, 63), (76.5, 62.5), (77.5, 62.5)]),
         s, 'U1: thermal vias 1 -> 3 (0.6/0.3 mm); the VBAT trace under the lower half of the pad on B.Cu blocks a 4th')

# U1 footprint block: replace its 4 corner paste windows (they would sit on the new vias)
start = s.index('(footprint "VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm"')
end = s.index('\n  (footprint', start + 10)
blk = s[start:end]
assert '(at 77 63)' in blk
paste_re = r'\n    \(pad "" smd roundrect \(at -?0\.4 -?0\.4\) \(size 0\.64 0\.64\) \(layers "F\.Paste"\) \(roundrect_rratio 0\.25\) \(tstamp [0-9a-f-]+\)\)'
assert len(re.findall(paste_re, blk)) == 4
blk = re.sub(paste_re, '', blk)
windows = [(0, 0.5, 1.2, 0.5), (0, -0.55, 0.4, 0.4), (0.6, 0, 0.35, 0.3), (-0.6, 0, 0.35, 0.3)]
new_pads = ''.join(f'\n    (pad "" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Paste") (tstamp {uid()}))' for x, y, w, h in windows)
i = blk.index('\n    (pad "17"')
i = blk.index('\n', blk.index('(tstamp', i))           # end of the pad-17 line
blk = blk[:i] + new_pads + blk[i:]
s = s[:start] + blk + s[end:]
log.append('U1: exposed-pad paste changed to 4 windows clear of the via drills (0.97 mm2, ~38 % of the pad)')

# ---------------------------------------------------------------- 3. U4 pin-1 marker
# U4 pad 1 is at (121.25, 56.94); module outline silk is at x=121
dot = f'\n  (gr_circle (center 119.7 56.94) (end 119.95 56.94) (stroke (width 0.25) (type solid)) (fill solid) (layer "F.SilkS") (tstamp {uid()}))'
i = s.index('\n  (gr_line')
s = s[:i] + dot + s[i:]
log.append('U4: pin-1 dot added at (119.7, 56.94)')

# ---------------------------------------------------------------- 4. stitching vias printed over by silkscreen
# GND stitching vias (no tracks) that sit under legend text/outlines; the pour has ~300 others
for x, y in [(111.95, 129.949999), (57.95, 87.95), (69.95, 57.95), (57.95, 111.95), (99.95, 123.95), (111.95, 123.95),
             (69.95, 129.949999), (117.95, 123.95), (63.95, 129.949999), (135.95, 129.949999), (81.95, 129.949999),
             (123.95, 129.949999), (123.95, 123.95), (57.95, 123.95), (75.95, 129.949999)]:
    s = sub1(rf'\n  \(via \(at {re.escape(str(x))} {re.escape(str(y))}\) \(size 0\.6\) \(drill 0\.3\) \(layers "F\.Cu" "B\.Cu"\) \(net 1\) \(tstamp [0-9a-f-]+\)\)',
             '', s, f'removed GND stitching via under silkscreen at ({x}, {y})')

open(dst, 'w').write(s)
print('\n'.join(log))
