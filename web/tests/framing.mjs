// Check the final orthographic projection, not the camera's fit calculation.
// Sizes are canvas CSS pixels (not the dimensions of the surrounding page).
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {MathUtils,Matrix4,OrthographicCamera,Scene,Vector3} from 'three'
import {aimCamera,frameCamera} from '../src/framing.js'
import {actions,enter,entryTime,pose,rad} from '../src/motion.js'
import {puppet,modelData} from '../src/model.js'

globalThis.CHA_DATA=readFileSync(new URL('../assets/cha.bin',import.meta.url)).toString('base64')
const camera=new OrthographicCamera(-1,1,1,-1,.1,40),scene=new Scene(),actor=puppet(scene)
camera.up.set(0,0,1)
const screens=[[644,643],[700,568],[347,321],[317,281],[405,514],[390,844],[1920,1080]]
const minimum=screens.map(()=>1),neutral={default:1}
const mvp=new Matrix4(),v=new Vector3(),step=MathUtils.smoothstep
let count=0
function margin() {
  let edge=0
  scene.traverseVisible(mesh=>{
    if(!mesh.isMesh||!mesh.name)return
    mvp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse).multiply(mesh.matrixWorld)
    const {position}=mesh.geometry.attributes,{defines,uniforms}=mesh.material[0]
    const pile=Number(defines.PILE||0)
    const dx=pile*camera.projectionMatrix.elements[0],dy=pile*camera.projectionMatrix.elements[5]
    const [l,r]=uniforms.twitch.value
    for(let i=0;i<position.count;i++) {
      v.fromBufferAttribute(position,i)
      if(defines.EAR&&v.z>3.19) {
        const flap=(v.x<0?l:r)*step(v.z,3.19,3.61)*step(Math.abs(v.x),.28,.66)*(1-step(v.y,0,.5))
        v.x+=flap*(v.z-3.22);v.z-=flap*(v.x-(v.x<0?-.65:.95))
      }
      v.applyMatrix4(mvp)
      edge=Math.max(edge,Math.abs(v.x)+dx,Math.abs(v.y)+dy)
    }
  })
  return (1-edge)/2
}
function check(p,time,label,yaw=0,pitch=3,expression=neutral,react=0) {
  const view={yaw:yaw*rad,pitch:pitch*rad,zoom:1}
  for(const [i,[width,height]] of screens.entries()) {
    Object.assign(view,{width,height})
    aimCamera(camera,p,view)
    if(!i)actor.frame(p,time,expression,0,0,0,react,camera,view.pitch,20)
    frameCamera(camera,scene,view)
    camera.updateMatrixWorld()
    const gap=margin()
    assert.ok(gap>=.03-1e-7,`${label} ${time}s ${width}x${height} yaw ${yaw} pitch ${pitch}: ${100*gap}%`)
    if(label==='dance regression'&&i<4) {
      const span=height<450?5.37:5.02
      assert.ok(Math.abs(camera.top-camera.bottom-span)<1e-6,'dance should fit without shrinking')
      console.log(`Dance 0.60s, ${width}x${height}: ${(100*gap).toFixed(3)}% minimum, original scale`)
    }
    minimum[i]=Math.min(minimum[i],gap);count++
  }
}
// Include all seam and ear meshes; the transitioning look also has flash
// geometry. The margin checker always reserves the maximum possible pile.
actor.appearance(.5)
check(pose('dance',.6),.6,'dance regression')
const keys=Object.keys(actions),faces=Object.keys(modelData().faces)
for(const key of keys) {
  for(let j=0;j<=144;j++) {
    const t=j/30,p=pose(key,t)
    check(p,t,key)
    if(j%3===0)check(p,t+.7,key,j*2.5,[0,3,35,62][j%4],{[faces[j%faces.length]]:1},j%2?.68:0)
  }
  for(const dest of keys)for(const start of [.6,1.81]) {
    const from=pose(key,start)
    for(let j=1;j<12;j++) {
      const t=entryTime*j/12,p=enter(from,dest,t)
      check(p,start+t,`${key} → ${dest}`)
      if(j===6)check(enter(p,'dance',.22),start+t+.22,`${key} → ${dest} → dance`,137,44)
    }
  }
}
console.log(`${keys.length} actions, ${keys.length**2} ordered transitions, interrupted switches and orbit; ${count} projected views at 100%`)
for(const [i,[w,h]] of screens.entries())console.log(`${w}x${h}: minimum edge margin including fur ${(100*minimum[i]).toFixed(3)}%`)
actor.dispose()
