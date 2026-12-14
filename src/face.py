"""Continuous portrait cage. Each aperture has the same ring count in all poses."""
from math import pi,sin,cos,sqrt,exp
from core import Surface, polar, oval, stroke, rectangle, mix, smooth, clamp, signed, D
from features import crown
import comics

# Measured meridians, in the 146 px/unit orthographic pattern. Keep the
# eyelid & lip chart in its bind coordinates; the entire head sits .123 lower.
# y on plate / cheek radius / forehead depth / occiput depth, without nose.
MERIDIANS=[(430,25,47,42),(428,52,85,74),(423,86,98,89),(417,114,109,95),
           (410,140,119,102),(400,155,131,115),(385,171,145,129),
           (365,185,154,144),(342,193,157,153),(316,196.5,150,156),
           (294,194,144,155),(270,189,137,150),(250,182,130,142),
           (230,175,120,131),(210,159,106,116),(190,139,86,95),
           (175,108,63,70),(165,68,42,48),(159,40,24,28),(156,9,6,6)]
PROFILE=[((683-y)/146,w/146,(front+back)/292,(back-front)/292) for y,w,front,back in MERIDIANS]

def section(z):
    P=PROFILE
    i=next((j for j in range(len(P)-1) if P[j+1][0]>=z),len(P)-2)
    a,b,c,d=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)]
    h=c[0]-b[0]; t=clamp((z-b[0])/h)
    width,depth,centre=(mix(b[k],c[k],smooth(t))+h*t*(1-t)*((1-t)*(c[k]-a[k])/(c[0]-a[0])-t*(d[k]-b[k])/(d[0]-b[0])) for k in range(1,4))
    # Fair the front meridian across the jaw in one pass. A quartic fit to
    # the approved section (under half a pattern pixel) removes the abrupt
    # change of curvature at y=385. Keep the width and occiput untouched.
    y=683-146*z
    if 339<y<422:
        v=(y-380)/40
        front=(147.81+v*(-23.546+v*(-17.76+v*(-2.814+.278*v))))/146
        delta=.5*(front-depth+centre)*smooth((y-339)/19)*smooth((422-y)/15)
        depth+=delta;centre-=delta
    return width,depth,centre

def muzzle(x,z,p):
    snout=.071*exp(-((z-2.562)/.186)**2-(x/.312)**2)
    puff=p['puff']
    # Carry a full puff down into the chin. Don't stack a second narrow
    # bump under the cheek just above the turn of the jaw.
    pad=(.012+.097*puff+.059*puff**4)*exp(-((z-2.42)/(.29+.16*puff**2))**2
                                          -((abs(x)-.563)/(.34+.092*puff**2))**2)
    return snout+pad

def skin(x,z,p):
    w,d,c=section(z)
    return c-d*max(.0,1-abs(x/w)**2.14)**(1/2.14)-muzzle(x,z,p)

def face(p,frame):
    s=Surface('Ivory','Ink','Throat','Gum'); s.lid_pile={}
    # Rectilinear chart on the front connects to a cylindrical chart around the back.
    zs=[PROFILE[0][0],1.749,1.761,1.79,1.834,1.855]+[1.875+.625*j/18 for j in range(18)]+[2.50+.44*j/16 for j in range(16)]+[2.94+.009*i for i in range(70)]+[3.569,3.577,3.584,3.591,3.597,3.602,3.605,3.608,PROFILE[-1][0]]
    a,b,c=6,24,40
    holes=[(-16,16,a,b),(-22,-5,b,c),(5,22,b,c)]
    def cut(x,z): return any(l<x<r and bot<z<top for l,r,bot,top in holes)
    grid={}; end=140
    for j,z in enumerate(zs):
        w,d,mid=section(z)
        for i in range(-40,end):
            if cut(i,j): continue
            if i<=40:
                x=w*i/50; y=mid-d*(1-abs(i/50)**2.14)**(1/2.14)-muzzle(x,z,p)
            else:
                theta=.908+(2*pi-2*.908)*(i-40)/(end-40)
                u,v=sin(theta),-cos(theta)
                k=(abs(u)**2.14+abs(v)**2.14)**(-1/2.14)
                x=w*u*k; y=mid+d*v*k-(muzzle(x,z,p) if v<0 else 0)
            nap=1-.86*exp(-(x/.161)**4-((z-2.557)/.117)**4) if i<=40 else 1
            if abs(x)>.76 and p['puff']:
                # Expand across most of the cheek, blending into the brow
                # and lower jaw instead of pinching at a narrow equator.
                width=.70+.758*sqrt(max(0,1-((z-2.465)/.723)**2))
                fill=smooth((z-1.813)/.36)*smooth((3.01-z)/.20)
                x+=x*p['puff']**4*smooth((abs(x)-.76)/.46)*fill*max(0,width/w-1)
            co,nap=crown(x,y,z) if z>2.94 else ((x,y,z),nap)
            grid[i,j]=s.point(co,nap)
            if i==-40: grid[end,j]=grid[i,j]
        for i in range(-40,end):
            if j and not cut(i+.5,j-.5): s.face([grid[i,j],grid[i+1,j],grid[i+1,j-1],grid[i,j-1]])
    s.face([grid[i,0] for i in range(-40,end)])
    s.face([grid[i,len(zs)-1] for i in range(-40,end)])
    lips(s,rectangle(grid,*holes[0]),p)
    for hole,side in zip(holes[1:],[-1,1]): lids(s,rectangle(grid,*hole),side,p,frame)
    # The upper grid boundary is shared with the socket patches. Taper it too:
    # long stray fibres there can reach over a raised lip corner in a laugh.
    for i,(x,y,z) in enumerate(s.verts):
        if y<-.8 and 2.29<z<2.58 and abs(x)<.39:
            d=((abs(x)-.233)/.128)**2+((z-2.436)/.117)**2
            s.nap[i]*=.08+.92*smooth(d)
        if y<-.8 and 2.51<z<2.94:
            r=sqrt(((abs(x)-.343)/.09)**2+((z-2.716)/.118)**2)
            s.nap[i]*=.18+.82*smooth((r-.93)/.595)
    bun=s.finish('Bun • skin, lids, lip rolls & mouth bag',sub=1,frame=frame)
    if 'concha' not in bun.data.attributes:
        # Moulded, shallow inner well. The occlusion mask is bound to the
        # deformed surface, so it turns with the ear rather than the camera.
        from features import arc,well
        wells=[]
        for x,y,z in s.verts:
            a,b=arc(-1 if x<0 else 1,0);u=x-a;v=z-b
            rim=.29+.71*smooth((v-u+.078)/.153)
            # The wider right bowl uses an analytic, object-space rim.
            wells.append(rim*smooth((1.19-well(x,z))/.69)*smooth((-y-.021)/.084) if x<0 else 0.)
        bun.data.attributes.new('concha','FLOAT','POINT').data.foreach_set('value',wells)
    # Store the long pile mask independently of the open-eye safety trim.
    for tag,side in [('l',-1),('r',1)]:
        name='lid_'+tag
        if name not in bun.data.attributes:
            attr=bun.data.attributes.new(name,'FLOAT','POINT')
            attr.data.foreach_set('value',[s.lid_pile.get(i,0) if x*side>0 else 0 for i,(x,y,z) in enumerate(s.verts)])
        group=D.node_groups.get('Nap / '+bun.name)
        if group and name in group.nodes:
            value=group.nodes[name].outputs[0]; value.default_value=smooth(p['blink_'+tag]*1.34)**.55
            if frame is not None: value.keyframe_insert('default_value',frame=frame)
    tongue(p,frame); accents(p,frame); moisture(p,frame)
    comics.eyes(p,frame,skin,eye_point)
    comics.marks(p,frame,skin,eye_point)


def inset(s,outer,boundary,p,count):
    prev=outer
    for i in range(1,count+1):
        t=i/count; row=[]
        for idx,(x,z) in zip(outer,boundary):
            u,y,v=s.verts[idx]; u=mix(u,x,t); v=mix(v,z,t)
            row.append(s.point((u,skin(u,v,p),v),1-.92*exp(-(u/.16)**4-((v-2.557)/.12)**4)))
        s.bridge(prev,row); prev=row
    return prev


def mouth_shape(t,p):
    """x, upper edge, lower edge, depth. Closed state is a *thin slit*, never a curve decal."""
    u,v=sin(t),cos(t); q=abs(u); a=p['jaw_open']; o=p['mouth_o']; f=p['frown']; smile=p['smile']
    w=mix(.188+.043*smile-.05*f,.091+.094*a**1.8,o)
    w=mix(w,.209,p['wail'])
    # Two lobes flow from the central peak to turned-up commissures.
    lobe=min(1,q/.953)
    arch=.065*(1-abs(2*lobe-1)**2.23)
    top=2.437-arch+(.047*smile-.046)*lobe**2+.057*u*p['smirk']
    top=mix(top,2.416-.084*q**1.55+.023*p['smirk']*u,f)
    spread=.418+.53*smooth(a*1.4)
    arc=sqrt(max(0,1-(q/spread)**2))
    open_wide=smooth((a-.44)/.55)
    arc=mix(arc,max(0,1-(q/spread)**2.86)**.408,open_wide)
    floor=2.437-(.36*a-.02*open_wide+.065*smooth(a*5))*arc
    bottom=mix(top,min(top,floor),1-smooth((q-spread+.13)/.14))
    # Centre the O at its equator rather than stretching only its lower half.
    height=.078+.106*a
    top=mix(top,2.404-height*(1-abs(v)),o)
    bottom=mix(bottom,2.404-height*(1+abs(v)),o)
    top=mix(top,2.29+.124*abs(v)**.8,p['wail'])
    bottom=mix(bottom,2.29-.237*abs(v)**.72+.04*(1-q*q)**3,p['wail'])
    # A pressed, off-centre lip. The far corner sags rather than curling into a hook.
    press=p['pout']; ridge=2.305+.04*u+.044*(1-u*u)-.012*u**3
    top=mix(top,ridge,press); bottom=mix(bottom,ridge,press)
    x=w*u+.046*press
    return x,top,bottom,skin(x,(top if v>=0 else bottom),p)


def lips(s,outer,p):
    angles=list(polar(len(outer))); shape=[mouth_shape(t,p) for t in angles]
    bound=[(.354*signed(sin(t),.74),2.382+(.112 if cos(t)>0 else .482)*signed(cos(t),.62)) for t in angles]
    prev=inset(s,outer,bound,p,4)
    # Keep sampling nearly uniform below the mouth even at the bind pose; otherwise
    # interpolated roots of the pile sink under the limit surface along the chin.
    landing=[]
    for t,(x,hi,lo,_) in zip(angles,shape):
        landing.append((x+.066*sin(t)**7,(hi if cos(t)>=0 else lo)+.056*clamp(cos(t)*2.9,-1,1)))
    prev=inset(s,prev,landing,p,12)
    for j in range(6):
        for i in prev:
            idx=i-j*len(prev)
            s.nap[idx]*=.31+.69*smooth(j/6)
    # Nested loops roll in from the fur, over the pigment ridge and around into the oral cavity.
    # r = half thickness; relief is positive OUT of the face.
    for r,relief,mat,nap in [(.052,.001,0,.36),(.044,.006,0,.15),(.036,.012,0,0),(.032,.025,1,0),(.022,.035,1,0),(.008,.032,1,0),(.0018,.019,1,0),(.001,.005,1,0),(.001,-.023,1,0),(.003,-.069,2,0),(.008,-.14,2,0)]:
        pts=[]
        for t,(x,top,bot,y) in zip(angles,shape):
            u,v=sin(t),cos(t); k=clamp(v*3.07,-1,1)
            z=(top if v>=0 else bot)+r*k
            x+=r*u*(.36*u**6+.64*sqrt(max(0,1-k*k)))
            pts.append((x,skin(x,z,p)-relief,z))
        row=s.ring(pts,nap); s.bridge(prev,row,mat); prev=row
    for scale in (.86,.46,.085):
        z0=2.35-.15*p['jaw_open']
        row=s.ring(((x*scale,-.905+.065*(1-scale),mix(z0,(hi if cos(t)>=0 else lo),scale)) for t,(x,hi,lo,y) in zip(angles,shape)),0)
        s.bridge(prev,row,2); prev=row
    s.face(prev,2)


def tongue(p,frame):
    s=Surface('Petal'); a=p['jaw_open']; o=p['mouth_o']; out=p['tongue']
    lo=mouth_shape(pi,p)[2]; r=clamp(.08+4*a+o)
    def fn(u,v,w):
        x=u*mix(.084+.09*a,.083+.061*a*a,o)*r
        z=lo+r*(.043+.046*a+.034*out)*w+.003+.026*out
        z-=.011*exp(-(u/.089)**2)*max(0,w)
        y=skin(x,z,p)+.089-.024*out+v*.068*r
        reach=p['tongue_out']
        x=mix(x,.122*u*(1+.085*w),reach)
        z=mix(z,2.236+.174*w,reach)
        # Upper half rolls back into the bag; only the soft tip folds over the lip.
        y=mix(y,skin(x,z,p)-.081+.051*v+.248*smooth((w+.29)/1.24)
              +.021*exp(-(u/.087)**2)*smooth((w+.7)/.56),reach)
        return x,y,z
    oval(s,fn,52,28); s.finish('Tongue • cleft',frame=frame)


def eye_point(side,p):
    return side*.343+.096*(p['look_x']-.5),2.716+(.086-.042*p['wide'])*(p['look_y']-.5)

def lids(s,outer,side,p,frame):
    x0,z0=eye_point(side,p); tag='l' if side<0 else 'r'; blink=p['blink_'+tag]
    lift=p['eye_smile']; wide=p['wide']*(1-blink)
    rx,rz=.09+.046*wide,.092+.045*wide
    effect=comics.mode(p); covered=effect in ('squeeze','spin','hearts')
    # Retract the eyeball on a squeeze so the closed lid flows into the cheek.
    def surface(x,z): return skin(x,z,p)+.024+.069*blink**2
    eye=Surface('Onyx','Glint')
    oval(eye,lambda x,y,z:(x0+rx*x,surface(x0+rx*x,z0+rz*z)+.062*y,z0+rz*z),52,32)
    # The two catches lie on the curved cornea, behind the moving lids.
    # Place the white flecks in the *gaps* around the star inlay, not
    # behind its enamel, and keep them on the actual curved eyeball.
    catches=[(-.288,.335,.12+.194*p['gleam']),(.338,-.206,.055+.099*p['gleam'])]
    if effect=='stars':catches=[(-.449,.526,.185),(.568,-.321,.115)]
    for u,v,r in catches:
        def catch(a,b,c):
            X=u+r*a; Z=v+r*c*rx/rz; x=x0+X*rx; z=z0+Z*rz
            return x,surface(x,z)-.062*sqrt(max(0,1-X*X-Z*Z))-.001+.0027*b,z
        oval(eye,catch,24,12,1)
    if covered: eye.verts=[(x,y+.146,z) for x,y,z in eye.verts]
    eye.finish('Eye.'+tag+' • cabochon',frame=frame)
    angles=list(polar(len(outer)))
    prev=inset(s,outer,[(x0+(.152+.039*wide)*sin(t),z0+(.177+.025*wide)*cos(t)) for t in angles],p,4)
    # Independent upper/lower lids slide on an offset ellipsoid. A variable-width
    # dark waterline becomes the curved eye stroke as the lids close.
    for k,elev,ink,nap in [(1.39,0,0,1),(1.18,.002,0,1),(1.05,.005,0,.55),(.986,.008,0,.31),(.82,.009,0,.23),(.53,.009,0,.21),(.27,.008,0,.13),(.09,.007,0,.06),(0,.007,0,0),(-.34,.012,1,0),(-.79,.011,1,0),(-1,.005,1,0),(-1,-.012,1,0)]:
        pts=[]
        for t in angles:
            u,v=sin(t),cos(t); sign=1 if v>=0 else -1
            thick=.006+.034*blink**3
            mid=(lift-.5)*1.31*(1-u*u)-.22*(1-blink)*abs(v)
            edge=.895*v*(1-blink)+mid*blink
            q=min(1,abs(v)*4.3)
            if k>=1:
                scale=1-.13*wide*smooth((k-1.05)/.34)
                a,b=k*u*scale,k*v*scale
            else:
                a=u*(.916+.101*max(0,k))
                b=mix(edge,1.012*v,max(0,k))+sign*q*thick/rz*max(0,1+k)*(1-max(k,0))
            # Spread the lid margins laterally on a squeeze. Draw the end radius
            # with both lids, avoiding a razor-sharp point or a second stroke.
            fade=smooth((blink-.62)/.38)
            cap=abs(v)*3.2
            arc_x=u*(1.36+.218*max(0,1-cap**2)**.5*max(0,1-abs(k)))
            a=mix(a,arc_x+u*.19*max(0,k),fade)
            x=x0+a*rx; z=z0+b*rz
            if covered:
                shrink=.989*(1-smooth(k/1.39))
                x=mix(x,x0-(.081*side if effect=='squeeze' else 0),shrink)
                z=mix(z,z0,shrink)
            socket=(1-blink)**2*(.014*exp(-((k-.83)/.285)**2)-.009*exp(-((k-1.17)/.21)**2))
            y=min(skin(x,z,p)+socket,surface(x,z)-.062*sqrt(max(0,1-a*a-b*b)))-elev
            if ink: y-=.041*blink**2
            if covered: y=skin(x,z,p)+.012*shrink
            pts.append((x,y,z))
        row=s.ring(pts,nap); s.bridge(prev,row,ink); prev=row
        if k>0:
            for idx in row: s.lid_pile[idx]=smooth(k/.46)


def accents(p,frame):
    s=Surface('Ink'); o=max(p['mouth_o'],p['pout'])
    link=[]
    for i in range(9):
        z=mix(2.503,mouth_shape(0,p)[1]+.006,i/8)
        z=mix(z,2.52,smooth(o))
        link.append((0,skin(0,z,p)-.021+.023*smooth(o),z))
    stroke(s,link,.0275)
    for side,tag in [(-1,'l'),(1,'r')]:
        amt=p['brow_'+tag]; slope=p['brow_tilt_'+tag]-.5; ht=p['brow_height_'+tag]-.5
        path=[]
        for i in range(17):
            t=i/8-1; x=side*(.354+.14*t)
            z=2.912+(.32 if ht>0 else .154)*ht+.167*t*slope+.137*(p['brow_arch']-.5)*(1-t*t)
            x=mix(.354*side,x,.37+.63*amt)
            path.append((x,skin(x,z,p)+.025-.05*smooth(amt*1.85)-.008*amt,z))
        stroke(s,path,.002+.035*amt)
    s.finish('Philtrum & brows',frame=frame)


def moisture(p,frame):
    s=Surface('Rain'); a=p['tear']; r=.01+.99*a
    for side,tag in [(-1,'l'),(1,'r')]:
        x0,z0=eye_point(side,p); z0-=.099-.052*p['blink_'+tag]
        def drop(u,v,w):
            x=x0+side*.099*r+.057*u*r*(1-.34*w)
            z=z0-.111*r+.084*w*r
            return x,skin(x,z,p)+.052-.104*smooth(a*2)+.044*v*r,z
        def pool(u,v,w):
            x=x0+side*.028+.101*u*r; z=z0+.024*w*r+.019*u*u*r
            return x,skin(x,z,p)+.042-.091*smooth(a*2)+.027*v*r,z
        oval(s,drop,28,18); oval(s,pool,28,16)
    s.finish('Tear film & drops',frame=frame)
    for mat in ('Ivory','Fleece','Porcelain'):
        if mat not in D.materials or 'Blush' not in D.materials[mat].node_tree.nodes: continue
        amount=D.materials[mat].node_tree.nodes['Blush'].inputs[1]
        amount.default_value=p['blush']
        if frame is not None: amount.keyframe_insert('default_value',frame=frame)
