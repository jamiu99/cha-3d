"""Cyclic performances. Every quantity is a function of phase, never the previous render."""
from math import pi, sin, cos, sqrt, radians
import numpy as np
from core import D, smooth, mix
from edition import CYCLES
import cha,poses,fruit,reactions,workday,antics,clay,tumble

TAU=2*pi


def beat(t,*keys):
    """Time/value knots on the unit circle, zero tangents at reversal points."""
    t%=1
    last=keys[-1][0]-1,keys[-1][1]
    for key in (*keys,(keys[0][0]+1,keys[0][1])):
        if t<key[0]:return mix(last[1],key[1],smooth((t-last[0])/(key[0]-last[0])))
        last=key


def jump(t,lag):
    spring=beat(t,(0,.08),(.124,0),(.341,.98),(.48,1),(.72,.48),(.833,0),(.92,.14))
    airborne=max(0,1-((t-.482)/.286)**2)
    cha.set_expression('laugh',jaw_open=.345+.655*spring,blush=.58,smile=.9)
    a=radians(-52+90*spring)
    cha.set_pose(head=(8-16*spring,-2-6*lag,3),leg_l=(34*airborne,4+14*spring),leg_r=(-41*airborne,4+17*spring),
                 position=(0,0,1.021*airborne),tail=(0,11,0),
                 **poses.pair(.938+.828*cos(a)+.13*(1-spring)**4,-.396,1.623+.821*sin(a)+.171*(1-spring)**3,(.8-.43*spring,0,-.65+1.65*spring),
                              (0,-1,0),(1.692,-.297,1.39),.34))
    if spring>.12:
        k=smooth((spring-.12)/.72)
        clay.rays((0,-.42,2.803),[-77,-55,-33,-11,11,33,55,77],1.491+.12*lag,.39*k,.065*k)
    clay.ball((0,0,.01),(.968-.36*airborne,.469-.176*airborne,.035),'Haze',parent=None)


# Vertical compression, horizontal counter-motion and delayed tail.
# Squash at the landing lasts only a couple of frames; the takeoff overshoots.
def drive(i,t):
    t%=1
    if i==5:return beat(t,(0,-.14),(.125,-1),(.252,1),(.51,-.3),(.688,.73),(.81,-1),(.937,.4))
    if i==2:return beat(t,(0,.08),(.17,.65),(.32,-1),(.48,.85),(.59,-.72),(.73,.63),(.84,-.5))
    if i==8:return -cos(TAU*(t+.025))
    if i==20:return sin(2*TAU*t-.43)
    if i==16:return cos(2*TAU*t)
    if i==18:return beat(t,(0,-.26),(.115,-.72),(.24,1),(.384,-.41),(.503,.72),(.717,-.57),(.88,.03))
    if i==6:return sin(4*TAU*t)*(.73-.27*cos(TAU*t))
    if i==7:return beat(t,(0,0),(.14,-.76),(.295,1),(.489,-.3),(.654,.84),(.88,-.25))
    if i==13:return beat(t,(0,0),(.119,.54),(.384,-1),(.538,-.56),(.76,.78),(.87,-.36))
    if i==12:return beat(t,(0,0),(.099,-.8),(.302,1),(.44,-.22),(.634,.35),(.871,-.71))


def pose(i,t,now,late):
    s=sin(TAU*t);c=cos(TAU*t);a=D.objects['CHA']
    if i==2:
        down=beat(t,(0,.08),(.141,0),(.313,1),(.387,.93),(.505,.29),(.627,.58),(.74,.19),(.837,.44))
        chew=beat(t,(0,.26),(.21,.065),(.384,.97),(.511,.35),(.63,1),(.732,.32),(.849,.89))
        # Bite is exposed on the downbeat, then rolls out while a new slice rises.
        cut=beat(t,(.075,.08),(.255,.08),(.365,1),(.809,1),(.975,.08))
        fruit.snack(1.9+14.1*down,chew,-.048+.124*down,cut,3.7*late,animated=True)
    elif i==5:jump(t,late)
    elif i==8:
        reactions.asleep(now,1.02+.806*late,2.46*late)
    elif i==20:
        workday.cry(t,4.42*now)
    elif i==16:
        # Two footfalls per cycle; shoulders swing opposite the legs.
        workday.run(c,.11+.203*now,17+11*late,5.2*late,t,gait=s)
    elif i==18:
        blink=beat(t,(.049,.03),(.239,1),(.576,1),(.829,.04))
        workday.love(1+.223*now,-5-8*late,blink)
    elif i==6:
        reactions.omg(jolt=late)
        a.location.x+=.125*now;a.rotation_euler.y+=radians(2.22*now)
    elif i==7:
        turn=beat(t,(0,7),(.129,15),(.314,-19),(.519,19),(.69,-12),(.876,11))
        reactions.shrug(1.285*turn,-4-6.5*late,.232*now,beat(t,(0,.13),(.175,.034),(.336,.99),(.571,.45),(.669,.84),(.86,.12)))
    elif i==13:
        bow=beat(t,(0,.042),(.127,-.148),(.4,1.11),(.518,.953),(.588,1.04),(.823,-.102),(.932,.06))
        antics.thanks(bow,late)
    elif i==12:
        level=beat(t,(0,0),(.125,.049),(.328,1),(.635,1),(.879,.018))
        blink=beat(t,(0,0),(.121,1),(.221,0),(.7,0),(.806,.79),(.937,0))
        # Follow the delayed cheek bulge with IK, not a grip-only offset.
        antics.salute(level,22*level,blink,cheek=late)
    else:raise ValueError(i)


# Each ear mark must follow the same field as the top of the bun. The cheek
# displacement fades to zero before reaching the aperture, brow or paw.
inks=None

def jiggle(lag,older):
    global inks
    for name in ('Bun • skin, lids, lip rolls & mouth bag','Ears • ink folds'):
        mesh=D.objects[name].data;data=np.empty(3*len(mesh.vertices),dtype='f')
        mesh.vertices.foreach_get('co',data)
        if name.startswith('Ears'):
            if inks is None:inks=data.copy()
            else:data=inks.copy()
        x,y,z=data.reshape(-1,3).T
        k=np.clip((z-3.188)/.461,0,1);side=np.sign(x)
        ears=k*k*(3-2*k)*np.clip((abs(x)-.255)/.4,0,1)
        response=np.where(x<0,lag,older)
        cheeks=np.exp(-((z-2.42)/.29)**2)*np.clip((abs(x)-.495)/.632,0,1)**1.5
        z+=ears*.062*response-.039*cheeks*lag
        x+=side*(.033*cheeks*lag-.034*ears*response)
        mesh.vertices.foreach_set('co',data);mesh.update()


def act(i,f):
    n=CYCLES[i]; t=(f%n)/n
    now=drive(i,t);late=drive(i,t-1/n);older=drive(i,t-2/n)
    pose(i,t,now,late)
    tumble.follow(i,late,older)
    # Reciprocal cross-section keeps det(scale) exactly one. Extra compression
    # on the head makes the landing read without borrowing length from the arms.
    amount={2:.032,5:.049,8:.015,20:.031,16:.043,18:.035,6:.023,7:.028,13:.03,12:.024}[i]
    scale=1+amount*now
    root=D.objects['CHA'];root.scale=(1/sqrt(scale),1/sqrt(scale),scale)
    if i==5:
        factor=1+.107*now
        D.objects['Head'].scale=(factor**-.5,factor**-.5,factor)
    D.objects['Tail'].rotation_euler.y+=radians((4 if i in (8,16) else 8)*older)
    jiggle(late,older)
    if i==2:fruit.glasses()
