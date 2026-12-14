// pnpm test — run the actual skinning code, then read back all ring centres.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {Vector3, Euler} from 'three'
import {unpack} from '../src/data.js'
import {actions, pose, enter, entryTime, solveArm, skinArm, rad} from '../src/motion.js'
import {bellyField,recoil} from '../src/belly.js'

const {parts,rig}=unpack(readFileSync(new URL('../assets/cha.bin',import.meta.url)))
const {length,rings,sides,dome}=rig.arm
assert.equal(dome,26)
assert.ok(!Object.values(parts).some(p=>p.parent.startsWith('Grip.')),'unexpected hand attachment')

function checkSurface(part) {
  const n=(rings+dome)*sides
  assert.equal(part.rest.length,n*3)
  assert.equal(part.section.length,n*3)
  assert.equal(part.groups.length,1)
  assert.equal(part.groups[0][0],'Ivory')
  assert.ok(part.nap.slice(rings*sides).every(x=>x===255))
  assert.ok(Math.max(...part.cleft)<=34)
  const edges=new Set(),adj=Array.from({length:n},()=>[])
  const idx=part.groups[0][1]
  for(let i=0;i<idx.length;i+=3) for(let j=0;j<3;j++) {
    const a=idx[i+j],b=idx[i+(j+1)%3]
    assert.ok(a!==b&&!edges.has(a*n+b),'duplicate half edge')
    edges.add(a*n+b);adj[a].push(b)
  }
  const connected=new Set([0])
  for(const a of connected) for(const b of adj[a]) {
    assert.ok(edges.has(b*n+a),'open edge')
    connected.add(b)
  }
  assert.equal(connected.size,n,'disconnected fragment')
  assert.equal(n-edges.size/2+idx.length/3,2,'arm must be a single closed shell')
  const radius=j=>Math.hypot(...part.section.subarray(j*3,j*3+3))
  for(let j=0;j<sides;j++) {
    let start=radius(14*sides+j),r=start
    for(let i=15;i<rings;i++) {
      const next=radius(i*sides+j)
      assert.ok(next-r>=-.00002&&next-r<.0035,'wrist step')
      r=next
    }
    assert.ok(r/start>1.12&&r/start<1.15,'palm swell')
    for(let i=rings;i<rings+dome;i++)assert.ok(radius(i*sides+j)<.269,'tip protrusion')
  }
}
const arms=['l','r'].map((tag,i)=>{
  const part=parts['Forearm.'+tag]
  checkSurface(part)
  const xy=new Float32Array(part.rest.length)
  return {tag,side:i*2-1,xy,part}
})
let worst=0,count=0,min=Infinity,max=0,runWidth=Infinity
function measure(p,t) {
  const belly=bellyField(p,Math.sin(t*2.06),recoil(t%2.13))
  const rot=new Euler(p.lean*rad,p.sway*rad,p.twist*rad,'YXZ')
  const off=new Vector3(p.x,p.y,p.z)
  for(const {tag,side,xy,part} of arms) {
    const joint=solveArm(rig,side,p[tag],belly)
    skinArm(xy,part,joint)
    const prev=new Vector3(), v=new Vector3(), center=new Vector3()
    let arc=0
    for(let i=0;i<rings;i++) {
      center.set(0,0,0)
      for(let j=0;j<sides;j++) center.add(v.fromArray(xy,(i*sides+j)*3))
      center.divideScalar(sides)
      assert.ok(center.distanceTo(joint.path[i])<.00001,'grip or centre drift')
      center.applyEuler(rot).add(off)
      if(i) arc+=prev.distanceTo(center)
      prev.copy(center)
    }
    for(let i=rings*sides*3;i<xy.length;i+=3) {
      if(v.fromArray(xy,i).distanceToSquared(joint.path.at(-1))>=.269**2)throw Error('posed tip protrusion')
    }
    const error=Math.abs(arc-length)/length
    assert.ok(error<=.05,`arm ${tag}, length ${arc} vs ${length}`)
    worst=Math.max(worst,error); min=Math.min(min,arc);max=Math.max(max,arc);count++
  }
}
let peak=0,palmPeak=0
function continuity(before,after) {
  for(const {tag,side} of arms) {
    for(const key of ['direction','hand']) {
      const angle=before[tag][key].angleTo(after[tag][key])/rad
      assert.ok(angle<25,`arm frame flipped by ${angle} degrees`)
      peak=Math.max(angle,peak)
    }
    // The visible round end is now on the transported terminal frame, not
    // on the control quaternion. Test the orientation that actually reaches it.
    const a=solveArm(rig,side,before[tag]),b=solveArm(rig,side,after[tag])
    const angle=a.frames.at(-1).angleTo(b.frames.at(-1))/rad
    assert.ok(angle<25,`palm frame flipped by ${angle} degrees`)
    assert.ok(a.path[0].distanceTo(b.path[0])<.045,'shoulder discontinuity')
    palmPeak=Math.max(angle,palmPeak)
  }
}
const keys=Object.keys(actions)
for(const from of keys) {
  let prev=pose(from,0)
  for(let frame=0;frame<=600;frame++) {
    const p=pose(from,frame/60)
    continuity(prev,p);measure(p,frame/60);prev=p
    if(from==='run') for(const {tag,side} of arms) {
      const x=solveArm(rig,side,p[tag]).path.at(-1).clone().applyEuler(new Euler(p.lean*rad,p.sway*rad,p.twist*rad,'YXZ')).x
      runWidth=Math.min(runWidth,side*x)
      assert.ok(side*x>1.28,'palm obscured behind shirt')
    }
  }
  for(const to of keys) for(const t of [0,.2,.52,.93,1.22,1.9,2.6,3.72]) {
    const start=pose(from,t)
    prev=start
    for(let i=0;i<=Math.ceil(entryTime*60)+3;i++) {
      const p=enter(start,to,i/60)
      continuity(prev,p);measure(p,t+i/60);prev=p
      if(i%8===4) measure(enter(p,'cheeks',.17),t+i/60+.17) // interrupted blend
    }
  }
}
console.log(`Single closed surface: ${(rings+dome)*sides} vertices per arm; run palm |x| >= ${runWidth.toFixed(4)}`)
console.log(`Peak frame rotation: control ${peak.toFixed(2)}°, transported palm ${palmPeak.toFixed(2)}° @ 60 Hz`)
console.log(`${keys.length} actions, ${keys.length**2} ordered transitions; ${count} arms; reference ${length}; actual ${min.toFixed(7)}–${max.toFixed(7)}; worst ${(100*worst).toFixed(5)}%`)
