// Reproduce the Blender silhouette tests on the viewer's posed triangle mesh,
// including sleeve cut-outs, and check that the secondary motion preserves volume.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {Scene,OrthographicCamera,Vector3} from 'three'
import {pose,actions,enter,entryTime,rad} from '../src/motion.js'
import {bellyField,recoil} from '../src/belly.js'
import {puppet,modelData} from '../src/model.js'

globalThis.CHA_DATA=readFileSync(new URL('../assets/cha.bin',import.meta.url)).toString('base64')
const scene=new Scene(), camera=new OrthographicCamera(), actor=puppet(scene),{parts}=modelData()
const neutral={default:1}
function frame(action,t=0,tap=0) {
  actor.frame(pose(action,t),t,neutral,0,0,0,0,camera,3*rad,20,tap)
}
function profile(name) {
  const geo=scene.getObjectByName(name).geometry, idx=geo.index.array, p=geo.attributes.position.array
  const xyz=i=>p.subarray(3*i,3*i+3)
  const points=Array.from(new Set(idx),xyz)
  function cut(z) {
    const section=[]
    for(let i=0;i<idx.length;i+=3)for(let j=0;j<3;j++) {
      const a=xyz(idx[i+j]),b=xyz(idx[i+(j+1)%3])
      if((a[2]<z)===(b[2]<z))continue
      const f=(z-a[2])/(b[2]-a[2])
      section.push([a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f])
    }
    return section
  }
  return {points,cut}
}
function range(points,axis) {
  let min=Infinity,max=-Infinity
  for(const v of points) { const k=axis(v);min=Math.min(min,k);max=Math.max(max,k) }
  assert.ok(max>min)
  return {min,max,size:max-min}
}
const X=p=>p[0],Y=p=>p[1],Z=p=>p[2]
frame('idle')
const head=profile('Bun'),shirt=profile('Mint'),hip=profile('Hip')
const low=range(shirt.points,Z).min,hem=shirt.points.filter(p=>p[2]<low+.12)
const white=hip.cut(low-.024),trunk=shirt.points.concat(hip.points.filter(p=>p[2]>low-.06))
const ratios=[X,Y].map(k=>range(trunk,k).size/range(head.points,k).size)
const retained=[X,Y].map(k=>range(white,k).size/range(hem,k).size)
const front=-range(shirt.points,Y).min,neck=-range(shirt.cut(1.71),Y).min
const underside=range(hip.points.filter(p=>Math.abs(p[0])<.018),Z).min
const drop=range(hip.points.filter(p=>Math.abs(Math.abs(p[0])-.403)<.012),Z).min-underside
const floor=range(hip.points,Z).min
const fmt=n=>n.toFixed(5)
console.log('Body/head X,Y:',ratios.map(fmt).join(', '),'white/hem X,Y:',retained.map(fmt).join(', '))
console.log('Belly beyond neckline:',fmt(front-neck),'clearance:',fmt(underside-floor),'midline drop:',fmt(drop))
// Match the current form2 bell profile, not the previous spherical shell.
const jaw=-range(head.points,Y).min-front
assert.ok(ratios[0]>=.85&&ratios[0]<=.89&&ratios[1]>=.78&&ratios[1]<=.85)
assert.ok(retained[0]>.94&&retained[1]>.88&&front-neck>.14&&front-neck<.26&&jaw>.14&&jaw<.26)
assert.ok(underside-floor>.11&&underside-floor<.17&&drop>.005&&drop<.075)
for(const axis of [X,Y]) {
  const extent=axis===X?X:p=>-Y(p)
  const point=shirt.points.reduce((a,b)=>extent(a)>extent(b)?a:b)
  assert.ok(point[2]>=low&&point[2]<1.045,'widest point not at the low belly')
}
for(const yaw of [0,-39,90,180]) {
  const axis=p=>p[0]*Math.cos(yaw*rad)+p[1]*Math.sin(yaw*rad)
  const [a,b,c]=[.79,1.19,1.59].map(z=>range(shirt.cut(z),axis))
  const left=(a.min+c.min)/2-b.min,right=b.max-(a.max+c.max)/2
  console.log(`Convexity at ${yaw} deg:`,fmt(left),fmt(right))
  assert.ok(Math.min(left,right)>-.035&&Math.max(left,right)<.062,'incorrect bell taper')
}
let bindError=0
for(const name of ['Forearm.l','Forearm.r']) {
  const {rest}=parts[name],posed=scene.getObjectByName(name).geometry.attributes.position.array
  const a=new Vector3(),b=new Vector3()
  for(let i=0;i<rest.length;i+=3)bindError=Math.max(bindError,a.fromArray(rest,i).distanceTo(b.fromArray(posed,i)))
}
console.log('Standing arm maximum vertex offset vs Blender:',fmt(bindError))
assert.ok(bindError<.02,'standing pose drift')
const width=()=>range(shirt.points,X).size
const base=width();frame('idle',.76);const inhale=width();frame('idle',2.29);const exhale=width()
const depth=()=>range(shirt.points,Y).size
frame('idle',.76);const full=depth();frame('idle',2.29);const empty=depth()
frame('sit',.68);const seated=width()
frame('idle',0,recoil(.07));const press=width();frame('idle',0,recoil(.24));const rebound=width()
frame('idle',0,recoil(1.1))
console.log('Standing / seated / press / rebound widths:',[base,seated,press,rebound].map(fmt).join(', '))
assert.ok(full-empty>.02&&Math.abs(inhale-exhale)<.045&&seated>base+.045)
assert.ok(press>base+.055&&rebound<base-.02&&Math.abs(width()-base)<1e-6)
// Check the local differential numerically, independent of the implementation
// of f'(z). Horizontal shear and translation cannot change slice volume.
let worst=0,count=0
function measure(p,t,tap) {
  const field=bellyField(p,Math.sin(t*2.06),tap),eps=.00001
  for(let i=0;i<=100;i++) {
    const z=i*.018,dz=(field.at(z+eps).z-field.at(z-eps).z)/(2*eps)
    const {sx,sy}=field.at(z)
    worst=Math.max(worst,Math.abs(sx*sy*dz-1));count++
  }
}
for(const key in actions) {
  for(let i=0;i<300;i++) {
    const t=i/60,p=pose(key,t)
    measure(p,t,0);measure(p,t,recoil(t%1.25))
  }
  for(const dest in actions)for(let i=0;i<20;i++)measure(enter(pose(key,1.3),dest,i*entryTime/20),i/30,1)
}
console.log(`Volume: ${count} local Jacobians, max |det-1| ${worst.toExponential(3)}`)
assert.ok(worst<.000001)
actor.dispose()
