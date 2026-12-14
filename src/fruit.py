"""01–05: the watermelon set. Props and wrists share the same actor coordinates."""
from clay import *
import cha,poses,tumble,bags


def pip(x,y,z,g,a=0,size=1):
    ball((x,y,z),(.029*size,.014*size,.049*size),'Seeds',(0,a,0),g,n=20)


def slice_at(at,ang=Z,r=.86,parent=A):
    g=group(at,ang,parent,r,'Watermelon • wedge')
    def arc(rad):return [(rad*sin(.505*(i/16-1)),-rad*cos(.505*(i/16-1))) for i in range(33)]
    plaque([(0,0)]+arc(.803),.291,'Melon',parent=g,bevel=.026)
    for a,b,c in [(.794,.894,'Pith'),(.882,1,'Leaf')]:
        plaque(arc(a)+arc(b)[::-1],.297,c,parent=g,bevel=.013)
    for x,z,angle in [(-.016,-.302,-12),(.132,-.487,-11),(-.128,-.496,9),(.026,-.669,-8),(-.214,-.658,19),(.235,-.647,-15)]:
        pip(x,-.145,z,g,angle)
    return g


def bitten(at,ang=Z,bite=1):
    g=group(at,ang,A,label='Watermelon • bite')
    def arc(rad):return [(1.018*rad*sin(pi*(i/48-.5)),-.748*rad*cos(pi*(i/48-.5))) for i in range(49)]
    cut=[]
    for i in range(51):
        x=.844*(1-i/25); h=max([0]+[.087-.137*((x-u)/.134)**2 for u in [-.171,0,.171]])
        cut.append((x,-h*bite))
    plaque(arc(.848)+cut,.332,'Melon',parent=g,bevel=.016)
    for a,b,c in [(.838,.925,'Pith'),(.914,1,'Leaf')]:plaque(arc(a)+arc(b)[::-1],.336,c,parent=g,bevel=.011)
    for i,(x,z) in enumerate([(-.637,-.149),(-.408,-.268),(-.256,-.46),(-.169,-.19),(.035,-.35),(.33,-.46),(.303,-.191),(.56,-.285),(.705,-.104)]):
        pip(x,-.169,z,g,-34*x,1.08)
    return g


def glasses():
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    bun=next(o for o in D.objects if o.name.startswith('Bun •'))
    tree=BVHTree.FromObject(bun,bpy.context.evaluated_depsgraph_get())
    g=group((.006,-.759,3.565),(-43,0,0),H,label='Sunglasses')
    for side in [-1,1]:
        x=.288*side
        disc((x,0,0),.256,.092,'Jet',g,b=.028);disc((x,-.052,0),.202,.025,'Abyss',g,b=.012)
        line((x-.123,-.068,.003),(x-.034,-.068,.099),.017,'Metal',g)
        # Hook each temple over the actual forehead after the cheek bounce.
        path=[g.location+g.rotation_euler.to_matrix()@V((side*.50,0,.035))]
        for j in range(1,17):
            t=j/16;u=side*(.50+.481*sin(t*pi/2))+.006;z=3.59-.583*t*t
            p,n,_,_=tree.ray_cast(V((u,-2,z)),V((0,1,0)))
            y=-.735+.18*t*t
            if p is not None:y=min(y,p.y-.039/max(.35,-n.y))
            path.append((u,y,z))
        tube(path,.03,'Jet',H)['temple']=side
    line((-.079,0,.071),(.079,0,.071),.034,'Jet',g)


def welcome():
    cha.set_expression('default',wide=.32,gleam=.95,look_y=.69,smile=.88,jaw_open=.345,blush=.275)
    cha.set_pose(head=(1,-2,1),root=(-7,0,0),**poses.pair(1.092,-1.399,1.376,(-.17,.04,1),(-1,.2,0),(1.268,-1.121,1.305)))
    tumble.act(.115,.028)
    for side in [-1,1]:slice_at((.396*side,-1.379,2.058),(-4,-side*2,side*6),.846)
    return dict(az=4,pitch=2)


def snack(nod=13,chew=.68,lift=0,bite=1,tilt=0,animated=False):
    cha.set_expression('squeeze',jaw_open=.55-.34*chew,puff=chew,blush=.51)
    # Settle on the haunches; slide the rind out over the lap on the low beat.
    tuck=-.038-.35*max(0,-lift)
    cha.set_pose(head=(nod,tilt,0),root=(-3,0,0),leg_l=(85,14),leg_r=(85,14),
                 **poses.pair(1.026,-1.433+tuck,1.527+lift,(-.21,0,1),(-1,.29,0),(1.194,-1.145+tuck,1.226+lift)))
    tumble.act(.055,.047)
    if not animated:glasses()
    bitten((0,-1.313+tuck,2.129+lift),(0,0,0),bite)
    for x,z in [(.255,2.347),(-.295,2.332)]:
        from face import skin
        y=skin(x,z,{**cha.PRESETS['default'],'puff':chew})
        ball((x,y-.047,z),(.047,.043,.067),'Juice',parent=H,n=20)
    pip(.361,-1.217,2.379,H,-38,1.14)
    return dict(az=4,pitch=9)


def offer():
    cha.set_expression('laugh',jaw_open=.796)
    cha.set_pose(root=(9,0,-9),head=(-12,5,9),leg_r=(-36,18),leg_l=(17,4),tail=(0,-4,-76),
                 ik_l=dict(roll=1,target=(-.976,-1.423,1.604),fingers=(0,-1,.24),normal=(0,.25,1),elbow=(-1.366,-.86,1.412)),
                 ik_r=dict(target=(1.66,-.573,1.247),roll=.28,fingers=(.85,-.42,-.29),normal=(0,-1,.32),elbow=(1.478,-.30,1.514)))
    slice_at((-1.154,-1.491,2.898),(-1,3,13),1.048)
    return dict(az=-11,pitch=6,dist=5.06,roll=6)


def thief():
    cha.set_expression('sly',look_x=0,blink_r=.27,blink_l=.45,smirk=1,brow_height_l=.75,brow_tilt_l=.64)
    cha.set_pose(root=(53,0,0),head=(-31,2,-60),arm_r=(53,-41,32),
                 ik_l=dict(target=(-1.306,-1.054,1.965),roll=.64,elbow=(-1.89,-.7,1.371)),
                 leg_l=(-48,11),leg_r=(51,13),tail=(-15,3,-23))
    bags.pack(True)
    tumble.act(.186,-.058)
    for i in range(2):
        line((-.57,-.416+i*.207,-.482),(-.57,-.268+i*.207,-.895),.04,'Mango')
    return dict(az=-68,pitch=4,roll=-4)


def happy():
    cha.set_expression('laugh',blush=.58)
    hands=poses.cheer()
    hands['ik_l']['target']=(-1.619,-.453,2.016)
    hands['ik_l']['elbow']=(-1.589,-.51,1.236)
    cha.set_pose(head=(-6,-6,3),leg_l=(26,14),leg_r=(-33,19),tail=(0,12,-11),position=(0,0,.467),**hands)
    rays((0,-.42,2.803),[-77,-55,-33,-11,11,33,55,77],1.576,.324,.063)
    ball((0,0,.013),(.92,.442,.035),'Haze',parent=W)
    return dict(az=3,pitch=8,roll=-5)

SCENES=[welcome,snack,offer,thief,happy]
