// One deformation field in character space for jersey, stitching, exposed
// abdomen and the tail pivot. For each slice Z=f(z), choose sx*sy=1/f'(z):
// the Jacobian is triangular and has determinant one, even during a tap.
export function bellyField(p,breath,tap=0) {
  const settle=p.seat, lift=.66*p.heave-.008*settle-.012*tap
  const squeeze=.048*settle+.011*breath+.054*tap
  const spread=.011*settle-.005*breath+.018*tap
  const forward=.72*p.surge+.016*settle+.009*breath-.044*tap
  const slice={}
  function at(z) {
    const u=(z-.89)/.765, a=Math.max(0,1-u*u), w=a*a*a, dw=-6*u*a*a/.765
    const h=lift+squeeze*(.89-z), dz=1-squeeze*w+h*dw
    const sx=(1+spread*w)/Math.sqrt(dz), sy=1/(sx*dz)
    slice.x=.65*p.lag*w; slice.y=.058*(sy-1)-forward*w; slice.z=z+h*w
    slice.sx=sx; slice.sy=sy
    return slice
  }
  function apply(xyz) {
    for(let i=0;i<xyz.length;i+=3) {
      const z=xyz[i+2]
      if(z<=.125||z>=1.655)continue
      const s=at(z)
      xyz[i]=xyz[i]*s.sx+s.x; xyz[i+1]=xyz[i+1]*s.sy+s.y; xyz[i+2]=s.z
    }
  }
  return {at,apply}
}

// Normalised impulse: an inward press, a softer overshoot, then rest.
export function recoil(t) {
  return t>=1.08?0:1.42*Math.sin(18*t)*Math.exp(-5.1*t)*(1-(t/1.08)**2)
}
