"""Photo pixels of the TRS-80 keyboard landmarks, read from grid.py crops (2-3x, original pixel labels)."""
VIEWS = {'binarysequence': {'size': (1400, 828), 'camera': 'spot/web/data/trs80/binarysequence-camera.json'},
         'jueden': {'size': (1400, 1042), 'camera': 'spot/web/data/trs80/jueden-camera.json'},
         # davejones: web photo kept in the session scratchpad (not in the app); fitted from scratch
         'davejones': {'size': (900, 785), 'camera': None},
         # private: references/private/trs80/commons-Radioshack_TRS80-IMG_7163.jpg (960x640)
         'img7163': {'size': (960, 640), 'camera': None},
         # references/licensed/trs80-rama.jpg (Rama & Musee Bolo, CC BY-SA 2.0 FR): keyboard left end in profile, EI front-left
         'rama': {'size': (2400, 1600), 'camera': None},
         'flominator': {'size': (1068, 941), 'camera': 'spot/web/data/trs80/flominator-camera.json'}}
OBS = {
 'binarysequence': {
     # step 057: raised plateau's top-edge front corners; recess FR re-marked on the silver edge's
     # virtual corner in binarysequence, jueden and img7163 (was marked inside the gutter)
     'rim FL': (137, 248), 'rim FR': (1024, 593),'case seamFL': (39, 322), 'case seamFR': (1060, 739), 'case seamBR': (1356, 412), 'case topBR': (1352, 397),
     'peak L': (318, 19), 'peak R': (1300, 353), 'foot R': (1319, 392),
     'recess FL': (102, 228), 'recess BL': (318, 50), 'recess BR': (1238, 358), 'recess FR': (1039, 626),
     'badge TL': (600, 152), 'badge BL': (598, 167), 'badge TR': (875, 235), 'badge BR': (871, 246),
     'keys 1': (345, 100), 'keys SHL': (243, 195), 'keys spL': (277, 258), 'keys spR': (632, 388), 'keys BREAK': (875, 280),
     'keys SHR': (755, 380), 'pad 7': (1005, 352), 'pad ENT': (1015, 515)},
 'jueden': {
     # step 057: raised plateau's top-edge front corners; recess FR re-marked on the silver edge's
     # virtual corner in binarysequence, jueden and img7163 (was marked inside the gutter)
     'rim FL': (431, 931), 'rim FR': (1333, 940),'recess FL': (404, 946), 'recess FR': (1365, 950), 'recess BL': (415, 803), 'recess BR': (1322, 810),
     'bed padFL': (1158, 930), 'bed padFR': (1312, 930),
     'keys 1': (530, 818), 'keys BREAK': (1055, 830), 'keys SHL': (520, 891), 'keys ENT': (1025, 873),
     'keys spL': (586, 897), 'keys spR': (958, 900), 'pad 7': (1175, 835), 'pad 9': (1275, 835),
     'pad 0': (1185, 897), 'pad ENT': (1285, 910),
     'badge TL': (760, 800), 'badge BL': (760, 812), 'badge TR': (1008, 800), 'badge BR': (1008, 812),
     'peak L': (400, 785), 'peak R': (1350, 787),
     'ei FTL': (485, 690), 'ei FTR': (1350, 690), 'ei ventL': (622, 715), 'ei ventR': (1033, 715),
     'ei badgeTL': (1148, 718), 'ei badgeTR': (1255, 718)},
 'davejones': {
     # step 057: raised plateau's top-edge front corners; recess FR re-marked on the silver edge's
     # virtual corner in binarysequence, jueden and img7163 (was marked inside the gutter)
     'rim FL': (78, 652), 'rim FR': (816, 654),'recess FL': (80, 660), 'recess BL': (82, 522), 'recess FR': (845, 662), 'recess BR': (835, 522),
     'case seamFL': (15, 731), 'case seamFR': (885, 731),
     'keys 1': (145, 535), 'keys BREAK': (590, 535), 'keys SHL': (128, 610), 'keys ENT': (565, 587),
     'keys spL': (202, 632), 'keys spR': (500, 630), 'pad 7': (695, 547), 'pad 9': (772, 547),
     'pad 0': (705, 615), 'pad ENT': (780, 615),
     'bed padFL': (677, 635), 'bed padFR': (800, 635), 'bed padBL': (677, 540), 'bed padBR': (800, 540),
     'badge TL': (343, 522), 'badge TR': (553, 522), 'badge BL': (343, 533), 'badge BR': (553, 533),
     'peak L': (62, 512), 'peak R': (840, 512)},
 'img7163': {
     # step 057: raised plateau's top-edge front corners; recess FR re-marked on the silver edge's
     # virtual corner in binarysequence, jueden and img7163 (was marked inside the gutter)
     'rim FR': (662, 480),'case seamFL': (53, 283), 'recess FL': (98, 240), 'recess BL': (256, 116), 'peak L': (260, 96),
     'keys 1': (275, 145), 'keys SHL': (202, 197), 'badge TL': (437, 190), 'badge BL': (437, 200),
     'badge TR': (612, 250), 'badge BR': (607, 260), 'keys BREAK': (607, 280), 'keys ENT': (530, 320),
     'recess BR': (825, 340), 'recess FR': (682, 501), 'pad 7': (685, 325), 'pad 9': (747, 350),
     'pad 0': (605, 387), 'pad ENT': (665, 415), 'case seamFR': (660, 580), 'case seamBR': (937, 395),
     'peak R': (880, 340), 'case topBR': (937, 360)},
 'rama': {'case seamFL': (1442, 1508), 'case seamBL': (967, 1337), 'case seamFR': (2183, 1195),
     'end FT': (1442, 1437), 'end FB': (1440, 1567), 'end RT': (969, 1256), 'end RB': (969, 1404), 'end start': (1415, 1428),
     'peak L': (1083, 1221), 'foot L': (1048, 1289),
     'recess FL': (1460, 1400), 'recess BL': (1155, 1222), 'recess BR': (1822, 975), 'recess FR': (2122, 1120),
     'badge TL': (1413, 1124), 'badge BL': (1424, 1139), 'badge TR': (1613, 1054), 'badge BR': (1626, 1068),
     'keys 1': (1245, 1228), 'keys SHL': (1405, 1287), 'keys BREAK': (1705, 1055), 'keys ENT': (1765, 1110),
     'keys SHR': (1815, 1125), 'pad 7': (1810, 1030), 'pad 9': (1920, 1025), 'pad 0': (1940, 1095), 'pad ENT': (2005, 1072),
     # EI: this unit's front differs from flominator's (left cover off, an opening there; the centre
     # connector covered by a plate), so only its outline, vents, hole and badge are marked
     # EI re-marked at full size for step 054 (Radioshack_TRS80-IMG_7206 original, 2.34x)
     'ei FTL': (842, 1098), 'ei FBL': (846, 1305), 'ei FTR': (1600, 855), 'ei FBR': (1615, 1028),
     'ei ventL': (968, 1072), 'ei ventR': (1350, 950), 'ei hole': (1121, 1129), 'ei slotTR': (1055, 1097),
     'ei panelTL': (1175, 1053), 'ei panelTR': (1334, 1000), 'ei panelBR': (1340, 1083),
     'ei badgeTL': (1447, 919), 'ei badgeTR': (1546, 890), 'ei badgeBL': (1464, 1060), 'ei badgeBR': (1552, 1037)},
 'flominator': {'ei FTL': (100, 760), 'ei FTR': (945, 760), 'ei FBL': (100, 905), 'ei FBR': (945, 905),
     'ei ventL': (232, 800), 'ei ventR': (638, 800), 'ei hole': (370, 868),
     # flominator's unit has the left slot covered and the centre panel off (card edge showing);
     # the same two openings as rama's open slot and closed panel
     'ei panelTL': (433, 833), 'ei panelTR': (612, 833), 'ei panelBR': (612, 890), 'ei panelBL': (433, 890),
     'ei slotTL': (150, 840), 'ei slotTR': (290, 840), 'ei slotBR': (290, 880), 'ei slotBL': (150, 880),
     'ei badgeTL': (750, 805), 'ei badgeTR': (860, 805), 'ei badgeBL': (750, 905), 'ei badgeBR': (860, 905)},
}
