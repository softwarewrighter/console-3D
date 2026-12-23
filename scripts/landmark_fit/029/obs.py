"""Photo pixels of the 029 landmarks, read from grid.py crops (original pixel labels), 2026-12-23."""
VIEWS = {'lcm': {'size': (1400, 930), 'camera': 'spot/web/data/029/lcm-camera.json'},
         'waelder': {'size': (1400, 1050), 'camera': 'spot/web/data/029/waelder-camera.json'}}
OBS = {
 # lcm: museum table, not the 029 desk; no desk points
 'lcm': {'cab plinthFL': (249, 705), 'cab bandFL': (250, 650), 'cab topFLo': (288, 400), 'cab topFLi': (347, 400),
         'cab topRLo': (318, 370), 'cab plinthFR': (1104, 720), 'cab bandFR': (1103, 662), 'cab topFRo': (1080, 410),
         'cab topRRo': (1051, 380),
         'pod topRL': (693, 668), 'pod panelTL': (686, 678), 'pod deckRL': (683, 755), 'pod frontBL': (685, 862),
         'pod topRR': (1043, 676), 'pod panelTR': (1050, 688), 'pod deckRR': (1062, 760), 'pod frontBR': (1073, 866)},
 'waelder': {'cab plinthFL': (196, 527), 'cab topFLo': (222, 145), 'cab topFLi': (296, 145),
         'cab plinthFR': (1225, 547), 'cab topFRo': (1211, 142), 'cab topRRo': (1182, 92),
         'pod topRL': (699, 494), 'pod panelTL': (688, 530), 'pod deckRL': (684, 622), 'pod frontBL': (668, 792),
         'pod topRR': (1123, 497), 'pod panelTR': (1150, 530), 'pod deckRR': (1155, 628), 'pod frontBR': (1183, 800),
         'desk topFR': (1388, 841)},
}
