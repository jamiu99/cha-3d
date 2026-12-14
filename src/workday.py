"""16–20. Home-time, overtime, love, field reporter and waterworks."""
from clay import *
import cha,poses,tumble
import bags


def run(stride=1,lift=.14,tail=22,tilt=0,dust=0,gait=None):
    cha.set_expression('laugh',jaw_open=.826+.13*abs(stride),blush=.37)
    # Pull one heel back on each passing pose. The rear leg takes a
    # shorter stride than the front leg to leave air beneath the tail.
    left,right=-55*stride,62*stride
    reach,spread=29*stride,55
    if gait is not None:
        from math import tanh
        def kick(c,s):
            sweep=tanh(2.95*c)
            return (64 if c>0 else 55)*sweep-53*max(0,s)**16+41*max(0,-s)**16
        left,right=kick(-stride,gait),kick(stride,-gait)
        reach,spread=51*stride,48
    cha.set_pose(root=(17,0,0),position=(0,0,lift),head=(-12,1+.65*tilt,-43),leg_l=(left,9),leg_r=(right,15),
                 arm_l=(spread,reach,30),arm_r=(spread,-reach,30))
    bags.pack()
    bags.flying_tail((tail-17)/11)
    tumble.act(.145,.016)
    for i in range(3):
        t=((i+.22)/3+dust)%1
        size=.255*sin(pi*t)**.58
        plume=group((-.613-.492*t,.731+2.243*t,-.111+.516*t*t),parent=W,scale=max(.001,size))
        for center,r in [((0,0,0),.925),((0,.87,-.161),.721),((0,-.82,-.247),.548),((0,.654,1.322),.259)]:
            ball(center,r,'Snow',parent=plume,n=24)
    for i in range(3):
        x=-1.061;z=.498+.155*i;y=2.737+.064*i
        line((x,y,z),(x,y+.496+.285*(i%2),z+.042),.036,'Mango',W)
    return dict(az=-79,pitch=4,roll=-6)


def overtime():
    cha.set_expression('default',blink_l=.55,blink_r=.59,eye_smile=.27,look_y=.14,brow_l=.79,brow_r=.79,
                       brow_tilt_l=.07,brow_tilt_r=.1,mouth_o=1,jaw_open=.222,tongue=0)
    cha.set_pose(head=(12,-4,-4),root=(6,0,0),leg_l=(83,8),leg_r=(85,11),tail=(0,-3,0),
                 **poses.pair(1.103,-1.235,1.191,(-.08,0,1),(-1,0,0),(1.18,-1.201,1.196)))
    tumble.act(.076,.044)
    for d in (-1,1):
        # Lower eye bags at the surface, not a flat patch in front of the eye.
        from face import skin
        path=[]
        for i in range(17):
            t=i/8-1;x=d*.348+.111*t;z=2.555+.056*t*t
            path.append((x,skin(x,z,cha.PRESETS['default'])-.034,z))
        tube(path,[.014+.025*sin(pi*i/16) for i in range(17)],'Plum',H)
    g=group((0,-1.337,1.353),(-15,0,0),label='Notebook')
    box(Z,(1.723,.123,.971),'Titanium',.061,parent=g)
    box((0,-.058,0),(1.666,.047,.913),'Lilac',.023,parent=g)
    # A small embossed melon mark, no labels or UI text.
    plaque([(-.194,.047),(.194,.047),(.105,-.077),(0,-.116),(-.105,-.077)],.027,'Metal',(0,-.092,0),parent=g)
    # Hinge coincides with the display's lower rim; the shortened deck sits
    # between the screen and the high point of the lap, not through it.
    box((0,-1.396,.881),(1.785,.304,.08),'Metal',.038)
    box((0,-1.332,.92),(1.467,.132,.013),'Titanium',.006)
    ghost=group((1.595,-1.36,3.263),(0,19,0),label='After-hours spirit')
    ball(Z,(.577,.308,.396),'Spirit',parent=ghost,power=.76,n=52)
    for side in [-1,1]:
        ball((side*.37,.019,.287),(.141,.145,.143),'Spirit',parent=ghost)
        line((side*.159,-.302,-.015),(side*.159+.052,-.302,-.015),.022,'Denim',ghost)
    ball((.018,-.315,-.101),(.049,.026,.037),'Denim',parent=ghost)
    tube([(-.125,-1.377,2.096),(.465,-1.397,2.318),(1.09,-1.34,2.085),(1.137,-1.347,2.668),(1.588,-1.35,3.044)],
          [.031,.085,.074,.147,.226],'Spirit')
    return dict(az=1,pitch=4,roll=3)


def love(pulse=1,tilt=-8,blink=1):
    cha.set_expression('wink',tongue_out=0,blink_r=blink,blush=.826,jaw_open=.481)
    # Cradle the heart above the widest part of the shirt. Its back moves
    # forward as it grows; let both palms ride the sides rather than stretch.
    r=.665*pulse;y=-1.371-.58*(r-.665)
    cha.set_pose(head=(-4,tilt,5),leg_l=(0,3),leg_r=(-27,21),tail=(0,9,0),
                 **poses.pair(r*.844+.3,y-.069,1.55,(.083,0,1),(-1,.35,0),(1.167,-1.056,1.328)))
    heart((0,y,1.54),r)
    for side in [-1,1]:heart((side*1.56,-.541,2.517-.349*side),(.197+.049*side)*pulse,'Peach',(0,side*22,0))
    return dict(az=6,pitch=1,roll=-4)


def text(word,at,height,parent):
    # Convert the bundled Blender font into geometry before framing or cleanup.
    curve=D.curves.new('Cap lettering','FONT');curve.body=word;curve.align_x='CENTER';curve.align_y='CENTER'
    curve.size=height;curve.extrude=.007;curve.bevel_depth=.004;curve.offset=.002
    ob=link(tag('type'),curve,COL);bpy.context.view_layer.update()
    data=D.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    D.objects.remove(ob,do_unlink=True);D.curves.remove(curve);data.materials.append(D.materials['Denim'])
    put(link('PRESS',data,COL),at,(90,0,0),parent)


def reporter():
    cha.set_expression('closed',blink_l=1,eye_smile=.986,look_x=.96,smirk=.49,blush=.212)
    cha.set_pose(root=(-6,0,0),head=(12,-5,0),**poses.pair(.821,-1.428,1.662,(-.177,0,1),(-1,0,0),(1.192,-1.156,1.265)))
    tumble.act(.123,.044)
    cap=group((.099,-.286,3.431),(0,6,0),H,label='Newsroom')
    ball((0,.089,.109),(1.057,.818,.509),'Tan',parent=cap,power=.82,n=56)
    ball((0,-.521,-.055),(1.042,.736,.095),'Leather',(-6,0,0),cap,n=56)
    tube([(1.051*sin(t),.078-.806*cos(t),.037) for t in polar(60)],.063,'Leather',cap,axis=(0,0,1),loop=True)
    ball((0,.089,.635),(.114,.125,.073),'Leather',parent=cap)
    box((0,-.765,.242),(1.035,.119,.387),'Linen',.059,parent=cap)
    text('PRESS',(0,-.83,.247),.274,cap)
    camera=group((0,-1.436,1.747),(0,0,0),label='Field camera')
    box(Z,(1.123,.389,.723),'Jet',.078,parent=camera)
    box((0,-.009,.292),(1.132,.394,.163),'Metal',.036,parent=camera)
    box((-.179,0,.39),(.424,.382,.238),'Jet',.061,parent=camera)
    disc((0,-.259,-.019),.356,.249,'Titanium',camera)
    disc((0,-.41,-.019),.321,.202,'Jet',camera)
    hoop((0,-.519,-.019),.282,.022,'Metal',camera)
    disc((0,-.527,-.019),.257,.062,'Abyss',camera)
    disc((0,-.558,-.019),.177,.034,'Denim',camera)
    ball((-.079,-.596,.059),(.063,.024,.068),'Glint',parent=camera)
    box((.37,-.063,.438),(.233,.191,.153),'Lemon',.036,parent=camera)
    ball((-.391,-.204,.127),.046,'Pulse',parent=camera)
    spark((.734,-1.962,2.285),.384,'Sunshine',(0,6,0),n=7)
    spark((.733,-2.052,2.285),.238,'Glint',(0,6,0),n=4)
    spark((1.199,-1.941,2.615),.116,'Lemon')
    return dict(az=-6,pitch=3,dist=7.54)


def cry(phase=None,heave=0):
    playing=phase is not None
    phase=phase or 0
    cha.set_expression('bawl',rivers=0,blush=.79,wail=.958-.088*max(heave,0),jaw_open=1)
    cha.set_pose(head=(-6+heave,0,0),leg_l=(86,13),leg_r=(86,13),tail=(0,-4,7),
                 **poses.pair(1.477,-.512,1.014,(.33,0,-1),(0,-1,0),(1.586,-.536,1.263),.42))
    tumble.act(.069,.056)
    for side in (-1,1):
        def position(t):
            a=2*pi*(phase-1.22*t)
            pulse=sin(4*pi*(phase-.21*t)) if playing else 0
            return (side*(.355+1.474*t+.056*sin(a)*t+.154*pulse*t),-1.156+.304*t,2.623+.244*sin(4.793*t)-2.373*t*t+(.15*sin(a)+.414*pulse)*t*(1-t))
        pts=[position(i/28) for i in range(29)]
        tube(pts,[.099+(.053 if playing else .029)*sin(pi*(i/28*6-2*phase))+.03*i/28 for i in range(29)],'Splash',H,n=18)
        for j in range(4):
            t=(j/4+phase)%1;x,y,z=position(.136+.79*t)
            size=max(.001,sin(pi*t)**.48) if playing else 1
            ball((x+side*(.193+.147*sin(j+1)),y-.112,z+.221),(.068*size,.067*size,.12*size),'Dew',(0,-side*28,0),H,n=20)
        for j in range(3):
            t=(phase+j/3)%1;size=max(.001,sin(pi*t)**.45) if playing else 1
            ball((side*(1.698+.516*t),-.811,.044+.303*sin(pi*t)),(.064*size,.068*size,.094*size),'Pool',(0,side*27,0))
    for at,r in [((0,0,.009),(2.025,1.482,.101)),((1.389,-.804,.019),(.794,.938,.085)),((-1.566,-.744,.013),(.807,.817,.094))]:
        ball(at,r,'Dew',n=56)
    return dict(az=1,pitch=12)

SCENES=[run,overtime,love,reporter,cry]
