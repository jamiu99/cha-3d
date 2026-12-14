import {Vector3 as V} from 'three'
import {clamp,smooth} from './motion.js'

// The exported torso is 39 rows of 128 stitches, each sleeve 18 x 64.
// Each 16 x 16 cut-out has exactly one boundary stitch per sleeve column.
// Separate UV charts remain, but positions and normals share the same seam.
const W=128,N=64,centre=31,level=26,half=8
const column=(side,q)=>(W+side*q)%W
export function armholes(indices) {
  function inside(i) {
    const q=i%W
    return Math.abs(Math.min(q,W-q)-centre)<=half && Math.abs(Math.floor(i/W)-level)<=half
  }
  const out=[]
  for(let i=0;i<indices.length;i+=3) {
    const a=indices[i],b=indices[i+1],c=indices[i+2]
    if(!(inside(a)&&inside(b)&&inside(c)))out.push(a,b,c)
  }
  return out
}

export function boundary(side,j) {
  // Start at the front, then over the shoulder, back and underarm.
  const q=centre+clamp(16-Math.abs(32-j),-half,half)
  const r=level+clamp(16-Math.abs(32-(j+16)%64),-half,half)
  return r*W+column(side,q)
}

function wrap(panel,attribute) {
  const geo=panel.mesh.geometry, a=geo.attributes[attribute].array
  for(const [i,k] of geo.userData.wrap)for(let d=0;d<3;d++)a[3*k+d]=a[3*i+d]
}

// Lift the drop shoulder into the collar. The same field is applied to the
// neck topstitch; neither the lower torso nor the cuff moves with it.
function rise(x,z) {
  return .192*smooth((Math.abs(x)-.14)/.59)*smooth((z-1.38)/.42)
}

// Move the armhole around the shirt, not through it. Resample the knit chart
// with a monotone circumferential map as the arms swing toward the chest.
function panelMap(chest,side) {
  const {mesh,xyz,rest}=chest, uv=mesh.geometry.attributes.uv, width=7.18/W
  const samples=[]
  for(let row=0;row<39;row++)for(let q=side<0?1:0;q<(side<0?64:65);q++) {
    const i=W*row+column(side,q)
    const a=(q-centre)/half,b=(row-level)/half
    const falloff=1-smooth((Math.max(Math.abs(a),Math.abs(b))-1)/.73)
    // Round the four corners in the chart before sampling the curved panel.
    const u=q-2.18*a*b*b*falloff, v=row-2.18*b*a*a*falloff
    const weight=Math.min(1,u/(centre-half),(64-u)/(64-centre-half))
    samples.push({i,u,v,weight})
  }
  return joint=>{
    const c=joint.path[10]
    // The backswing pivots at the shoulder; don't let the armhole follow
    // the elbow so far back that it uncovers the front of the upper arm.
    const shift=clamp(32+Math.atan2(c.y,Math.abs(c.x)*.86)*W/(2*Math.PI)-centre,-18,4.4)
    for(const {i,u,v,weight} of samples) {
      const t=u+weight*shift, k=Math.floor(t), r=Math.floor(v), s=t-k, h=v-r
      const ia=W*r+column(side,k),ib=W*r+column(side,k+1), next=r===38?0:W
      for(let d=0;d<3;d++) {
        const x=3*ia+d,y=3*ib+d
        const p=rest[x]+(rest[y]-rest[x])*s
        const q=rest[x+3*next]+(rest[y+3*next]-rest[x+3*next])*s
        xyz[3*i+d]=p+h*(q-p)
      }
      const lift=rise(xyz[3*i],xyz[3*i+2])
      xyz[3*i+2]+=lift
      // Give the deltoid room beneath the curved top return as the
      // recessed humerus rolls out of the socket.
      xyz[3*i]+=side*lift*.34*(1-joint.tuck)
      uv.array[2*i]=width*(side<0?W-t:t)
    }
    uv.needsUpdate=true
  }
}

function shoulder(chest,sleeve,side) {
  const body=chest.xyz,cloth=sleeve.xyz, edge=Array.from({length:N},(_,i)=>boundary(side,i))
  const v=new V(), p=new V(), q=new V(), outward=new V()
  // Neighbour lists span both charts. Relax the joined rows, not the rolled
  // cuff, so that shoulder curvature can flow into both the front and back.
  const links=edge.map((i,j)=>{
    const near=[edge[(j+63)%64],edge[(j+1)%64]]
    for(const k of [i-1,i+1,i-W,i+W]) {
      if(Math.abs(Math.min(k%W,W-k%W)-centre)>half || Math.abs(Math.floor(k/W)-level)>half)near.push(k)
    }
    return near
  })
  const buffer=new Float32Array(6*N*3)
  function sew(joint) {
    const centre=joint.path[10]
    // Extra ease over the front deltoid when both arms reach out in a bow.
    const reach=smooth((-centre.y-.42)/.4)
    for(let j=0;j<N;j++) {
      p.fromArray(body,3*edge[j]);q.fromArray(cloth,3*(6*N+j))
      // At rest the cuff returns almost to the shirt. Compress the lower
      // two rows of the cap instead of doubling them back inside the chest.
      const fold=joint.tuck*smooth((.25-Math.sin(j*2*Math.PI/N))/.86)
      if(fold>0) {
        v.fromArray(cloth,3*(8*N+j))
        q.lerp(v,.84*fold).toArray(cloth,3*(6*N+j))
        outward.fromArray(cloth,3*(7*N+j)).lerp(v,.76*fold).toArray(cloth,3*(7*N+j))
      }
      outward.subVectors(q,centre).normalize()
      const loft=(1-.64*joint.tuck)*(.068+.044*reach+Math.max(outward.z,0)*(.074+.077*reach-.077*smooth((q.z-1.76)/.19)))
      for(let row=0;row<6;row++) {
        const t=row/6
        v.copy(p).lerp(q,t).addScaledVector(outward,4*t*(1-t)*loft).toArray(cloth,3*(row*N+j))
      }
    }
    for(let it=0;it<7;it++) {
      for(let j=0;j<N;j++) {
        const near=links[j]
        for(let d=0;d<3;d++) {
          let sum=cloth[3*(N+j)+d]
          for(const k of near)sum+=body[3*k+d]
          buffer[3*j+d]=sum/(1+near.length)
        }
      }
      for(let row=1;row<6;row++)for(let j=0;j<N;j++) {
        const a=3*(row*N+j),l=3*(row*N+(j+63)%64),r=3*(row*N+(j+1)%64)
        for(let d=0;d<3;d++) {
          const i=a+d
          buffer[i]=.25*(cloth[i-N*3]+cloth[i+N*3]+cloth[l+d]+cloth[r+d])
        }
      }
      for(let i=0;i<buffer.length;i++)cloth[i]+=.63*(buffer[i]-cloth[i])
      for(let j=0;j<N;j++)for(let d=0;d<3;d++)body[3*edge[j]+d]=cloth[3*j+d]
    }
    wrap(sleeve,'position')
    sleeve.update()
  }
  function normals() {
    const a=chest.mesh.geometry.attributes.normal.array,b=sleeve.mesh.geometry.attributes.normal.array
    for(let j=0;j<N;j++) {
      v.fromArray(a,3*edge[j]).add(q.fromArray(b,3*j)).normalize()
      v.toArray(a,3*edge[j]);v.toArray(b,3*j)
    }
    wrap(sleeve,'normal')
  }
  return {sew,normals,map:panelMap(chest,side)}
}

export function sewShirt(meshes) {
  const chest=meshes.Mint,stitch=meshes.Coverstitch
  const thread=stitch.rest.slice()
  for(let i=0;i<thread.length;i+=3)thread[i+2]+=rise(thread[i],thread[i+2])
  const right=shoulder(chest,meshes['Sleeve.r'],1),left=shoulder(chest,meshes['Sleeve.l'],-1)
  return ({l,r},belly)=>{
    stitch.xyz.set(thread);belly.apply(stitch.xyz)
    stitch.mesh.geometry.attributes.position.needsUpdate=true
    left.map(l);right.map(r);belly.apply(chest.xyz)
    left.sew(l);right.sew(r)
    wrap(chest,'position');chest.update()
    left.normals();right.normals();wrap(chest,'normal')
  }
}
