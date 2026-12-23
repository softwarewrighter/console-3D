"""Photo pixel positions of the model's landmarks (1400x1050 photos), read from gridded zoom crops."""
# Per view: image size and, if the app has one, its camera file; private photos are fitted from scratch.
VIEWS = {'chm': {'size': (1400, 1050), 'camera': 'spot/web/data/1130/chm-camera.json'},
         'chm-2022': {'size': (1400, 1050), 'camera': 'spot/web/data/1130/chm-2022-camera.json'},
         # private: references/private/ibm1130/front_eye_tnmoc_cp.jpg scaled to 2800 wide (work/landmark_fit/private/)
         'tnmoc-front': {'size': (2800, 1576), 'camera': None}}
# IBM A26-5914-3 p.8: 1131 is 58.25 x 29 x 46.5 in; CHM catalog 102692750 gives 45.75 in high.
TOP = (1.17, 0.02)  # height of the sign's top (m) and its uncertainty
OBS = {
 'chm': {'desk FL top': (20, 459), 'desk FR top': (1241, 809), 'kb BL': (222, 385), 'kb FL': (92, 461), 'kb BR': (517, 450),
         'blue TL': (452, 634), 'dsp FTL': (352, 95), 'dsp FTR': (757, 120), 'dsp FBL': (360, 181), 'dsp FBR': (755, 217),
         'dsp BTR': (790, 115), 'badge TL': (420, 72), 'badge TR': (555, 77),
         'prn FTL': (287, 247), 'prn FTR': (577, 297), 'prn FBL': (290, 375), 'prn FBR': (580, 407)},
 'chm-2022': {'desk FL top': (500, 905), 'desk FR top': (1106, 452), 'kb BL': (483, 623), 'kb FL': (595, 783),
         'blue TL': (945, 595), 'dsp FTL': (200, 242), 'dsp FTR': (680, 246), 'dsp FBL': (225, 357), 'dsp FBR': (680, 321),
         'dsp BTL': (170, 225), 'badge TL': (282, 211), 'badge TR': (482, 217),
         'prn FTL': (415, 447), 'prn FTR': (730, 390), 'prn FBL': (420, 560), 'prn FBR': (732, 500)},
 'tnmoc-front': {'desk FL top': (1085, 685), 'desk FR top': (2697, 685), 'desk FL low': (1085, 732), 'desk FR low': (2710, 740),
         'blue TL': (1839, 741), 'blue TR': (2710, 741), 'blue BL': (1839, 1359), 'caster FR floor': (2580, 1460),
         'kb FL': (1200, 677), 'kb FR': (1730, 677), 'kb BL': (1240, 635), 'kb BR': (1730, 635),
         'dsp FTL': (1220, 340), 'dsp FTR': (1825, 340), 'dsp FBL': (1220, 451), 'dsp FBR': (1825, 451),
         'badge TL': (1312, 317), 'badge TR': (1520, 317), 'prn FTL': (1262, 487), 'prn FTR': (1725, 487)},
}
