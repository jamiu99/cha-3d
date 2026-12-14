import { Vector3 as V, Quaternion as Q, Matrix4, Matrix3 } from 'three'

export const actions = {idle:'站立', wave:'挥手', jump:'蹦跳', bow:'鞠躬', cheeks:'捧脸', run:'奔跑', sit:'坐下', dance:'扭一扭'}
export const tau = 2*Math.PI, rad = Math.PI/180
const {sin, cos, PI} = Math
export const clamp = (x, l=0, h=1) => Math.max(l, Math.min(h,x))
export const smooth = x => (x=clamp(x), x*x*(3-2*x))
export const mix = (x,y,t) => x+(y-x)*t
const step = (x,a,b) => smooth((x-a)/(b-a))
const bell = (x,a,b,c,d) => step(x,a,b)*step(x,d,c)

// +Z is the chord (or fingertips); +Y is the elbow pole (or palm normal).
function axes(side, [x,y,z], [a,b,c]) {
  const aim = new V(side*x,y,z).normalize()
  const across = new V(side*a,b,c).cross(aim).normalize()
  return new Q().setFromRotationMatrix(new Matrix4().makeBasis(across, aim.clone().cross(across), aim))
}
function arm(side, aim, bend, curve, fingers=aim, palm=[.38,-1,0], roll=0,tuck=0) {
  return {side,direction:axes(side,aim,bend), hand:axes(side,fingers,palm), curve,roll,tuck}
}
// Slide the paw out of its recessed socket before turning it forward.
// A direct slerp to a bow would sweep the paw through the hem.
function tweenArm(a,b,t) {
  if(a.tuck<b.tuck)return tweenArm(b,a,1-t)
  const delta=a.tuck-b.tuck, lift=t/(1-.40*delta)
  const turn=(t-.29*delta)/(1-.29*delta), s=mix(t,smooth(turn),delta)
  const roll=clamp((t-.15*delta)/(1-.15*delta))
  return {side:a.side,direction:a.direction.clone().slerp(b.direction,s),hand:a.hand.clone().slerp(b.hand,s),
    curve:mix(a.curve,b.curve,s),roll:mix(a.roll,b.roll,roll),tuck:mix(a.tuck,b.tuck,clamp(lift))}
}

// Sample the circular arc at equal angular intervals. Quaternion interpolation
// moves its frame, never a single endpoint or skin vertex. Each segment has
// length (L/N)*sinc(curve/N), independent of azimuth, roll and pose weights.
export function solveArm(rig, side, a, belly) {
  const start = new V(...rig.arm.start)
  start.lerp(new V(...rig.arm.socket),a.tuck)
  start.addScaledVector(new V(...rig.arm.roll), a.roll)
  start.x+=.145*sin(PI*a.roll) // arms.shoulder rolls around the chest
  // Keep the anchor under the yoke while rolling out to the front.
  const release=sin(PI*a.tuck)*smooth(a.roll/.16)
  start.y+=.077*release;start.z-=.046*release
  start.x *= side
  // Recessed socket → palm in arms.fk, sinc(curve) = chord / .985.
  const direction=a.tuck?a.direction.clone().slerp(axes(side,[.849,.061,-.494],[.638,-.189,-.173]),a.tuck):a.direction
  const chord = new V(0,0,1).applyQuaternion(direction)
  const bend = new V(0,1,0).applyQuaternion(direction)
  const angle = mix(a.curve,.07181936,a.tuck), radius = rig.arm.length/(2*angle)
  const path = [], frames = [], N=rig.arm.rings-1
  for(let j=0; j<=N; j++) {
    const theta = (j*2/N-1)*angle
    path.push(start.clone().addScaledVector(chord, radius*(sin(theta)+sin(angle)))
      .addScaledVector(bend, radius*(cos(theta)-cos(angle))))
    const tangent=theta+(j===0?1:j===N?-1:0)*angle/N
    frames.push(direction.clone().multiply(new Q().setFromAxisAngle(X,tangent)))
  }
  // Transport palm width back from the terminal tangent, as in arms.sweep.
  // Only roll about that tangent survives; the dome can never kink at the wrist.
  const gripZ=Z.clone().applyQuaternion(a.hand)
  const tip=Z.clone().applyQuaternion(frames[N])
  const aligned=new Q().setFromUnitVectors(gripZ,tip).multiply(a.hand)
  const twist=frames[N].clone().invert().multiply(aligned)
  for(const frame of frames) frame.multiply(twist)
  // The arm and its shoulder may glide together along the shirt. Solve for
  // one translation outside the rounded torso, never scale individual rings.
  const slide=new V(side*(1-a.roll),-.14-.86*a.roll,0).normalize()
  let offset=0
  for(let j=14;j<=N;j++) {
    const {x,y,z}=path[j]
    // Inflate the tapered panel by the local limb radius at the moving
    // edge of the cuff. The resting upper arm is recessed under the yoke.
    const h=clamp(z-.605,0,1.2),s=belly?.at(z)
    const r=.23+.069*smooth((j/N-.57)/.43)-.07*(1-smooth((j-14)/4))
    const rx=(1.186-.242*h+.03*sin(PI*h))*(s?.sx??1)+r
    const ry=(.904-.058*h-.125*h*h)*(s?.sy??1)+r
    const X=(x-(s?.x??0))/rx,Y=(y-.004-.023*h-(s?.y??0))/ry,dx=slide.x/rx,dy=slide.y/ry
    const b=X*dx+Y*dy, c=1-X*X-Y*Y
    const visible=smooth((j-11-11*a.tuck)/3)
    if(c>0) offset=Math.max(offset,visible*c/(b+Math.sqrt(b*b+c*(dx*dx+dy*dy))))
  }
  const lift=smooth((path[22].z-1.47)/.30)*(1-smooth((a.roll-.30)/.24))*(1-smooth(a.tuck))
  for(const point of path)point.addScaledVector(slide,offset*smooth((1-a.tuck)*3)+.124*lift)
  const chord16=path[16].clone().sub(path[0]).normalize()
  const axis=new V(...rig.arm.axis);axis.x*=side;axis.normalize()
  // Preserve the top of the cloth as the armhole moves around the chest.
  const azimuth=Math.atan2(chord16.y,side*chord16.x)-Math.atan2(axis.y,side*axis.x)
  const yaw=new Q().setFromAxisAngle(Z,side*azimuth)
  const sleeve=new Q().setFromUnitVectors(axis.applyQuaternion(yaw),chord16).multiply(yaw)
  return {path,frames,sleeve,tuck:a.tuck}
}
const X = new V(1,0,0), Y = new V(0,1,0), Z = new V(0,0,1)

// Find the front of the *posed* cheek within the projected paw, including
// puffed expressions and pointer-driven head turns. Cover the arc with slightly
// overlapping spheres and keep a short nap allowance between the hard skins.
export function clearCheek({path},head,bind,skull) {
  const pad=.016, probes=[]
  for(let j=path.length-1;j>=14;j-=3) {
    const c=path[j]
    if(c.z>1.37 && c.y<-.44) probes.push({c,r:(j===path.length-1?.266:.252)+pad})
  }
  if(!probes.length) return
  const e=head.elements
  let shift=0
  for(let j=0;j<skull.length;j+=3) {
    const u=skull[j],v=skull[j+1],w=skull[j+2]-bind[2]
    if(v>.16 || w>.68)continue
    const x=e[0]*u+e[4]*v+e[8]*w+e[12], z=e[2]*u+e[6]*v+e[10]*w+e[14]
    for(let k=0;k<probes.length;k++) {
      const {c,r}=probes[k], d=r*r-(c.x-x)**2-(c.z-z)**2
      if(d>0)shift=Math.max(shift,c.y-(e[1]*u+e[5]*v+e[9]*w+e[13])+Math.sqrt(d))
    }
  }
  if(shift>0) for(const c of path)c.y-=shift
}

// One mesh. Last arc frame carries both the palm equator and every dome ring.
export function skinArm(xyz,{section,stride},{path,frames},flow) {
  const v=new V(), along=new V()
  for(let i=0; i<path.length; i++) {
    const end=i===path.length-1?xyz.length:(i+1)*stride
    if(flow) along.copy(Z).applyQuaternion(frames[i])
    for(let j=i*stride; j<end; j+=3) {
      v.fromArray(section,j).applyQuaternion(frames[i]).add(path[i]).toArray(xyz,j)
      if(flow) along.toArray(flow,j)
    }
  }
}

// The new bind sleeve is already curved. Undo its bend ring by ring, then
// carry both the rolled cuff and its stitch tracks on the posed arm arc.
export function fitSleeve(rig,side,[cloth,thread]) {
  const origin=new V(...rig.arm.start),axis=new V(...rig.arm.axis)
  origin.x*=side;axis.x*=side;axis.normalize()
  const rest=solveArm(rig,side,pose('idle',0)[side<0?'l':'r'])
  // Blender uses shortest-arc rotation on the saved sleeve.
  const saved=new Q().setFromUnitVectors(axis,rest.path[16].clone().sub(rest.path[0]).normalize())
  const v=new V(),c=new V(),tangent=new V(),rot=new Q(),matrix=new Matrix4(),r=new Matrix3()
  function place({path,sleeve},k) {
    const j=Math.floor(k),s=k-j
    c.copy(path[j]).lerp(path[j+1],s)
    tangent.subVectors(path[j+1],path[j-1]).lerp(v.subVectors(path[j+2],path[j]),s).normalize()
    v.copy(axis).applyQuaternion(sleeve)
    rot.setFromUnitVectors(v,tangent).multiply(sleeve)
  }
  const rows=[]
  function row({xyz},first,count,u) {
    const k=u*(rig.arm.rings-1)/rig.arm.length
    place(rest,k*1.833)
    const inv=rot.clone().invert(),local=new Float32Array(3*count)
    for(let i=0;i<local.length;i+=3) {
      v.fromArray(xyz,3*first+i).sub(origin).applyQuaternion(saved).add(rest.path[0])
      v.sub(c).applyQuaternion(inv).toArray(local,i)
    }
    rows.push({xyz,first,k,local})
  }
  ;[.33,.361,.375,.383,.39,.416,.452,.463,.466,.461,.43,.40].forEach((u,i)=>row(cloth,64*(i+6),64,u))
  const n=thread.xyz.length/6
  row(thread,0,n,.379);row(thread,n,n,.409)
  return joint=>{
    for(const {xyz,first,k,local} of rows) {
      place(joint,k*mix(1.137,1.833,joint.tuck))
      r.setFromMatrix4(matrix.makeRotationFromQuaternion(rot))
      for(let i=0;i<local.length;i+=3)v.fromArray(local,i).applyMatrix3(r).add(c).toArray(xyz,3*first+i)
    }
    thread.update()
  }
}

export function tween(a,b,t) {
  if(t>=1) return b
  const p={}
  for(const k in b) p[k] = k==='l'||k==='r' ? tweenArm(a[k],b[k],t) : mix(a[k],b[k],t)
  return p
}

// Blend to a fixed entry pose. A moving endpoint can cross 180° mid-slerp
// and silently swap the rotation arc, especially between a wave and a run.
export const entryTime=.78
export function enter(from,action,elapsed) {
  if(elapsed>=entryTime) return pose(action,elapsed-entryTime)
  return tween(from,pose(action,0),smooth(elapsed/entryTime))
}

// Angles in degrees, heights in rig units, t in seconds. Each loop has its own
// timing so that the backswing, landing and follow-through don't coincide.
export function pose(action,t) {
  const p={nod:0,tilt:0,turn:0, lean:0,sway:0,twist:0, x:0,y:0,z:0, tail:0, kickL:0,kickR:0, focus:0,
    seat:0,heave:0,surge:0,lag:0}
  const rest = s => arm(s,[.815,-.23,-.49],[.88,.28,-.24],.82,[-.085,-.48,-.88],[.38,-1,0],0,1)
  p.l=rest(-1); p.r=rest(1)
  const both = f => {p.l=f(-1); p.r=f(1)}
  switch(action) {
    case 'wave': {
      const u=t%3.36, up=bell(u,0,.81,2.46,3.31), pull=bell(u,0,.14,.15,.42)
      const swing=sin((u-.47)*tau/1.02), lag=sin((u-.57)*tau/1.02)
      const high=arm(1,[.74+.16*swing,-.49,.414-.12*swing],[.94,.14,-.66],.86+.13*lag,[.09,-.08,1],[.06,-1,.06],.1)
      p.r=tweenArm(rest(1),high,up)
      p.r.hand.premultiply(new Q().setFromAxisAngle(Y,.53*lag*up))
      p.tilt=up*(-7+1.8*lag); p.turn=4*up; p.nod=5*pull+1.4*lag*up
      p.sway=-up*1.7; p.twist=-up*4; p.tail=8*up; p.focus=.16*up
      break
    }
    case 'jump': {
      const u=t%1.42, ready=bell(u,0,.205,.21,.34), land=bell(u,.8,.965,.98,1.23)
      const rise=clamp((u-.24)/.68), flight=4*rise*(1-rise)
      const lift=bell(u,0,.61,.68,1.33)
      p.z=.49*flight-.065*(ready+land); p.lean=5*(ready+land)
      p.nod=10*(ready+land)-9*flight; p.tilt=-5*flight
      p.kickL=36*flight; p.kickR=-35*flight; p.tail=13*lift; p.focus=flight
      p.heave=.013*bell(u,.36,.56,.64,.91)-.016*bell(u,.87,.985,1,1.12)+.007*bell(u,1.04,1.17,1.2,1.39)
      p.surge=.029*bell(u,.86,1,1.02,1.26)-.016*bell(u,.22,.39,.44,.68)
      both(s=>tweenArm(rest(s),arm(s,[.96,-.29,.16+s*.16],[.72,.06,-1],.59,[.83,-.26,.6+s*.2]),lift))
      break
    }
    case 'bow': {
      const u=t%3.18, b=bell(u,.32,.99,1.76,2.78), inhale=bell(u,0,.25,.27,.62)
      const hands=bell(u,.03,.85,2.08,2.94)
      p.lean=28*b-3*inhale; p.nod=17*bell(u,.43,1.14,1.83,2.72)-5*inhale
      p.y=.34*b; p.z=.14*b; p.tail=-6*b
      p.surge=.035*bell(u,.49,1.14,1.89,2.8)-.013*bell(u,2.44,2.8,2.85,3.12)
      p.heave=-.016*bell(u,.66,1.15,1.55,2.34)+.01*bell(u,2.16,2.64,2.76,3.11)
      both(s=>tweenArm(rest(s),arm(s,[-.359,-.697,-.19],[.34,-.65,-.41],1.07256,[-.94,-.14,.16],[-1,1,0],1),hands))
      break
    }
    case 'cheeks': {
      const u=t%4.4, hold=bell(u,.06,.87,3.41,4.28), sway=sin((u-.64)*tau/2.64)
      p.nod=5*hold-4*bell(u,0,.32,.33,.65); p.tilt=6*sway*hold; p.turn=4*sway*hold
      both(s=>tweenArm(rest(s),arm(s,[.12,-.675,.523-.058*s*sway],[.41,-.95,-.65],.82,
        [.13,-.16,1],[-.6,1,.1],.92),hold))
      break
    }
    case 'run': {
      const w=t*tau/.76, stride=sin(w), pump=sin(w-.23)
      p.lean=9; p.twist=5*pump; p.sway=2.4*cos(w); p.z=.08+.18*stride**2
      p.focus=.31; p.kickL=49*stride; p.kickR=-p.kickL; p.nod=-7+2.2*sin(w*2); p.tail=2+3*cos(w)
      p.turn=-.65*p.twist
      p.heave=-.014*cos(2*w-1.21);p.lag=-.032*sin(w-.78);p.surge=.017*sin(2*w-.97)
      both(s=>{
        const k=s*pump, front=(k+1)/2
        // Rotate the whole elbow plane; an independent fixed pole would
        // become parallel to the chord once per stride and flip the sleeve.
        const a=arm(s,[.72,-.22,-.66],[.91,.16,-.36],.67+.18*front,
          [.13,-.46,-.73],[.28,-.96,.16],.36*front)
        a.direction.premultiply(new Q().setFromAxisAngle(X,-.89*k-.23*Math.min(k,0)**2))
        a.hand.premultiply(new Q().setFromAxisAngle(X,-.9*k-.14))
        return a
      })
      break
    }
    case 'sit': {
      const v=sin(t*2.25); p.kickL=88+2*v; p.kickR=88-2*v
      p.z=-.125; p.nod=-5+2*v; p.tilt=4*v; p.lean=-3; p.y=-.08; p.tail=5;p.seat=1
      both(s=>arm(s,[.17,-.71,-.42],[1,-.25,-.59],1.08,[-.45,-.62,-.34],[0,-1,-.1],.52))
      break
    }
    case 'dance': {
      const w=t*tau/2.32, move=sin(w), bounce=cos(2*w)
      p.x=.09*move; p.sway=6*move; p.twist=14*cos(w); p.z=.067*move**2
      p.tilt=8*sin(w-.5); p.nod=-2+5*bounce; p.turn=-10*cos(w-.3)
      p.tail=9*cos(w); p.kickL=30*Math.max(0,move); p.kickR=30*Math.max(0,-move)
      p.lag=.046*sin(w-.56); p.heave=-.012*cos(2*w-.87);p.surge=.012*sin(2*w-.72)
      both(s=>arm(s,[.72,-.46,-.14+s*.45*move],[.86,.14,-.9],.81+.32*bounce,
        [.82,-.47,.11+s*.86*sin(w-.4)],[0,-1,.06],.27))
      break
    }
  }
  return p
}
