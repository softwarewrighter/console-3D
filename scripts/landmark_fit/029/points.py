"""Named 3D landmarks on the IBM 029 (Blender coords, metres), from scripts/keypunch_scene.py
(design frame of bd673f759a23, reframed as the build does: SX, SZ, DESK_TOP). Group = first word; 'cab' (end cheeks and plinth) is the fixed
reference, 'pod' (keyboard pod) and 'desk' get fitted shifts and scales."""
XO, XI_L, XI_R = .5725, -.435-.027/.70, .478-.010/.70  # cheek outer x, inner x (left, right); batch 01 2026-12-28
KZ = .869+.014/.715; KY = -.045+(KZ-.869)*.4757/.8796  # band knee (batch 01)
TOP, YT, YR = 1.165, .12, .33             # top, top front edge y, rear y
MODEL = {
    'cab plinthFL': (-XO, -.057, .794), 'cab plinthFR': (XO, -.057, .794),
    'cab bandFL': (-XO, KY, KZ), 'cab bandFR': (XO, KY, KZ),
    'cab topFLo': (-XO, YT, TOP), 'cab topFLi': (XI_L, YT, TOP), 'cab topFRo': (XO, YT, TOP),
    'cab topRLo': (-XO, YR, TOP), 'cab topRRo': (XO, YR, TOP),
    # keyboard pod, x .075-.51: front foot, deck front, deck rear (switch panel foot), panel top, top rear
    'pod frontBL': (.075, -.40, .7825), 'pod frontBR': (.51, -.40, .7825),
    'pod deckRL': (.075, -.215, .834), 'pod deckRR': (.51, -.215, .834),
    'pod panelTL': (.075, -.185, .937), 'pod panelTR': (.51, -.185, .937),
    'pod topRL': (.075, -.13, .937), 'pod topRR': (.51, -.13, .937),
    # desk top corners (z .7825)
    'desk topFR': (.65, -.38, .7825), 'desk topBR': (.65, .38, .7825),
}

# keypunch_scene.py REFRAME: x*SX, y, desk z*DESK_TOP/.7825, machine z from the desk top *SZ.
SX, SZ, DESK_TOP = .70, .715, .7165
def _reframe(n, p):
    x, y, z = p
    return (x * SX, y, z * DESK_TOP / .7825 if n.startswith('desk') else DESK_TOP + SZ * (z - .7825))
MODEL = {n: _reframe(n, p) for n, p in MODEL.items()}
# keypunch_scene.py pod placement (after REFRAME): about (.2047, -.2275, desk top), scale
# (1.016, 1.05, .818), then 24 mm left and 16 mm back.
def _pod(p):
    c = (.2047, -.2275, DESK_TOP)
    return tuple(c[i] + (p[i] - c[i]) * k + d for i, (k, d) in enumerate(zip((1.016, 1.05, .727), (-.036, .016, 0))))
MODEL = {n: (_pod(p) if n.startswith('pod') else p) for n, p in MODEL.items()}
