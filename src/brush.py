"""A tilted pear-shaped brush. Two rounded ink bars pass through the coat,
so that markings on the two flanks are registered in the same local frame."""
from math import cos,sin,pi,sqrt,exp
from core import Surface,polar,smooth,mix,clamp
from body import GROUP,TAIL_ROOT
from palette import solid


def create():
    solid('Band',(.004,.0036,.0032),.86,.125)
    solid('Sable',(.009,.008,.0068),.79,.165)
    s=Surface('Ivory','Band')
    # Ring chart along the brush; preserve round ends of the markings by shaping
    # the longitudinal boundary loops, rather than applying a projected decal.
    marks=(1.365,1.714)
    n=168
    def knot(v,t):
        z=sin(t)
        tilt=smooth((v-.23)/.85)*(1-smooth((v-1.93)/.42))
        h=(-.145*z+.039*z*z)*tilt
        for m in marks:
            p=(v-m)/.063
            if abs(p)<1.86:
                a=clamp((abs(z)-.31)/.118)
                cap=(1-sqrt(1-a*a))*(1-smooth((abs(z)-.433)/.125))
                h-=.063*p*(1-smooth((abs(p)-1)/.86))*cap*.91
        r=v+h
        bulb=sqrt(max(.001,1-((r-1.745)/.699)**2))
        # The proximal cap is round and embedded, not a flat cut at the
        # hip surface. Meet the original brush before the first stripe.
        socket=1-smooth((r-.03)/1.18)
        b=mix(.205+.104*r+.238*smooth((r-.32)/1.403),.409+.049*r*r+.006*r**3,
              1-smooth((r-.88)/.43))
        if r<.085:b*=sqrt(1-((r-.085)/.47)**2)
        if r>1.745:b=.625*bulb
        y=-b*.936*cos(t)
        return (-.90*r+.356*y,TAIL_ROOT[1]-.068+.373*r+.93*y-.034*socket,
                TAIL_ROOT[2]+.005-.065*sin(r*1.91)+.009*r+.895*b*z-.021*socket)
    grid=[-.384,-.375,-.35,-.307,-.246,-.174,-.09,.0,.087,.19,.34,.5,.65,.8,.94,1.05,1.14,1.21]
    for m in marks: grid.extend([m+k*.0315 for k in range(-4,5)])
    grid.extend([1.904,1.966,2.022,2.078,2.13,2.18,2.23,2.27,2.311,2.35,2.38,2.405,2.425,2.437,2.442])
    prev=None
    for v in grid:
        row=s.ring(knot(v,t) for t in polar(n))
        if prev is None: s.face(row)
        else:
            for i in range(n):
                j=(i+1)%n
                ink=any(abs((v+old)/2-m)<.063 for m in marks) and abs(sin(2*pi*(i+.5)/n))<.44
                s.face((prev[i],prev[j],row[j],row[i]),int(ink))
        prev=row; old=v
    s.face(row)
    s.finish('Brush • two bands',GROUP,'Tail',sub=1)
