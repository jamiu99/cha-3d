// Geometric checks on the assembled viewer, in world coordinates. Check
// the covered part too: neither the shoulder nor the hip may pierce a sleeve.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {Scene,OrthographicCamera,BufferGeometry,Matrix4,Vector3,Ray,DoubleSide} from 'three'
import {MeshBVH} from 'three-mesh-bvh'
import {actions,pose,enter,entryTime} from '../src/motion.js'
import {puppet,modelData} from '../src/model.js'
import {boundary} from '../src/jersey.js'

globalThis.CHA_DATA=readFileSync(new URL('../assets/cha.bin',import.meta.url)).toString('base64')
const scene=new Scene(), camera=new OrthographicCamera(), actor=puppet(scene)
const {rig,faces}=modelData()
function body(name,start=0) {
  const m=scene.getObjectByName(name), g=new BufferGeometry()
  const idx=m.geometry.index.array, selected=[]
  const source=new Map(Array.from(m.geometry.userData.wrap||[],([k,v])=>[v,k]))
  for(let i=0;i<idx.length;i+=3) {
    const a=idx[i], b=idx[i+1], c=idx[i+2]
    if(Math.min(source.get(a)??a,source.get(b)??b,source.get(c)??c)>=start) selected.push(a,b,c)
  }
  assert.ok(selected.length,`empty triangle set for ${name}`)
  g.setAttribute('position',m.geometry.attributes.position);g.setIndex(selected)
  g.boundsTree=new MeshBVH(g)
  let version=-1
  return {name,matrix:m.matrixWorld,geo:g,normal:m.geometry.attributes.normal,update(){
    if(version===g.attributes.position.version)return
    g.boundsTree.refit();g.computeBoundingBox();version=g.attributes.position.version
  }}
}
const head=body('Bun'),shirt=body('Mint'),hip=body('Hip'),tail=body('Brush')
// The inner turn of the hem (rows 0–2) is sewn into the abdomen, like
// src/check.py. The visible outer panel and all stitches must stay outside.
const hem=body('Coverstitch'),outerKnit=body('Mint',3*128)
// The resting sleeve reaches 85.3% of the arc, versus 52.7% when raised
// (arms.solve). Start the head test 2–3 rings INSIDE the moving cuff.
const limbs=['l','r'].map((tag,i)=>({tag,arm:body(`Forearm.${tag}`,14*rig.arm.sides),whole:body(`Forearm.${tag}`),
  covered:Array.from({length:11},(_,j)=>body(`Forearm.${tag}`,(15+j)*rig.arm.sides)),
  sleeve:body(`Sleeve.${tag}`),seam:body(`Coverstitch.${tag}`),side:i*2-1}))
function seamEdges(panel) {
  const edge=new Map(),idx=panel.geo.index.array
  for(let i=0;i<idx.length;i+=3)for(let j=0;j<3;j++) {
    const a=idx[i+j],b=idx[i+(j+1)%3], key=Math.min(a,b)*65536+Math.max(a,b)
    edge.set(key,(edge.get(key)||0)+1)
  }
  return (a,b)=>edge.get(Math.min(a,b)*65536+Math.max(a,b))===1
}
const rim=seamEdges(shirt)
for(const {side,sleeve} of limbs) {
  const outer=seamEdges(sleeve)
  const wrap=scene.getObjectByName(sleeve.name).geometry.userData.wrap
  for(let j=0;j<64;j++) {
    assert.ok(rim(boundary(side,j),boundary(side,(j+1)%64)),'shirt edge missing')
    assert.ok(outer(j,j===63?wrap.get(0):j+1),'sleeve edge missing')
  }
}
let welded=0
function checkWeld(sleeve,side) {
  assert.ok(shirt.matrix.equals(sleeve.matrix),'shoulder frames differ')
  const a=shirt.geo.attributes.position.array,b=sleeve.geo.attributes.position.array
  for(let j=0;j<64;j++) {
    const i=boundary(side,j)
    for(let k=0;k<3;k++) {
      assert.equal(a[3*i+k],b[3*j+k],'open shoulder seam')
      assert.equal(shirt.normal.array[3*i+k],sleeve.normal.array[3*j+k],'normal seam')
    }
    welded++
  }
}
const trans=new Matrix4()
let total=0,failed=0
const errors=new Map()
function check(a,b,label,t) {
  trans.copy(a.matrix).invert().multiply(b.matrix)
  if(!a.geo.boundsTree.intersectsGeometry(b.geo,trans))return
  const key=`${label} ${a.name}/${b.name}`
  const info=errors.get(key)||{count:0,first:t,last:t}
  info.count++;info.last=t;errors.set(key,info);failed++
}
// Cast the default front view through a small cross on each posed palm.
// A hand outside the shirt silhouette could still be hidden by its own cuff.
let visible=0
function checkFront({arm,sleeve,seam}) {
  const palm=new Vector3(),v=new Vector3(),ray=new Ray(),local=new Ray()
  const {sides,rings}=rig.arm
  for(let i=0;i<sides;i++)palm.add(v.fromBufferAttribute(arm.geo.attributes.position,(rings-1)*sides+i))
  palm.divideScalar(sides).applyMatrix4(arm.matrix)
  const pitch=3*Math.PI/180
  ray.direction.set(0,Math.cos(pitch),-Math.sin(pitch))
  function depth(b) {
    local.copy(ray).applyMatrix4(trans.copy(b.matrix).invert())
    const hit=b.geo.boundsTree.raycastFirst(local,DoubleSide)
    return hit?hit.point.applyMatrix4(b.matrix).distanceTo(ray.origin):Infinity
  }
  for(const [x,z] of [[0,0],[.09,0],[-.09,0],[0,.09],[0,-.09]]) {
    ray.origin.copy(palm).add(v.set(x,0,z)).addScaledVector(ray.direction,-12)
    const d=depth(arm)
    assert.ok(Number.isFinite(d),'missing palm')
    for(const b of [shirt,hem,hip,tail,sleeve,seam,head])assert.ok(d<depth(b),`${arm.name} obscured by ${b.name}`)
    visible++
  }
}
// A sphere enclosing the entire first ring and the outermost hair tips must
// stay inside the posed hip. Test the exit direction as well as the clearance.
const tailBase=new Vector3(),tailPoint=new Vector3(),exit=new Ray()
exit.direction.set(0,1,0)
let rootMargin=Infinity
function checkRoot() {
  const pos=tail.geo.attributes.position
  trans.copy(hip.matrix).invert().multiply(tail.matrix)
  tailBase.set(0,0,0)
  for(let j=0;j<168;j++)tailBase.add(tailPoint.fromBufferAttribute(pos,j))
  tailBase.divideScalar(168).applyMatrix4(trans)
  let radius=0
  for(let j=0;j<168;j++)radius=Math.max(radius,tailPoint.fromBufferAttribute(pos,j).applyMatrix4(trans).distanceTo(tailBase))
  const tree=hip.geo.boundsTree
  exit.origin.copy(tailBase)
  const hit=tree.raycastFirst(exit,DoubleSide)
  assert.ok(hit&&hit.face.normal.y>0,'tail base outside hip')
  const margin=tree.closestPointToPoint(tailBase).distance-radius-.05*trans.getMaxScaleOnAxis()
  assert.ok(margin>0,'exposed tail cap')
  rootMargin=Math.min(rootMargin,margin)
}
const neutral={default:1}
function sample(p,t,label,weights=neutral,x=0,y=0,react=0,tap=0) {
  total++
  actor.frame(p,t,weights,0,x,y,react,camera,.05,20,tap)
  head.update();hip.update();shirt.update();tail.update();hem.update();outerKnit.update()
  checkRoot()
  check(hip,outerKnit,label,t);check(hip,hem,label,t)
  for(const {tag,arm,covered,whole,sleeve,seam,side} of limbs) {
    arm.update();whole.update();sleeve.update();seam.update()
    const exposed=covered[Math.floor(11*p[tag].tuck)-1]||arm
    exposed.update();check(exposed,head,label,t)
    for(const b of [hip,tail])check(arm,b,label,t)
    for(const b of [shirt,sleeve,seam,hem])check(whole,b,label,t)
    check(hip,sleeve,label,t)
    checkWeld(sleeve,side)
  }
  check(limbs[0].arm,limbs[1].arm,label,t)
  if(label==='run'||label==='run+offset')limbs.forEach(checkFront)
}
const keys=Object.keys(actions)
const fast=process.argv.includes('--quick')
for(const a of keys) {
  for(let j=0;j<=(fast?30:144);j++) {
    const t=j/(fast?6:30)
    sample(pose(a,t),t,a)
  }
  // Test the outward and inward limits of the local belly impulse separately
  // from the full-body reaction. These include the seated and bent poses.
  for(const tap of [1,-.42])for(let i=0;i<(fast?6:36);i++) {
    const t=i*(fast?.34:.12)
    sample(pose(a,t),t+.7,a+'+belly',neutral,0,0,0,tap)
  }
  if(fast)continue
  // Changing actions restarts the pose clock but not breathing or tail sway.
  // Sweep each pose against independent clock phases and click reactions.
  for(let i=0;i<45;i++)for(let k=0;k<6;k++) {
    const time=(k+.36)*Math.PI/3/2.06
    sample(pose(a,i*.099),time,a+'+offset',neutral,Math.sin(time),Math.cos(time),k%2?.68:0)
  }
  for(const b of keys)for(const start of [.17,.56,.94,1.32,2.42]){
    const from=pose(a,start)
    for(let j=1;j<9;j++) {
      const elapsed=entryTime*j/9, partial=enter(from,b,elapsed)
      sample(partial,start+elapsed,`${a}→${b}`)
      if(j===4)sample(enter(partial,'cheeks',.17),start+elapsed+.17,`${a}→${b}→cheeks`)
    }
  }
}
for(const key in faces){
  const weights={[key]:1}
  for(const act of ['cheeks','wave','jump','dance']) for(const t of [.57,.97,1.31,2.51]) {
    sample(pose(act,t),t,act+'+face',weights,Math.sign(t-1),1)
    if(act==='cheeks')sample(pose(act,t),t,act+'+click',weights,-Math.sign(t-1),1,.68)
  }
}
for(const [key,e] of errors) console.log(key,e.count,e.first.toFixed(3),e.last.toFixed(3))
console.log(`${total} posed frames; ${failed} mesh pair intersections; ${welded} shoulder seam position/normal pairs verified`)
console.log(`Run, front camera: ${visible} unobstructed rays across both palms`)
console.log(`Minimum buried tail-root margin including .05 pile: ${rootMargin.toFixed(5)} hip-space units`)
actor.dispose()
assert.equal(failed,0)
