"""All hand targets in character space. Mirrored poles choose the elbow plane."""

def pair(x,y,z,tip=(0,0,1),normal=(-1,0,0),elbow=None,roll=1):
    def arm(side):
        def mirror(p):return (side*p[0],p[1],p[2]) if p is not None else None
        return dict(target=mirror((x,y,z)),fingers=mirror(tip),normal=mirror(normal),elbow=mirror(elbow),roll=roll)
    return dict(ik_l=arm(-1),ik_r=arm(1))


def cheer():
    return pair(1.55,-.375,2.105,(.38,0,1),(0,-1,0),(1.61,-.312,1.39),.16)


def together():
    return pair(.251,-1.312,1.454,(-.74,0,.65),(-1,0,-1),(.755,-1.25,1.34))


def cheeks():
    pose=pair(.837,-1.128,1.993,(.16,0,1),(-.55,1,0),(1.023,-1.267,1.33))
    pose['ik_l']['target']=(-.837,-1.151,1.993)  # the head is slightly off centre
    return pose


TESTS=[
 ('overhead',0,2,dict(jaw_open=.74,smile=1),dict(**cheer(),head=(-3,0,0))),
 ('cupped',5,3,dict(jaw_open=.62,look_y=.1),dict(**pair(.451,-1.347,1.78,(-.29,0,1),(-1,0,0),(.984,-1.21,1.15)),head=(13,0,0))),
 ('together',6,4,dict(look_y=.78),dict(**together())),
 ('hug',23,5,dict(blush=.4),dict(**pair(.538,-1.464,1.445,(-1,0,.34),(0,1,0),(1.165,-1.126,1.42)))),
 ('hips',-10,0,dict(brow_l=.8,brow_r=.8,brow_tilt_l=.91,brow_tilt_r=.91),dict(**pair(1.316,-.666,1.21,(-.61,-.39,-.55),(-1,.6,0),(1.67,-.37,1.51),.38))),
 ('cheeks',-8,0,dict(blush=.66,look_y=.94),dict(**cheeks(),head=(5,0,0))),
 ('hide',8,14,dict(blush=.72,blink_l=1,blink_r=1,eye_smile=.13,jaw_open=0),dict(**pair(.346,-1.397,1.834,(-.19,0,1),(0,1,0),(.962,-1.175,1.257)),head=(33,1,0))),
 ('offer',51,10,dict(smile=1,look_x=.95),dict(ik_r=dict(target=(.706,-1.511,1.54),fingers=(0,-1,.04),normal=(0,0,1),roll=1),root=(11,0,0),head=(-9,0,17))),
 ('point',-14,2,dict(jaw_open=.46),dict(ik_r=dict(target=(1.666,-.322,1.842),fingers=(1,0,.31),normal=(0,.75,-.58),elbow=(1.57,-.21,1.46)),point_r=1,head=(0,-4,19))),
 ('wave',9,2,dict(blink_l=1,eye_smile=1,smile=1),dict(ik_r=dict(target=(1.443,-.552,2.145),roll=.51,fingers=(.21,0,1),normal=(0,-1,0),elbow=(1.727,-.451,1.54)),head=(0,-7,6))),
 ('stride',47,5,dict(look_x=.92),dict(leg_l=(47,10),leg_r=(-38,9),arm_r=(15,45,18),arm_l=(17,-23,8),head=(1,0,12),tail=(0,14,-15))),
 ('run',-54,1,dict(jaw_open=.52,smile=1),dict(root=(14,0,0),leg_l=(-62,9),leg_r=(62,14),arm_l=(20,59,29),arm_r=(32,-45,5),head=(-8,3,-16),tail=(0,24,-17))),
 ('sit',24,11,dict(blush=.33),dict(leg_l=(88,7),leg_r=(88,7),arm_l=(19,32,5),arm_r=(19,32,5),head=(-5,4,13),tail=(0,6,2))),
 ('side-rest',-8,8,dict(blink_l=1,blink_r=1,eye_smile=.03,jaw_open=0),dict(root=(0,-90,0),arm_l=(20,61,34),arm_r=(23,32,29),leg_r=(26,5),head=(-4,2,0),tail=(0,3,-55))),
 ('prone',58,5,dict(jaw_open=.04),dict(root=(89,0,0),head=(-60,0,19),leg_l=(-12,8),leg_r=(-12,8),tail=(0,2,10),**pair(.672,-1.103,2.291,(0,0,1),(0,-1,0),(.985,-1.37,1.49))))
]
