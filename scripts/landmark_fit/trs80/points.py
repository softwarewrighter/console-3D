"""Named 3D landmarks on the TRS-80 keyboard (Blender coords, metres), from scripts/trs80_scene.py
geometry of step 053 (bc0b6073b02c), the expansion interface of step 054, and the step-057
recess width, keypad, key bed and plateau rim.
Group = first word; 'case' and 'end' are the fixed reference."""
import math
f = -.3375; R = f + .205; W = .212; wl, wr = -.1905, .1941; wy0, wy1 = f + .0137, f + .1485
w0, pk, PZ, H = f + .010, f + .165, .077, .052
slope = (PZ - H) / (pk - w0)
def top(y): return max(H, H + (y - w0) * slope)
def deck(y): return .036 + (y - f) * math.tan(math.radians(10))
def row_y(r): return f + .122 - r * .0198
def key(col, row): y = row_y(row); return (col * .019, y, deck(y) + .018)
def pad(col, row): x, y, z = key(col, row); return (x - .005, y, z)  # keypad 5 mm left (step 057)
foot = pk + (PZ - H) * math.tan(math.radians(36))
# keypad bed and badge strip (on its black facet at the back of the recess)
px0, px1, py0, py1 = .1155, .1765, row_y(3.5) - .0115, row_y(.5) + .0115
yf, yb = f + .1375, wy1; fz0, fz1 = deck(yf) + .010, top(yb) - .0003
a = math.atan2(fz1 - fz0, yb - yf); bc = ((yf + yb) / 2, (fz0 + fz1) / 2); bh = .004
bT = (bc[0] + bh * math.cos(a), bc[1] + bh * math.sin(a)); bB = (bc[0] - bh * math.cos(a), bc[1] - bh * math.sin(a))
sp = key(0, 4.3)
EX, EF = .008, -.062
MODEL = {
 'case seamFL': (-W, f, .022), 'case seamFR': (W, f, .022), 'case seamBR': (W, R, .022), 'case seamBL': (-W, R, .022),
 'case topBR': (W, R - .002, H - .001), 'case topBL': (-W, R - .002, H - .001),
 'peak L': (-.2115, pk, PZ), 'peak R': (.2115, pk, PZ), 'foot L': (-.2115, foot, H), 'foot R': (.2115, foot, H),
 # keyboard end outline: virtual corners of the body (top/bottom, front/rear) at the left end, and the wedge's front start
 'end FT': (-W, f, H), 'end FB': (-W, f, .002), 'end RT': (-W, R, H), 'end RB': (-W, R, .002), 'end start': (-.2115, w0, H),
 'recess FL': (wl, wy0, top(wy0)), 'recess FR': (wr, wy0, top(wy0)), 'recess BL': (wl, wy1, top(wy1)), 'recess BR': (wr, wy1, top(wy1)),
 'bed padFL': (px0, py0, deck(py0) + .0055), 'bed padFR': (px1, py0, deck(py0) + .0055),
 'bed padBL': (px0, py1, deck(py1) + .0055), 'bed padBR': (px1, py1, deck(py1) + .0055),
 'badge TL': (-.056, *bT), 'badge TR': (.054, *bT), 'badge BL': (-.056, *bB), 'badge BR': (.054, *bB),
 # raised black plateau round the key beds (step 057): its top outer edge, virtual front corners
 'rim FL': (-.183, f + .020, deck(f + .020) + .010), 'rim FR': (.184, f + .020, deck(f + .020) + .010),
 'keys 1': key(-8.25, 0), 'keys BREAK': key(3.75, 0), 'keys SHL': key(-8.2, 3), 'keys SHR': key(3.25, 3), 'keys ENT': key(3.05, 2),
 'keys spL': (-.1205, sp[1], sp[2] - .001), 'keys spR': (.0255, sp[1], sp[2] - .001),
 'pad 7': pad(6.95, .5), 'pad 9': pad(8.95, .5), 'pad 0': pad(6.95, 3.5), 'pad ENT': pad(8.95, 3.5),
 # expansion interface (step 054; world coords: the EI group sits at (.008, -.067), its front face at y -.062)
 'ei FTL': (EX - .212, EF + .004, .087), 'ei FTR': (EX + .212, EF + .003, .087), 'ei FBL': (EX - .212, EF, .013), 'ei FBR': (EX + .212, EF, .013),
 'ei ventL': (EX - .1445, EF + .0035, .0855), 'ei ventR': (EX + .0555, EF + .0035, .0855), 'ei hole': (EX - .073, EF, .041),
 'ei badgeTL': (EX + .118, EF - .001, .082), 'ei badgeTR': (EX + .172, EF - .001, .082), 'ei badgeBL': (EX + .118, EF - .001, .020), 'ei badgeBR': (EX + .172, EF - .001, .020),
 'ei slotTL': (EX - .203, EF, .060), 'ei slotTR': (EX - .106, EF, .060), 'ei slotBR': (EX - .106, EF, .023), 'ei slotBL': (EX - .203, EF, .023),
 'ei panelTL': (EX - .042, EF, .061), 'ei panelTR': (EX + .050, EF, .061), 'ei panelBR': (EX + .050, EF, .029), 'ei panelBL': (EX - .042, EF, .029),
}
