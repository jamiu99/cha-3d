"""Power • 2D double curl gag. Local to shot 10; no change to limb lengths."""
from clay import *
import math
import nap,cha,arms,poses


def plush(s):
    ob=shape(s,sub=1)
    if D.objects[A]['Vinyl']:return ob
    nap.attach(ob,44000,.026,.00112)
    # Move only this shot's extra fleece to Story for clean teardown.
    for pile in ob.children:
        for collection in list(pile.users_collection):collection.objects.unlink(pile)
        D.collections[COL].objects.link(pile)
    return ob


def flex(tag):
    skin=D.objects['Forearm.'+tag].data
    _,centres=arms.measure(tag,False)
    sleeve=Surface('Ivory');last=None
    for j,c in enumerate(centres):
        t=j/(arms.RINGS-1)
        # Symmetric radial growth preserves all 33 centroids. No scaling of
        # the paw; its final 14 rings and entire dome are the original model.
        swell=1+.76*sin(pi*smooth(t/.636))**.83
        pts=[]
        for v in skin.vertices[j*arms.SIDES:(j+1)*arms.SIDES]:
            v.co=c+(v.co-c)*swell;pts.append(v.co.copy())
        if j<=16:
            row=sleeve.ring(pts,1-smooth((j-12)/4))
            if last:sleeve.bridge(last,row)
            last=row
    skin.update()
    # Only roots for the area previously under fabric. Hide the emitter, not
    # its child, to avoid rendering coplanar layers over the solid arm.
    emitter=plush(sleeve);emitter.hide_render=True;emitter['unframed']=True
    # An outward-facing plush deltoid, centred over the upper half of the curl.
    side=1 if tag=='r' else -1
    dome=Surface('Ivory');cx=1.391;cz=1.542
    oval(dome,lambda x,y,z:(side*(cx+.453*x),-.519+.449*y,cz+.432*z),56,32)
    plush(dome)['deltoid']=tag
    pts=[]
    for j in range(17):
        t=j/16;u=-.571+.763*t;v=-.323+.147*sin(pi*t)-.15*t
        pts.append((side*(cx+.453*u),-.519-.449*sqrt(1-u*u-v*v)-.026,cz+.432*v))
    tube(pts,[.018+.021*sin(pi*j/16) for j in range(17)],'Ink')


def chest():
    def cross(z):
        # Taper above the waistband like the jersey. The upper chest adds
        # mass across the collarbones, not to the sides of the waist.
        h=z-.61
        return 1.167-.225*h+.097*exp(-((z-1.56)/.231)**2),.855-.065*h-.092*h*h
    def centre(z):return -.034*(1-smooth((z-.98)/.79))
    def front(x,z):
        w,d=cross(z);u=abs(x)
        y=centre(z)-d*max(0,1-(x/w)**2)**.5
        pec=exp(-((u-.474)/.5)**4-((z-1.603)/.256)**4)
        blocks=sum(exp(-((u-.246)/.245)**4-((z-h+.07*u)/.126)**2) for h in (.778,1.004,1.235))
        pad=.274*pec+.087*blocks-.049*exp(-(x/.074)**2-((z-1.37)/.606)**4)
        return y-smooth((z-.655)/.112)*pad*smooth((w-u)/.152)
    s=Surface('Ivory');last=None
    for j in range(77):
        z=.611+1.363*j/76;w,d=cross(z)
        def pt(a):
            x=w*sin(a)
            return x,front(x,z) if cos(a)>0 else centre(z)-d*cos(a),z
        row=s.ring(pt(a) for a in polar(148))
        for i in row:
            x,y,_=s.verts[i]
            if y<-.52:
                sternum=exp(-(x/.085)**2-((z-1.26)/.529)**4)
                edges=sum(exp(-((z-h+.058*abs(x))/.046)**2-(x/.497)**4) for h in (.892,1.113,1.351))
                s.shade[i]=.188*sternum+.148*edges
        if last:s.bridge(last,row)
        else:s.face(row)
        last=row
    s.face(row);plush(s)
    for sign in (-1,1):
        for h in (.827,1.036,1.245):
            pts=[]
            for j in range(12):
                x=sign*(.123+.024*j);z=h-.084*j/11+.014*sin(pi*j/11)
                pts.append((x,front(x,z)-.026,z))
            tube(pts,.034,'Ink')
        pts=[]
        for j in range(20):
            x=sign*(.169+.032*j);z=1.442-.043*sin(j*pi/19)+.044*j/19
            pts.append((x,front(x,z)-.036,z))
        tube(pts,[.018+.019*sin(j*pi/19) for j in range(20)],'Ink')


def shorts():
    g=group(label='Mint gym shorts')
    # Cut the shorts pattern from the posed hip cage. The last seven sole
    # rings on each side are left out; sew the hems on the actual cut loops.
    import bmesh
    bm=bmesh.new();bm.from_mesh(D.objects['Hip • seamless feet'].data);bm.normal_update()
    rings=16;around=100;first=len(bm.verts)-2*rings*around
    bm.verts.ensure_lookup_table();remove=[]
    for v in bm.verts:
        v.co+=.049*v.normal
        if v.index>=first and ((v.index-first)//around)%rings>=9:remove.append(v)
    for k in (0,1):
        start=first+(k*rings+8)*around
        pts=[bm.verts[start+j].co.copy() for j in range(around)]
        tube(pts,.029,'Piping',g,axis=(0,0,1),loop=True)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,.652),plane_no=(0,0,1),clear_outer=True)
    for v in bm.verts:
        x,y,z=v.co
        if z>.458:
            t=smooth((z-.458)/.187);a=math.atan2(x/1.18,-(y+.012)/.87)
            v.co.x=mix(x,1.19*sin(a),t);v.co.y=mix(y,-.035-.902*cos(a),t)
    bm.verts.index_update();s=Surface('Gym knit')
    for v in bm.verts:s.point(v.co)
    for f in bm.faces:s.face([v.index for v in f.verts])
    bm.free();shape(s,parent=g)
    for h,r in [(.563,.054),(.642,.043)]:
        tube([(1.226*sin(t),-.023-.924*cos(t),h+.021*sin(t)**2) for t in polar(96)],r,'Piping',g,axis=(0,0,1),loop=True)
    for side in (-1,1):
        tube([(0,-.972,.588),(.134*side,-.997,.696),(.204*side,-.99,.632),(.185*side,-.984,.563),(0,-.992,.594),(.088*side,-.937,.444)],.022,'Snow',g)


def power():
    cha.set_expression('sly',blink_l=.06,blink_r=.04,look_x=.54,smile=1,smirk=.71,brow_height_r=.681,blush=.28,jaw_open=.397,tongue=.92)
    cha.set_pose(head=(-5,-2,0),leg_l=(3,10),leg_r=(-3,10),**poses.pair(1.357,-.733,1.196,(-.346,0,-1),(0,-1,0),(2.327,-.157,1.899),.42))
    for ob in D.collections['30   /   Jersey'].objects:conceal(ob)
    D.objects['Head'].location.z+=.122
    bpy.context.view_layer.update()
    for tag in 'lr':flex(tag)
    chest();shorts()
    ball((0,0,1.84),(.91,.747,.27),'Ivory')
    for d in (-1,1):
        spark((d*1.815,-.34,2.378),.183,'Lemon',(0,13,0));spark((d*1.595,-.37,2.617),.092,'Spring')
        for j in range(2):line((d*1.91,-.39,1.589+j*.234),(d*(2.118-.03*j),-.384,1.616+j*.344),.036,'Mango')
    return dict(az=-10,pitch=0)
