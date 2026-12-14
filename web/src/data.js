import { unzlibSync } from 'fflate'

export function unpack(blob) {
  const bytes=unzlibSync(blob)
  const n=new DataView(bytes.buffer,bytes.byteOffset).getUint32(0,true)
  const meta=JSON.parse(new TextDecoder().decode(bytes.subarray(4,n+4)))
  const start=bytes.byteOffset+4+n+(n&1)
  function array([offset,length],Type=Uint16Array) {
    return new Type(bytes.buffer,start+offset,length)
  }
  for(const part of Object.values(meta.parts)) {
    part.rest=Float32Array.from(array(part.xyz,Int16Array),x=>x/8100)
    if(part.section) {
      part.section=Float32Array.from(array(part.section,Int16Array),x=>x/100000)
      part.stride=3*meta.rig.arm.sides
    }
    part.groups=part.groups.map(([mat,idx,shell])=>[mat,array(idx),shell&&array(shell)])
    for(const k of ['nap','cleft','lid_l','lid_r','concha']) if(part[k]) part[k]=array(part[k],Uint8Array)
    if(part.uv) part.uv=Float32Array.from(array(part.uv),x=>x/8000)
  }
  // Keep one continuous coat across both old material boundaries. The ink
  // is evaluated on that coat in the brush's own coordinates (see material.js).
  const brush=meta.parts.Brush, [[mat,white,lod],[,ink]]=brush.groups
  const all=new Uint16Array(white.length+ink.length)
  all.set(white);all.set(ink,white.length)
  brush.groups=[[mat,all,lod]]
  // Both the inset tail cap and the ear wells now belong to the sculpt.
  function decode(d) {return d && [array(d[0]),array(d[1],Int16Array)]}
  for(const face of Object.values(meta.faces)) {
    for(const group of [face.face,...face.layers]) for(const k in group) group[k]=decode(group[k])
    face.effect=decode(face.effect)
    if('flash' in face)face.flash=decode(face.flash)
  }
  for(const k in meta.feet) meta.feet[k]=decode(meta.feet[k])
  return meta
}

// Developed coordinates keep fibre roots evenly distributed even inside a bent elbow.
export function coatBind({section,stride},{length,rings}) {
  const bind=section.slice()
  for(let i=0;i<bind.length;i+=stride) {
    const h=length*Math.min(1,i/stride/(rings-1))
    for(let j=i+2;j<i+stride;j+=3) bind[j]+=h
  }
  return bind
}

export function addShape(xyz, rest, shape, left, right=left) {
  if(!shape || (!left && !right)) return
  const [runs, delta]=shape
  for(let i=0,k=0; i<runs.length; i+=2) {
    for(let j=runs[i]*3, end=runs[i+1]*3; j<end; j+=3,k+=3) {
      const w=(rest[j]<0?left:right)/16384
      xyz[j]+=w*delta[k]; xyz[j+1]+=w*delta[k+1]; xyz[j+2]+=w*delta[k+2]
    }
  }
}
