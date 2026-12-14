"""08 — draped duvet with filled diamond cells, rolled cuff and pillow welt.
The cloth is sampled in bed coordinates; the animated heave acts on the filling,
not on the corners resting on the bed. No time-dependent cloth simulation.
"""
from clay import *


def linen():
    for name in ('Duvet','Seafoam','Linen'):
        bs=D.materials[name].node_tree.nodes['Principled BSDF']
        bs.inputs['Roughness'].default_value=.94
        bs.inputs['Sheen Weight'].default_value=.41
        bs.inputs['Coat Weight'].default_value=0
        bs.inputs['Specular IOR Level'].default_value=.14


def cushion(fn,mat,n,m,parent):
    # Face and reverse share a sewn perimeter; a rolled edge, not a slab.
    s=Surface(mat);rim={}
    for side in (1,-1):
        last=None
        for j in range(m+1):
            row=[]
            for i in range(n+1):
                if (i,j) in rim:k=rim[i,j]
                else:
                    k=s.point(fn(2*i/n-1,2*j/m-1,side))
                    if i in (0,n) or j in (0,m):rim[i,j]=k
                row.append(k)
            if last:s.bridge(last,row,closed=False)
            last=row
    return shape(s,parent=parent)


def edging(fn,r,mat,g):
    path=[]
    for edge in range(4):
        for i in range(60):
            t=i/30-1;u,v=[(t,-1),(1,t),(-t,1),(-1,-t)][edge]
            path.append(fn(u,v,1))
    tube(path,r,mat,g,loop=True,n=8)


def back_surface():
    # Work in bed space so a tipped head actually leaves a matching hollow
    # in the pillow. Include the back of the neck, not just an oval proxy.
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    root=D.objects[A].matrix_world.inverted();targets=[]
    for name in ('Bun •','Mint •'):
        o=next(o for o in D.objects if o.name.startswith(name));m=root@o.matrix_world
        targets.append((BVHTree.FromObject(o,dg),m,m.inverted()))
    def depth(x,z):
        p=V((x,3,z));edge=0
        for tree,m,inv in targets:
            hit=tree.ray_cast(inv@p,inv.to_3x3()@V((0,-1,0)))[0]
            if hit is not None:edge=max(edge,(m@hit).y)
        return edge
    return depth


def bedding(breath):
    linen();back=back_surface()
    g=group((0,1.067,2.793),(0,-5,0),label='Pressed pillow')
    axes=g.rotation_euler.to_matrix()
    def pillow(u,v,side):
        x=1.803*u*(1-.034*v*v+.012*v**6-.052*(u*v)**12)
        z=1.242*v*(1-.07*u*u+.077*u**6-.073*(u*v)**12)
        loft=max(0,(1-u*u)*(1-v*v))**.407
        rim=.066*cos(5*u+2*v)+.09*u*u*v*v
        # Centre sinks under the head, recovered down stands up around it.
        dent=exp(-((x/1.258)**2+(z/.947)**2)**2)
        folds=.068*cos(27*v+abs(u)*4)*abs(u)**5+.064*sin(32*u+5*v)*v**6
        y=rim+loft*(-.822+.913*dent+folds)
        at=g.location+axes@V((x,0,z))
        limit=back(at.x,at.z)-g.location.y+.036
        y=.5*(y+limit+sqrt((y-limit)**2+.0036))
        return x,y if side>0 else max(y+.162*loft,rim+.451*loft),z
    cushion(pillow,'Linen',86,68,g);edging(pillow,.024,'Snow',g)
    def top(u):return 1.405-.245*u*u+.056*cos(6*u)-.018*cos(11*u)
    def base(u):return -1.137+.229*u*u+.52*u**4-.051*breath*(1-u**4)-.116*exp(-(u/.312)**6)
    def quilt(u,v,side):
        w=(v+1)*.5
        x=u*(1.536+.139*(1-w)-.061*v**6+.026*sin(7*v+u))
        z=mix(-.438+.087*cos(6*u)+.065*cos(10*u)-.053*u*u,top(u),w)
        z-=.079*(1-w)*cos(4*u+.418)*abs(v)**2
        # Droop down both sides and round the feet. Long folds are gathered
        # at the grips; shorter stitching compresses the down on two biases.
        # Raise the centre off the round belly, then let the puff taper
        # into the gripped cuff. The underside rides over both knees.
        dome=exp(-((x/1.15)**2+((z-.72)/.76)**2)**1.56)
        y=base(u)+.282*(1-w)**4+.07*abs(u)**6+.018*sin(5*v+3*u)
        y-=((.418+.043*breath)*dome+.073*(1-u*u))*(1-smooth((w-.656)/.261))
        s=.95*z+.056*cos(x*3)+.023*sin(6*z)
        a,b=[abs(sin(pi*(s+d*x+.121)/.908)) for d in (-1,1)]
        tuft=(a*b)**.55
        wave=.052*cos(13*x+4*v)*abs(u)**1.64+.041*sin(9*x-3*v)
        gather=.094*exp(-((abs(u)-.51+.112*(1-w))/.059)**2)*w**2
        loft=max(0,(1-u**8)*(1-v**8))**.39
        depth=(.092+.121*tuft-.037*(1-a*b)**9+wave-gather)*(1-.594*smooth((w-.789)/.106))
        y+=loft*(-depth if side>0 else .064*(1-smooth((w-.68)/.265)))
        return x,y,z
    cushion(quilt,'Duvet',132,100,A);edging(quilt,.023,'Piping',A)
    # Turn back a strip of the lining along the same curved upper edge.
    def cuff(u,v,side):
        x=u*(1.529-.041*v*v)
        z=top(u)-.061+.157*v+.018*sin(7*u+2*v)
        loft=max(0,(1-u**12)*(1-v*v))**.47
        y=base(u)-.096+.026*v+.034*cos(11*u)+.013*sin(16*u+2*v)-side*.152*loft-.149*smooth(-v)
        return x,y,z
    cushion(cuff,'Seafoam',94,22,A)
    tube([V(cuff(j/48-1,-.819,1))+V((0,-.004,0)) for j in range(97)],.012,'Snow',n=8)
