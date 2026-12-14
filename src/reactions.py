"""06–10. The punctuation, quilt, pillow and ice are all scene geometry."""
from clay import *
import cha,poses
from power import power


def exclaim(at,ang=Z):
    g=group(at,ang,H)
    for x,a,h in [(-.14,-8,.605),(.114,21,.448)]:
        piece=group((x,0,0),(0,a,0),g)
        ball(Z,.069,'Ink',parent=piece);tube([(0,0,.179),(0,0,.27),(0,0,h)], [.054,.066,.117],'Ink',piece)


def omg(tilt=-4,nod=-4,jolt=None):
    hands=poses.cheeks()
    hands['ik_l']['target']=(-.837,-1.132,1.993)
    hands['ik_r']['target']=(.837,-1.059,1.993)
    if jolt is None:cha.set_expression('omg')
    else:cha.set_expression('omg',jaw_open=.89+.11*jolt,wide=.88+.12*jolt)
    cha.set_pose(head=(nod,tilt,1),tail=(0,-4,-71),**hands)
    exclaim((.932,-.47,3.924 if jolt is None else 4.011+.083*jolt),(0,11+6*(jolt or 0),0))
    return dict(az=2,pitch=2,bottom=1.2)


def shrug(yaw=11,tilt=-7,lift=0,brow=.05):
    cha.set_expression('disdain',brow_height_r=brow,blink_r=.55-.26*brow)
    cha.set_pose(head=(-3,tilt,yaw),tail=(0,3,0),**poses.pair(1.587,-.62,1.657+lift,(1,-.2,.19),(0,0,1),(1.314,-.345,.896),.38))
    for d in [-1,1]:
        for i in range(2):
            x=d*(1.504+i*.163);line((x,-.43,2.057+lift),(x+d*(.075+.05*i),-.43,2.296+lift-.08*i),.032,'Ink')
    return dict(az=1,pitch=6,roll=-3)


def asleep(breath=0,bubble=1,sway=0):
    cha.set_expression('sleepy',mouth_o=.95,jaw_open=.009,blush=.36)
    cha.set_pose(head=(0,4+sway,0),root=(-69,0,0),tail=(0,8,0),
                 **poses.pair(.742,-1.38-.049*breath,1.56,(0,-.88,-.44),(0,.3,-1),(.948,-1,1.913)))
    from bedding import bedding
    D.objects['Head'].location.y-=.079*breath
    bedding(breath)
    bead((-.187-.148*bubble,-1.327,2.451-.033*bubble),.203*bubble,'Soap',H)
    for i in range(3):
        z=group((-1.526-.263*i,-.32,3.02+.404*i+.041*sway),(0,-16,0),A,.85+.29*i)
        for a,b in [((-.106,0,.103),(.106,0,.103)),((.106,0,.103),(-.106,0,-.103)),((-.106,0,-.103),(.106,0,-.103))]:line(a,b,.034,'Denim',z)
    return dict(az=2,pitch=70,roll=17)


def frozen():
    cha.set_expression('surprise',brow_l=0,brow_r=0,wide=.19,look_y=.49,jaw_open=.096)
    cha.set_pose(head=(3,6,1),tail=(0,-2,-55),**poses.pair(.43,-1.227,1.486,(0,-1,.1),(0,0,1),(.931,-1.21,1.292)))
    # Thin tinted panes, stronger colour at grazing angles and bevels.
    poly=[(-1.62,.017),(-1.756,.639),(-1.69,3.227),(-1.193,4.066),(.944,4.102),(1.616,3.731),(1.769,.328),(1.422,-.068),(-1.22,-.072)]
    # Enclose the full brush in the clear rear facet, including both bands.
    plaque(poly,4.70,'Ice',(0,.817,.014),bevel=.135)
    for y in (-1.534,3.168):
        for (x,z),(u,v) in zip(poly,poly[1:]+poly[:1]):line((x,y,z),(u,y,v),.028,'Frost')
    for x,z in poly[2:6]:line((x,-1.51,z),(x,3.097,z),.024,'Frost')
    for x,z,k in [(-1.466,2.589,1),(-1.355,2.376,.65),(.719,.423,.84),(.993,.411,.46)]:
        line((x,-1.569,z),(x+.69*k,-1.569,z+.934*k),.044*k,'Glint')
    for x,z,q in [(1.627,3.698,.222),(-1.693,.707,.132),(-.596,4.096,.177)]:spark((x,-1.621,z),q,'Glint')
    for i,(x,y,a,r) in enumerate([(-1.984,-.832,-31,.42),(-1.592,-1.89,-42,.29),(1.925,-1.318,26,.615),(2.211,-.799,45,.428),(.716,-1.991,28,.264)]):
        plaque([(-r*.44,0),(r*.51,0),(.14*r,r),(-.24*r,r*.97)],.278,'Dew',(x,y,.001),(0,a,0),bevel=.019)
    return dict(az=12,pitch=10,roll=-3)


SCENES=[omg,shrug,asleep,frozen,power]
