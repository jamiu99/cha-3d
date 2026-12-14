// Look changes must never swap the rig, advance a clock, or mutate a pose.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {OrthographicCamera,Scene} from 'three'
import {modelData,puppet} from '../src/model.js'
import {actions,pose} from '../src/motion.js'

const read=path=>readFileSync(new URL(path,import.meta.url))
globalThis.CHA_DATA=read('../assets/cha.bin').toString('base64')
const {parts,faces}=modelData(), scene=new Scene(), camera=new OrthographicCamera()
assert.equal(Object.keys(faces).length,20)
assert.equal(parts.Bun.concha.length*3,parts.Bun.rest.length)
assert.ok(parts.Bun.concha.some(v=>v>250))
assert.equal(faces.default.mouth,0)
assert.equal(faces.default.wet,0)
assert.equal(faces.laugh.mouth,1)
assert.ok(faces.omg.wet>0&&faces.omg.wet<1)
assert.deepEqual(Object.keys(faces).filter(k=>'flash' in faces[k]).sort(),['laugh','squeeze'])
const actor=puppet(scene),mesh=name=>scene.getObjectByName(name)
const u=mesh('Bun').material[0].uniforms
const shells=[]
scene.traverse(m=>{
  if(!m.geometry?.isInstancedBufferGeometry)return
  assert.equal(m.geometry.attributes.position,m.parent.geometry.attributes.position)
  shells.push(m)
})
assert.equal(shells.length,5)
assert.ok(shells.every(m=>!m.visible),'vinyl must be the default')
let count=0
for(const action in actions)for(const [expr,f] of Object.entries(faces)) {
  const t=1.23,p=pose(action,t),weights={[expr]:1}
  const draw=()=>actor.frame(p,t,weights,0,.2,-.1,.1,camera,.05,20,.3)
  draw()
  const baseline=['Bun','Eye.r','Mint','Forearm.l','Forearm.r','Hip','Brush'].map(name=>{
    const m=mesh(name)
    return [m,m.geometry.attributes.position.array.slice(),m.matrixWorld.clone()]
  })
  for(const fur of [0,.3,1,.6,0]) {
    actor.appearance(fur);draw()
    assert.equal(u.fur.value,fur)
    assert.equal(u.mouth.value,f.mouth)
    assert.equal(u.wet.value,f.wet)
    assert.equal(mesh('twinkle').visible,('flash' in f)&&fur<1)
    for(const m of [...shells,...['Ears','Coverstitch','Coverstitch.l','Coverstitch.r'].map(mesh)]) {
      assert.equal(m.visible,fur>0)
    }
    for(const [m,xyz,world] of baseline){
      assert.equal(mesh(m.name),m)
      assert.ok(world.equals(m.matrixWorld))
      assert.deepEqual(m.geometry.attributes.position.array,xyz)
    }
    count++
  }
}
actor.dispose()
const bundle=read('../dist/viewer.js'),html=read('../demo.html')
assert.ok(bundle.length<=9e6&&html.length<=15e6)
assert.ok(html.includes(bundle),'demo is not using the built bundle')
assert.doesNotMatch(html.toString(),/<(?:script|link|img)\b[^>]*\s(?:src|href)=["']https?:/i)
console.log(`${count} look samples across every action/expression; shared geometry, 0 vinyl / ${shells.length} fur shell draws; inline demo verified`)
