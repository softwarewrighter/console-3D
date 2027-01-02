"""029 correction against Columbia / IBM manual photos. No source GLB geometry.

Preserve the desk/leg reference frame for locked-camera baseline comparisons.
Card transport is an open assembly, not a ramp with rectangles on its surface.
"""
from mathutils import Matrix

def kp_box(name,loc,size,material,bevel=.001):return box('029 '+name,loc,size,material,bevel)

def kp_keycap(k,index,center,scale,angle,atlas,gray,blue,sx=1):
    x0,y0,x1,y1=k['rect'];origin=Vector(center);rot=Matrix.Rotation(angle,4,'X')
    # Source Fig. 8 has y increasing downward; local key-plane Y increases rearward.
    # sx: rows are pre-shrunk in depth so the caps are square after REFRAME's x scale.
    def local(p,z):return Vector(((p[0]-1115)*scale,(440-p[1])*scale*sx,z))
    outline=k['shape'] or [[x0,y1],[x1,y1],[x1,y0],[x0,y0]]
    points=[local(p,0) for p in outline];cx=sum(p.x for p in points)/len(points);cy=sum(p.y for p in points)/len(points)
    n=len(points);verts=[]
    for shrink,z in [(1,0),(.91,.008),(.80,.0105)]:
        verts += [origin+rot@Vector((cx+(p.x-cx)*shrink,cy+(p.y-cy)*shrink,z)) for p in points]
    faces=[tuple(reversed(range(n)))]+[(r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i) for r in range(2) for i in range(n)]+[tuple(range(2*n,3*n))]
    o=mesh('029 key '+k['legend'].replace('\n',' '),verts,faces,blue if k['blue'] else gray);o['keycap']=True
    # Legend placed on the broad portion of asymmetric caps, clear of the notch.
    px=(x0+x1)/2;py=(y0+y1)/2
    if k['legend']=='ERROR\nRESET':py=y1-60
    if k['legend']=='LEFT\nZERO':py=y0+55
    w=min((x1-x0)*scale*.75,.029);h=min((y1-y0)*scale*sx*.70,.019*sx)
    c=local([px,py],.0108)
    o=decal('029 legend '+str(index),[origin+rot@(c+Vector((u*w/2,v*h/2,0))) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]],atlas)
    layer=o.data.uv_layers.active
    for loop in o.data.loops:
        u,v=layer.data[loop.index].uv;layer.data[loop.index].uv=((index%8+u)/8,1-(index//8+1-v)/8)

# Cabinet frame (spot feedback 2026-12-22, step 029-rework). The card-path face
# is one inclined plane between trapezoid end cheeks, fitted with the lcm (mabel)
# camera: it rises from the top of the lower front band (y -.045, z .869) to the
# top front edge (y .12, z 1.165), 61.6 degrees from horizontal. Points on it are
# FP(s, w): s along the slope from the band, w out of the face (toward the
# operator). Card path, as on the machine: hopper upper right, feed down to the
# bed, right to left through punch and read stations, stacker upper left.
FACE_B=Vector((0,-.045,.869));FACE_D=Vector((0,.4757,.8796));FACE_N=Vector((0,-.8796,.4757))
FACE_A=math.atan2(.8796,.4757);TOP=1.165
# Re-proportion (2026-12-23). Coordinates in build_029 are the earlier design frame;
# REFRAME maps them to metres at the end of the build. Evidence: the CHM catalogue
# size, 35.75-36 W x 29.5 D x 38-40 in H (0.91 x 0.75 x 0.97-1.02 m), against
# the old 1.30 x 0.76 m desk; and a landmark fit (scripts/landmark_fit/029) with
# the photos' EXIF focal lengths held fixed (waelder Canon A430 5.4 mm, vfov
# 36.7; lcm Nikon D5000 32 mm, vfov 27.5): width x0.715, heights x0.716 with
# depth fixed (lcm 5.9, waelder 8.4 px mean; 13 and 23 px before). So: x x0.70
# (CHM width), y x1, everything on the desk x0.715 in height from the desk top,
# and the desk top lowered to .7165 so the cabinet top lands at 0.99 m (CHM 39 in).
SX,SZ,DESK_TOP=.70,.715,.7165
# Real cards (187 x 82.6 mm) once reframed, so the hopper and stacker hold a real
# deck; the old 1.3x card enlargement made up for the 1.43x width.
CARD_W,CARD_H=.187/SX,.0826/SZ
# Batch 01 (audit work/audit/029/base-20261228, locked cameras): everything between
# the end cheeks sits 18 mm (reframed) too far right. Per-assembly edge alignment
# under the cabinet-only camera: stacker -22/-27 px, program unit -26/-28, hopper
# -24/-25 (lcm/waelder; about 19-21 mm), cabinet 0 px; the left cheek's inner edge
# 19/11 mm left (029-001/002), the right cheek's 11 mm left (029-025), landmark
# topFLi 27 mm. So the interior moves CP_DX (design frame, /SX), the left cheek
# narrows and the right one widens by as much. Retry: the re-audit (b01-locked-try1)
# left a global -5.1/-4.4 px x residual (about 4 mm), so 22 mm; and the left
# cheek's inner edge was still 10/8 mm right (lcm/waelder), 27 mm in all, as the
# landmark topFLi says. The fillers that span the cheeks reach the new inner edges.
CP_DX=-.022/SX;CHEEK_L_DX=-.027/SX
# Hopper batch (base4-8bca): the right cheek's inner edge reads 12 mm right of the
# model's (029-004: lcm 14, waelder 10 mm) and the feed roller beside it 14-16 mm
# right (029-021), so the right cheek's inner face moves 10 mm left, not 22.
XL_IN,XR_IN=-.435+CHEEK_L_DX,.478-.010/SX  # inner faces of the left and right cheeks
# Band knee (top of the lower front band, where the inclined face starts), moved up
# the face plane 14 mm in height (029-006: band top crease 16 mm low in lcm, 14 mm
# in waelder): design z .869 -> .869+.014/SZ. The sill's top (old z .904) drops to
# the knee (029-003: the sill crease 12 mm high in lcm, 10 mm in waelder), so the
# band runs straight into the flat sill; under the bed's foot it is dark.
KNEE_Z=.869+.014/SZ;KNEE=(-.045+(KNEE_Z-.869)*.4757/.8796,KNEE_Z);SILL_Z=KNEE_Z
# Card bed top (bed leftover, bed-try1/-try2 FAILED.md; step 063): the dark wood
# punch bed's top edge against the dark band is 15 mm high (029-003 of final-94c9:
# lcm 13-15, waelder 8 mm); try1's s .15 -> .131 took it 6961 -> 607. The strips
# right of the read station share it; the left (stacker) plate is measured apart.
BED_TOP=.131

def reframe(parts,T):
    """Bake the world-space affine T into each part's mesh (bevels stay round)."""
    bpy.context.view_layer.update();seen=set()
    for o in parts:
        if o.type!='MESH' or o.data.name in seen:continue
        seen.add(o.data.name);W=o.matrix_world.copy();o.data.transform(W.inverted()@T@W);o.data.update()

def FP(s,w=0):return FACE_B+FACE_D*s+FACE_N*w

def kp_fbox(name,x0,x1,s0,s1,w0,w1,material,bevel=.001):
    c=FP((s0+s1)/2,(w0+w1)/2);o=kp_box(name,((x0+x1)/2,c.y,c.z),(x1-x0,s1-s0,w1-w0),material,bevel);o.rotation_euler.x=FACE_A;return o

def kp_unit(name,x0,x1,s0,w,ztop,yrear,material,bevel=.002):
    """A block whose front lies on the face plane offset by w, from s0 to ztop."""
    fb=FP(s0,w);ft=FP((ztop-FACE_B.z-w*FACE_N.z)/FACE_D.z,w)
    return profile('029 '+name,x0,x1,[(fb.y,fb.z),(ft.y,ztop),(yrear,ztop),(yrear,fb.z)],material,bevel)

def build_029():
    global EQ_ROOT
    EQ_ROOT=bpy.data.objects['IBM 029 keypunch']
    body=mat('029 olive gray enamel',(.21,.228,.21),.12,.46)
    tabletop=mat('029 warm pale laminate',(.65,.66,.60),0,.57)
    lower=mat('029 lower cabinet charcoal',(.064,.075,.069),.13,.5)
    keygray=mat('029 gray alphanumeric keys',(.43,.46,.43),0,.43)
    blue=mat('029 blue function keys',(.012,.24,.46),.04,.35)
    black=mat('029 black mechanical interior',(.006,.009,.008),.05,.56)
    metal=mat('029 brushed steel parts',(.40,.43,.40),.73,.29)
    alu=mat('029 aluminium card path',(.40,.41,.40),.85,.33)
    wood=mat('029 dark wood punch bed',(.070,.045,.030),0,.5)
    podwhite=mat('029 keyboard pod off-white enamel',(.56,.56,.51),.05,.45)
    legs=mat('029 leg brushed steel',(.23,.26,.25),.72,.33)
    paper=mat('029 cream card stock',(.69,.64,.47),0,.8)
    labelmat=print_material('029 IBM 29 nameplate print','029-nameplate.png')
    cardmat=print_material('029 punched card print','029-card.png')
    # '029 punched card print' is only the card in the punch station (sw-apl's
    # demo draws its punch holes and text on that node).
    panelmat=print_material('029 operator switch panel print','029-switch-panel.png')
    scalemat=print_material('029 stacker card count scale','029-stacker-scale.png')
    # Fixed tabletop/legs coordinates are shared with the earlier baselines.
    g=eq_group('029 desk and legs');start=len(PARTS)
    # Desk batch (audit base-20261228, 029-037; landmark desk topFR +39,-23 px in
    # waelder): the desktop's front edge is 40-50 px lower in waelder than the
    # model's, and the photo shows 25-35 mm of desktop in front of the keyboard
    # pod (8 mm in the model). The top reaches 25 mm further forward.
    kp_box('desktop',(0,-.0125,.765),(1.30,.785,.035),tabletop,.004)
    # Front face 23 mm further back (desk batch, 029-011/017: its top front edge
    # shows 14 px below the desk's front edge in waelder, where the photo is dark
    # right up to the desk); the rear stays at y .38.
    kp_box('shallow rear machinery cabinet',(-.045,.2965,.487),(1.17,.167,.520),lower,.002)
    kp_box('rear cabinet service door',(.05,.210,.48),(.400,.004,.340),lower,.002)
    for x in (-.151,.251):kp_box('door vertical seam',(x,.207,.48),(.0015,.001,.34),black,0)
    for z in (.31,.65):kp_box('door horizontal seam',(.05,.207,z),(.40,.001,.0015),black,0)
    kp_box('service latch',(.235,.204,.61),(.014,.003,.026),metal,.001)
    # Legs at x +-0.36 m once reframed (were +-0.413; batch 04 of audit
    # 20261223-1254: the front leg's edges 029-023 fell inside the desk), and no
    # lower side rails: none in waelder, cma-11, cma-13 or FETOM S225-3358-4 Fig 1-2.
    for x in (-.36/SX,.36/SX):
        for y in (-.30,.30):
            kp_box('slender steel leg',(x,y,.38),(.029,.029,.75),legs,.001)
            kp_box('leg foot pad',(x,y,.005),(.027,.027,.005),RUBBER,.001)
    eq_own(g,start);desk_parts=PARTS[start:len(PARTS)];machine_start=len(PARTS)

    g=eq_group('029 structural head enclosure');start=len(PARTS)
    # End cheeks are trapezoids: short lower band, long inclined front edge, flat top.
    # Batch 01: the cheeks stand on a full-width lower band (029-008: the photos show
    # no seam between band and cheek, nor a crease across the cheek's front at the
    # band top); each cheek is the trapezoid above the band plus its rear part.
    # Cheek knee (cabinet leftover, cab2-try2 FAILED.md; step 063): under the cheeks
    # the knee stays at design z .869 (landmarks bandFL/FR 18-19 px high; lcm
    # 029-049/052/091 of final-94c9: the crease 16-21 mm high at the cheeks, while
    # between them it fits within 5 mm). So the band is three pieces: under each
    # cheek it runs to the low knee, between them to KNEE as before.
    KNEE_LO=(-.045,.869)
    cheek=[KNEE_LO,(.12,TOP),(.33,TOP),(.33,.794),(.30,.794),(.30,SILL_Z)]
    profile('029 left end cheek',-.5725,XL_IN,cheek,body,.003)
    profile('029 right end cheek',XR_IN,.5725,cheek,body,.003)
    # Lower front band, sloping back slightly, and the sill the card bed stands on.
    for x0,x1,k in ((-.5725,XL_IN,KNEE_LO),(XL_IN,XR_IN,KNEE),(XR_IN,.5725,KNEE_LO)):
        profile('029 lower front band and bed sill',x0,x1,[(-.057,.794),k,(.30,SILL_Z),(.30,.794)],body,.002)
    kp_box('dark plinth',(0,.136,.788),(1.138,.381,.011),black,0)
    interior_start=len(PARTS)
    kp_box('rear head panel',((XL_IN+XR_IN)/2,.315,(TOP-.001+.794)/2),(XR_IN-XL_IN,.030,TOP-.001-.794),body,.002)
    kp_box('dark interior behind card path',((XL_IN+XR_IN)/2,.215,.9675),(XR_IN-XL_IN-.003,.17,.125),black,0)
    kp_box('dark recess under card bed',((XL_IN+XR_IN)/2,.135,(SILL_Z+.906)/2),(XR_IN-XL_IN-.003,.33,.906-SILL_Z),black,0)
    # Stacker rear rim, behind the stacker opening in the top.
    kp_box('stacker rear top rim',(-.291,.28,TOP-.0205),(.288,.04,.04),body,.002)
    eq_own(g,start)

    g=eq_group('029 left stacker and curved guides');start=len(PARTS)
    # Stacker: an inclined ribbed aluminium plate from its foot, behind the face,
    # up to the top's rear rim, with the 0-500 card count scale and the stack's
    # cream edge at its foot.
    foot=FP(.225,-.045);top=Vector((0,.26,TOP-.003));u=(top-foot).normalized();m=Vector((0,-u.z,u.y));tilt=math.atan2(u.z,u.y)
    mid=(foot+top)/2;length=(top-foot).length
    o=kp_box('stacker ribbed plate',(-.291,mid.y,mid.z),(.288,length,.006),alu,.001);o.rotation_euler.x=tilt
    for x in (-.405,-.37,-.335,-.205,-.175):
        c=mid+m*.0045;o=kp_box('stacker plate rib',(x,c.y,c.z),(.004,length*.9,.004),alu,0);o.rotation_euler.x=tilt
    c=mid+m*.0034+u*.01;pc_plate('029 stacker count scale',(-.268,c.y,c.z),.032,length*.75,scalemat,tilt)
    # Stop shelf (stacker leftover, stk-try2: the old lip's front edge 7/14 mm low,
    # the photo's shelf projects further toward the operator). Waelder pixels on
    # the face plane (w -.002): front face s .202-.210 (y 270/263 px), its top runs
    # almost level back to the ribbed plate (ray of y 234 px on the plate's face:
    # design y .119, z 1.062); lcm's card on the shelf spans s .196-.224 the same
    # way. The cards' 9-edges (the user's stack) sit on its rear, clear of the
    # front 2 cm the empty-stacker photos show.
    sa,sb=FP(.202,-.002),FP(.210,-.002)
    profile('029 stacker card stop lip',-.425,-.155,[(sa.y,sa.z),(sb.y,sb.z),(.119,1.0623),(.100,1.040)],alu,.0008)
    profile('029 stacker card stack edge',-.29-CARD_W/2,-.29+CARD_W/2,[(.075,1.0556),(.075,1.0626),(.114,1.0683),(.1165,1.0617)],paper,.001)
    # Stacker foot (feedback 20261228-143246, waelder circle x412 y306: "add more
    # detail"). Measured in waelder (licensed 2272 px original) and lcm (3840 px
    # original), pixels back-projected through the locked cameras onto the bed plane
    # (w -.066); the two views agree within .006 in x (design frame) and .002-.013
    # in s. Both show one aluminium plate from the bed foot up to the shadow under
    # the stop shelf (s .195-.197), not rollers on a dark band, with a window in it
    # (x -.379..-.235, s .146 up; waelder .143, lcm .150) onto the stacker drum
    # (FETOM S225-3358-4 Fig 2-22, stacker assembly): the chrome traveling card
    # guide (x -.350..-.264: waelder -.350/-.266, lcm -.345/-.261; s .149 to its
    # rounded top .187-.19) between the two card pushers, gray arms with rounded
    # tops (s .194-.196 both views) filling the window's ends, dark slots at their
    # feet. Left of the window a stamped rounded pocket (x -.437..-.389, s .128-.19
    # both views) and the plate's side flange along the cheek (x -.437).
    PL0=XL_IN-CP_DX;WIN0,WIN1,WINS=-.379,-.235,.146
    kp_fbox('left aluminium bed plate',PL0,-.161,.07,WINS,-.066,-.06,alu,0)
    for x0,x1 in ((PL0,WIN0),(WIN1,-.161)):kp_fbox('left aluminium bed plate',x0,x1,WINS,.197,-.066,-.06,alu,0)
    kp_fbox('stacker drum window',WIN0,WIN1,WINS,.197,-.095,-.066,black,0)
    for x0,x1 in ((WIN0+.001,-.351),(-.263,WIN1-.001)):kp_fbox('stacker card pusher',x0,x1,.152,.195,-.08,-.055,metal,.004)
    kp_fbox('stacker traveling card guide',-.349,-.265,.149,.177,-.072,-.051,alu,.002)
    c=FP(.181,-.063);cyl('029 stacker card guide top',(-.307,c.y,c.z),.009,.084,alu,(1,0,0),16)
    kp_fbox('stacker plate stamped pocket',-.434,-.391,.128,.190,-.0605,-.0575,alu,.005)
    kp_fbox('left bed plate side flange',PL0,PL0+.007,.07,.197,-.066,-.054,alu,.001)
    # Left bed plate top edge (leftover, bed-try2; now 029-007 of stk-try3s: the
    # edge right of the window 17-23 mm low in lcm). Between the window and the
    # read station the plate carries a raised rounded shoulder up to the shelf's
    # shadow; its lower edge is the photo edge: s .170 in lcm, .154 in waelder
    # (x -.20), so s .162.
    kp_fbox('left bed plate shoulder',WIN1,-.161,.162,.197,-.066,-.054,alu,.004)
    # Dark mechanism above the bed, under the units, from the read station right.
    kp_fbox('dark mechanism band above bed',-.161,.478,BED_TOP,.20,-.066,-.06,black,0)
    # Two square openings near the foot: x -.396..-.378 and -.250..-.232 (waelder
    # -.388/-.242 centres, lcm -.386/-.240), 13 mm square once reframed; kept
    # .004-.022 above the bed foot as in both photos (above the 9-edge rail).
    for x in (-.396,-.250):kp_fbox('left bed slot',x,x+.018,.074,.092,-.0605,-.058,black,0)
    # Hairpin wire card lever from the read station: tip at x -.265 (waelder -.268,
    # lcm -.262), its two legs at s .119 and .102 (waelder .114/.096, lcm .124/.108).
    pc_cable('029 left wire card lever',[tuple(Vector((x,0,0))+FP(s,-.045)) for x,s in ((-.165,.119),(-.257,.119),(-.265,.1105),(-.257,.102),(-.165,.102))],.0014,metal)
    # Read station casting at the stacker end of the bed.
    kp_fbox('read station casting',-.161,-.10,.07,.165,-.06,-.012,alu,.003)
    kp_fbox('read station arm',-.205,-.161,.074,.086,-.05,-.03,alu,.001)
    c=FP(.08,-.03);cyl('029 read station knob',(-.21,c.y,c.z),.006,.012,black,tuple(FACE_N),16)
    eq_own(g,start)

    g=eq_group('029 central punch and read stations');start=len(PARTS)
    kp_fbox('dark wood punch bed',-.161,.16,.07,BED_TOP,-.066,-.06,wood,0)
    kp_fbox('post shadow bed',.16,.20,.07,BED_TOP,-.066,-.06,black,0)
    c=FP(.125,-.035);cyl('029 chrome pressure bar',(-.045,c.y,c.z),.003,.11,alu,(1,0,0),12)
    c=FP(.09,-.059);cyl('029 bed screw',(0,c.y,c.z),.004,.003,black,tuple(FACE_N),12)
    for x0,x1 in ((-.10,-.02),(0,.10),(.205,.40)):kp_box('bed lip strip',((x0+x1)/2,-.012,SILL_Z+.001),(x1-x0,.024,.002),alu,0)
    c=FP(.115,-.03);cyl('029 thin centre post',(.178,c.y,c.z),.005,.09,alu,tuple(FACE_D),12)
    kp_fbox('centre post foot',.13,.20,.04,.075,-.035,0,body,.002)
    # The card being punched. Cards travel right to left; the punch station is just
    # right of the print unit, under the program unit's right side (FETOM S225-3358-4
    # Fig 1-2), with the read station about one card length to its left (GA24-3332-6
    # p11). Registered: column 1 at the punch line (x .16, the dark bed's right end),
    # face up toward the operator, 12-edge up the slope, 9-edge on the bed's foot
    # (s .07), lying on the bed (w -.06). One real card once reframed: CARD_W wide,
    # 82.6 mm along the reframed slope, 0.18 mm thick.
    sl=math.hypot(FACE_D.y,FACE_D.z*SZ);ch=.0826/sl;px=.16;w0=-.06
    # One movable mesh, so the whole card can be translated along the bed for each
    # column (sw-apl animates it). The printed face (toward the operator) runs
    # u = 0 -> 1 from column 1 to 80 (left to right), v = 0 -> 1 from the 9-edge up
    # the bed to the 12-edge. The thin edges sample a blank margin of the texture.
    t=.00019;corners=[(px,.07),(px+CARD_W,.07),(px+CARD_W,.07+ch),(px,.07+ch)]
    verts=[tuple(Vector((x,0,0))+FP(sv,w0+t)) for x,sv in corners]+[tuple(Vector((x,0,0))+FP(sv,w0)) for x,sv in corners]
    faces=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    card=mesh('029 punch station card',verts,faces,cardmat)
    layer=card.data.uv_layers.new();uvs=[(0,0),(1,0),(1,1),(0,1)]
    for poly in card.data.polygons:
        front=sorted(card.data.loops[i].vertex_index for i in poly.loop_indices)==[0,1,2,3]
        for i in poly.loop_indices:layer.data[i].uv=uvs[card.data.loops[i].vertex_index] if front else (.995,.012)
    eq_own(g,start)

    g=eq_group('029 program drum cover');start=len(PARTS)
    # A separate box standing proud of the deck, front on the face plane, with a
    # narrow vertical window onto the drum.
    # Program unit batch (audit base7-fdc2, 029-010): the cover's foot is 9 mm lower
    # (lcm 7, waelder 11 mm): s .193 -> .179, the window sill and recess with it.
    PU_S0=.193-.009/(.8796*SZ)
    for x0,x1 in ((-.147,.002),(.056,.106)):kp_unit('program unit cover',x0,x1,PU_S0,0,TOP+.003,.30,body)
    kp_unit('program window dark recess',.002,.056,PU_S0+.012,-.035,TOP-.007,.30,black,.001)
    kp_box('program cover over window',(.029,.20,TOP-.002),(.054,.20,.010),body,.001)
    kp_fbox('program window sill',.002,.056,PU_S0,PU_S0+.012,-.035,0,body,.001)
    c=FP(.27,-.024);cyl('029 program drum with card',(.029,c.y,c.z),.021,.13,paper,tuple(FACE_D),24)
    for s in (.22,.24,.26,.28,.30,.32):
        c=FP(s,-.024);cyl('029 program card row mark',(.029,c.y,c.z),.0212,.0009,black,tuple(FACE_D),24)
    c=FP(.209,-.012);cyl('029 drum star wheel',(.020,c.y,c.z),.006,.008,RED,tuple(FACE_N),12)
    eq_own(g,start)

    g=eq_group('029 right card hopper and throat');start=len(PARTS)
    # Hopper cover block and the IBM 29 cover stand proud of the face; their
    # faces keep its slope.
    # Its front face ends 19 mm higher (029-005: lcm 22, waelder 16 mm): s .156 -> .186.
    kp_unit('hopper left cover block',.106,.237,.186,.04,TOP,.09,body)
    kp_unit('IBM 29 cover',.237,.536,.168,.06,TOP-.006,.062,body)
    c=FP(.246,.0605);pc_plate('029 IBM 29 head nameplate',(.4265,c.y,c.z),.10,.019,labelmat,FACE_A)
    # Hopper (step 055): a well open from above, nothing over it, so the operator
    # drops decks in. Measured from the lcm camera (pixels back-projected onto
    # the rim and front planes) and checked against waelder, righto, vysotsky and
    # the flickr oblique: opening x .211-.474 at the rim (z 1.164), from the
    # front lip (y .062) back to y .26 (rear edge at about 80% of the top's depth
    # in lcm and waelder alike); dark walls; a rod across the rear wall (righto,
    # flickr, waelder), x .212-.44, about 3 cm under the rim (waelder ray).
    # A thin deck (about 2 cm: the 4 px top face in lcm, 10 px in righto) stands
    # on edge facing the operator just behind the fingers, its top edge at z
    # 1.175, between the rim and the finger tops (lcm, righto, vysotsky).
    kp_box('hopper base',(.321,.17,1.047),(.43,.25,.034),body,.001)
    # Walls stop at the right cheek and sit just under the top, clear of its faces.
    # Inner width .2005-.4765 (.276, 193 mm reframed): a 187 mm card plus clearance.
    kp_box('hopper front wall',(.339,.053,1.114),(.278,.017,.100),body,.001)
    kp_box('hopper rear wall',(.292,.285,1.114),(.372,.03,.100),body,.002)
    kp_box('hopper left rim',(.15275,.165,1.114),(.0935,.21,.100),body,.001)
    kp_box('hopper dark floor',(.3385,.166,1.066),(.275,.208,.004),black,0)
    kp_box('hopper rear wall liner',(.3385,.2685,1.115),(.275,.001,.096),black,0)
    for x in (.2005,.4765):kp_box('hopper side wall liner',(x,.166,1.115),(.001,.203,.096),black,0)
    cyl('029 hopper rear rod',(.326,.25,1.133),.008,.228,alu,(1,0,0),16)
    # A real deck on its 9-edge, face forward: CARD_W wide, CARD_H tall (reframed).
    kp_box('hopper card deck',(.3385,.108,1.066+.002+CARD_H/2),(CARD_W,.022,CARD_H),paper,.001)
    # Two card fingers stand on the front lip only: x .256-.305 and .383-.431
    # at the rim, tapering to .041 wide at their tops 3.3 cm above it (lcm
    # 38 -> 31 px; waelder 54 -> 44 px). The vertical front face carries a short
    # flat top; the rear falls away into the well (no top face shows in lcm or
    # waelder).
    yz=[(.0615,1.10),(.0615,1.164),(.0615,1.197),(.074,1.197),(.095,1.164),(.095,1.10)]
    for xc in (.2805,.407):
        hw=lambda z:.0245-.004*max(0,z-1.164)/.033
        verts=[(xc-hw(z),y,z) for y,z in yz]+[(xc+hw(z),y,z) for y,z in yz]
        faces=[(0,1,4,5),(1,2,3,4),(6,11,10,7),(7,10,9,8)]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
        mesh('029 hopper card finger',verts,faces,body,.001)
    # Right bed: aluminium with the V-shaped wire card lever, a chrome roller
    # and the dark feed throat.
    kp_fbox('right aluminium bed plate',.20,.41,.07,BED_TOP,-.066,-.06,alu,0)
    kp_fbox('right feed throat',.41,XR_IN-CP_DX,.07,BED_TOP,-.066,-.06,black,0)
    pc_cable('029 V wire card lever',[tuple(Vector((x,0,0))+FP(s,-.045)) for x,s in ((.275,.122),(.293,.088),(.30,.086),(.307,.088),(.325,.122))],.0015,metal)
    c=FP(.105,-.035);cyl('029 right chrome feed roller',(.443+.016/SX,c.y,c.z),  # 029-021: 14/16 mm right
.03,.06,alu,tuple(FACE_D),24)
    kp_fbox('right feed dark window',.37,.40,.075,.10,-.06,-.054,black,0)
    eq_own(g,start)

    g=eq_group('029 combination keyboard and operator switches');start=len(PARTS);pod_start=start
    # Desk pod inside the cabinet's width (lcm camera, back-projected onto the
    # desk): a shallow deck slanting toward the operator, then the steep
    # three-field switch panel, then a flat top.
    x0,x1=.075,.51;cx=(x0+x1)/2
    # Keyboard batch retry (029-010/011: the deck's front crease 8 mm high in lcm
    # and waelder, 25 mm forward or 10 mm down; landmarks frontBL/BR 7-13 px high):
    # the pod's front foot and the deck's front edge 20 mm further forward.
    PF=-.40
    deck0,deck1,panel1=Vector((0,PF+.005,.806)),Vector((0,-.215,.834)),Vector((0,-.185,.937))
    profile('029 keyboard pod body',x0,x1,[(PF,.7825),(PF,.80),(deck0.y,deck0.z),(deck1.y,deck1.z),(panel1.y,panel1.z),(-.13,panel1.z),(-.13,.7825)],podwhite,.003)
    dd=(deck1-deck0).normalized();dn=Vector((0,-dd.z,dd.y));deckangle=math.atan2(dd.z,dd.y)
    c=(deck0+deck1)/2+dn*.002
    o=kp_box('black keyboard surround',(cx,c.y,c.z),(x1-x0-.02,(deck1-deck0).length-.004,.004),black,.001);o.rotation_euler.x=deckangle
    # Batch 02 (audit 20261223-1254, 029-001): the black deck runs down over the
    # pod's front between the off-white side frames (waelder, cma-11, cma-13); no
    # white front strip or crease there.
    kp_box('black keyboard front lip',(cx,PF-.0005,(.7825+deck0.z)/2),(x1-x0-.02,.002,deck0.z-.7825),black,.0005)
    atlas=print_material('029 keycap legend atlas','029-keyboard-legends.png',True)
    c=deck0+dd*((deck1-deck0).length/2+.008)+dn*.004
    for i,k in enumerate(json.loads((ROOT/'models/029-keyboard.json').read_text())['keys']):
        kp_keycap(k,i,(cx,c.y,c.z),.000168,deckangle,atlas,keygray,blue,SX)
    pd=(panel1-deck1).normalized();pn=Vector((0,-pd.z,pd.y));panelangle=math.atan2(pd.z,pd.y)
    # Batch 02 retry (029-006/007): the steel panel reaches the pod's top front
    # edge (lcm, waelder: no off-white strip above it) and the panel top is 7 mm
    # higher (z .925 -> .937 here; lcm 10-17 mm, waelder 8 mm).
    pw,ph=x1-x0-.02,(panel1-deck1).length-.002
    pc=(deck1+panel1)/2+pn*.0015
    pc_plate('029 operator switch panel',(cx,pc.y,pc.z),pw,ph,panelmat,panelangle)
    lever=(pn*.75+Vector((0,0,1))*.66).normalized()
    for u in (.183,.390,.458,.528,.600,.870):
        p=Vector((x0+.01+u*pw,pc.y,pc.z))+pd*(ph*.13)
        cyl('029 operator toggle bushing',p+pn*.002,.0045,.004,metal,tuple(pn),12)
        cyl('029 operator toggle lever',p+pn*.004+lever*.008,.0019,.016,metal,tuple(lever),10)
    # No card holder: the card standing above the pod is in lcm only, not standard
    # (user, 2026-12-23); the pod's top stays flat with no add-ons.
    eq_own(g,start);pod_end=len(PARTS)
    reframe(PARTS[interior_start:pod_start],Matrix.Translation((CP_DX,0,0)))  # batch 01, see CP_DX

    # REFRAME (see SX, SZ above): desk and legs scale from the floor, the machine
    # and keyboard from the desk top, which drops from .7825 to DESK_TOP.
    reframe(desk_parts,Matrix.Diagonal((SX,1,DESK_TOP/.7825,1)))
    reframe(PARTS[machine_start:],Matrix.Translation((0,0,DESK_TOP-.7825*SZ))@Matrix.Diagonal((SX,1,SZ,1)))
    # Pod placement against the cabinet, from the same EXIF-camera landmark fit
    # with the cameras solved on the cabinet and desk and the pod kept on the desk
    # (its 8 corners in each view, 40.7 -> 15.2 px mean): 24 mm left, 16 mm back,
    # 1.6% wider, 5% deeper. Height above the desk x0.72 from the fit, raised to
    # x0.818 in batch 02 (audit 029-002: the top rear edge 15 mm low in lcm, 8 mm
    # in waelder; top .790 -> .800 m). About its foot centre (x .205, y -.2275,
    # the desk top).
    c=Vector((.2047,-.2275,DESK_TOP))
    # The transport card's pivot: column 1's centre line on its 9-edge, on the
    # printed face. IBM card: column 1 centred .251 in from the left edge,
    # columns .087 in apart, 7.375 x 3.25 in (GA24-3332-6). Card motion data
    # for sw-apl as glTF extras (glTF axes: x right, y up, z toward the front).
    bpy.context.view_layer.update();W=card.matrix_world.copy()
    c1=.251*.0254;pivot=Vector(((px+CP_DX)*SX+c1,0,0))+Vector((0,*[(Matrix.Translation((0,0,DESK_TOP-.7825*SZ))@Matrix.Diagonal((SX,1,SZ,1))@FP(.07,w0+t).to_4d()).to_3d()[i] for i in (1,2)]))
    local=W.inverted()@pivot;card.data.transform(Matrix.Translation(-local));card.matrix_world=W@Matrix.Translation(local)
    card['punch_x_m']=round(pivot.x,5)
    card['column_pitch_m']=.0022098;card['columns']=80
    card['motion_axis']=[-1.0,0.0,0.0];card['start_offset_m']=0.0
    card['column1_u']=round(.251/7.375,6);card['column_step_u']=round(.087/7.375,6)
    card['note']=('for column n (1-based), translate the node by (n-1)*column_pitch_m along motion_axis; holes/print for columns < n '
                  'are drawn at u < column1_u+(n-1)*column_step_u and appear left of the punch. Node origin: column 1 centre on the '
                  '9-edge, at punch_x_m when n = 1. Cards travel right to left (hopper, punch, read station, stacker); at n = 80 the '
                  'card has moved 0.1746 m left and is still inside the card bed.')
    # Keyboard batch (audit base2-558d, locked cameras): batch 02's raise to x0.818
    # followed the lcm-only card standing above the pod (029-012, a false match):
    # the top and panel landmarks are 14-31 px high in both views, the top rear
    # edge has no photo edge within 17 mm in waelder (029-002) and the deck creases
    # are 9-12 mm high (029-007/010). Height x0.727 (14 mm lower: lcm ~16 mm,
    # waelder ~12 mm); and 12 mm further left (029-017: 16/11 mm; landmarks
    # +13/+15 px, ~11/7 mm).
    reframe(PARTS[pod_start:pod_end],Matrix.Translation(c+Vector((-.036,.016,0)))@Matrix.Diagonal((1.016,1.05,.727,1))@Matrix.Translation(-c))
