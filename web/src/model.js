import { Group, BufferAttribute, BufferGeometry, InstancedBufferGeometry, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from 'three'
import { unpack, addShape, coatBind } from './data.js'
import { mix, smooth, clamp, rad, solveArm, skinArm, fitSleeve, clearCheek } from './motion.js'
import { palette } from './material.js'
import { armholes, sewShirt } from './jersey.js'
import { bellyField } from './belly.js'

let shared
export function modelData() {
  if(!shared) shared=unpack(Uint8Array.from(atob(CHA_DATA),c=>c.charCodeAt(0)))
  return shared
}

function clothSeam(info, geo) {
  // Only duplicate the last column of the UV chart; share the original normals.
  const sources=[], remap=new Map(), idx=geo.index.array, uv=info.uv
  for(let i=0; i<idx.length; i+=3) {
    const u=[uv[2*idx[i]],uv[2*idx[i+1]],uv[2*idx[i+2]]]
    if(Math.max(...u)-Math.min(...u)<info.width/2) continue
    for(let j=i; j<i+3; j++) {
      const key=idx[j]
      if(uv[key*2]>info.width/2) continue
      if(!remap.has(key)) remap.set(key,uv.length/2+sources.push(key)-1)
      idx[j]=remap.get(key)
    }
  }
  geo.userData.wrap=remap
  geo.setAttribute('uv',new BufferAttribute(uv,2))
  for(const [key,{itemSize:k,array}] of Object.entries(geo.attributes)) {
    const result=new Float32Array(array.length+sources.length*k)
    result.set(array)
    sources.forEach((src,i)=>{
      const dst=array.length+i*k
      result.set(array.subarray(src*k,src*k+k),dst)
      if(key==='uv') result[dst]+=info.width
    })
    geo.setAttribute(key,new BufferAttribute(result,k))
  }
}

function contact(scene,width,opacity) {
  const alpha={value:opacity}
  const mesh=new Mesh(new PlaneGeometry(2,2),new ShaderMaterial({
    uniforms:{alpha}, transparent:true, depthWrite:false, depthTest:false,
    vertexShader:`varying vec2 v; void main(){v=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec2 v; uniform float alpha; void main(){float t=max(0.,1.-dot(v,v));gl_FragColor=vec4(.18,.14,.09,t*t*t*alpha);}`
  }))
  mesh.renderOrder=-100; scene.add(mesh)
  return (camera,pitch,{x,y,z})=>{
    mesh.position.set(x,y,0)
    mesh.quaternion.copy(camera.quaternion)
    mesh.scale.set(width,width*(.105+Math.sin(pitch)*.83),1)
    alpha.value=opacity*(1-clamp(z*1.8))
  }
}

export function puppet(scene) {
  const {parts,rig,faces,feet}=modelData()
  const fabric=palette(), u=fabric.uniforms
  const nodes={}, meshes={}, shells=[], arms=[], effects={}, centres={}, joints={}
  const ground=[contact(scene,1.86,.095),contact(scene,.69,.125),contact(scene,.69,.125),contact(scene,.99,.083)]
  for(const [name,v] of Object.entries(rig)) {
    if(!Array.isArray(v)||name==='headOffset') continue
    const bone=nodes[name]=new Group()
    bone.position.fromArray(v)
    ;(name==='CHA'?scene:nodes.CHA).add(bone)
  }
  const origins={twinkle:[.561,-.92,2.855],sweat:[.662,-1.04,2.76],rivers:[.37,-1.16,2.6],stress:[.59,-.99,3.07]}
  for(const [name,part] of Object.entries(parts)) {
    const geo=new BufferGeometry(), {parent,rest,groups}=part
    const isArm=!!part.section
    geo.setAttribute('position',new BufferAttribute(rest.slice(),3))
    const indices=[], mats=[]
    const fx=/^[a-z]/.test(name) ? {
      fx:{value:0}, fxOrigin:{value:new Vector3(...(origins[name]||[.343,-1.15,2.716]))}
    } : undefined
    for(const [mat,idx] of groups) {
      const panel=name==='Mint'&&mat==='Jersey'?armholes(idx):idx
      geo.addGroup(indices.length,panel.length,mats.length)
      mats.push(fabric.make(name,mat,false,fx))
      for(const i of panel) indices.push(i)
    }
    geo.setIndex(indices); geo.computeVertexNormals()
    if(part.uv) clothSeam(part,geo)
    if(part.nap) {
      const mask=new Uint8Array(part.nap.length*4)
      for(let i=0; i<part.nap.length; i++) {
        mask[i*4]=part.nap[i]; mask[i*4+1]=part.cleft?.[i]||0
        mask[i*4+2]=part.lid_l?.[i]||0; mask[i*4+3]=part.lid_r?.[i]||0
      }
      if(part.concha)geo.setAttribute('concha',new BufferAttribute(part.concha,1,true))
      geo.setAttribute('bindPos',new BufferAttribute(isArm?coatBind(part,rig.arm):rest,3))
      if(isArm) geo.setAttribute('along',new BufferAttribute(new Float32Array(rest.length),3))
      geo.setAttribute('trim',new BufferAttribute(mask,4,true))
    }
    const mesh=new Mesh(geo,mats)
    mesh.name=name; mesh.frustumCulled=false
    if(parent.startsWith('Shoulder.')) nodes.CHA.add(mesh) // sewn in a common coordinate space
    else {
      mesh.position.fromArray(rig[parent]).negate()
      nodes[parent].add(mesh)
    }
    const xyz=geo.attributes.position.array
    function update() {
      geo.attributes.position.needsUpdate=true
      geo.computeVertexNormals()
    }
    meshes[name]={mesh,xyz,rest,update}
    if(fx) {
      mesh.visible=false
      effects[name]={mesh,amount:fx.fx}
    }
    if(isArm) {
      const side=name.endsWith('.l')?-1:1, tag=side<0?'l':'r'
      let cuff
      const aim=centres[tag]={point:new Vector3()}
      arms.push((p,belly)=>{
        cuff??=fitSleeve(rig,side,[meshes['Sleeve.'+tag],meshes['Coverstitch.'+tag]])
        const joint=solveArm(rig,side,p[tag],belly)
        clearCheek(joint,Head.matrix,rig.Head,meshes.Bun.xyz)
        cuff(joint)
        joints[tag]=joint
        const palm=(side<0?u.leftPaw:u.rightPaw).value.copy(joint.path.at(-1))
        aim.point.copy(palm).lerp(joint.path[15],.32)
        aim.frame=joint.frames.at(-1)
        skinArm(xyz,part,joint,geo.attributes.along.array)
        geo.attributes.along.needsUpdate=true
        update()
      })
    }
    for(const [mat,idx,lod] of groups) if(part.nap && mat==='Ivory') {
      const fur=new InstancedBufferGeometry()
      fur.setIndex(new BufferAttribute(lod||idx,1))
      for(const [key,a] of Object.entries(geo.attributes)) fur.setAttribute(key,a)
      const shell=new Mesh(fur,fabric.make(name,mat,true))
      shell.frustumCulled=false; shell.renderOrder=1
      mesh.add(shell); shells.push(shell)
    }
  }
  const {CHA,Head,Tail}=nodes
  const jersey=sewShirt(meshes)
  let lastMix, lastBlink, angle=[0,0,0]
  function appearance(fur) {
    if(u.fur.value===fur)return
    u.fur.value=fur
    for(const mesh of shells)mesh.visible=fur>0
    for(const name of ['Ears','Coverstitch','Coverstitch.l','Coverstitch.r'])meshes[name].mesh.visible=fur>0
    effects.twinkle.mesh.visible=fur<1&&effects.twinkle.amount.value>.01
  }
  appearance(0)
  function expression(weights,blink) {
    blink*=1-(weights.stars||0)
    if(weights===lastMix && blink===lastBlink) return
    const changes=weights!==lastMix
    lastMix=weights; lastBlink=blink
    const base=Object.entries(weights).map(([key,w])=>[faces[key],w])
    angle=[0,0,0]; u.blush.value=0; u.brow.value=0;u.mouth.value=u.wet.value=0
    let left=0,right=0,tears=0
    for(const [f,w] of base) {
      for(let i=0;i<3;i++) angle[i]+=w*f.head[i]
      u.blush.value+=w*f.blush
      u.mouth.value+=w*f.mouth;u.wet.value+=w*f.wet
      if(f.brow) u.brow.value+=w
      left+=f.blink[0]*w; right+=f.blink[1]*w
      if(f.tear) tears+=w
    }
    left=mix(left,1,blink); right=mix(right,1,blink)
    u.blink.value.set(smooth(left*1.34)**.55,smooth(right*1.34)**.55)
    for(const name of Object.keys(faces.default.face)) {
      const eye=name==='Bun'||name.startsWith('Eye')
      if(!eye && !changes) continue
      const {mesh,rest,xyz,update}=meshes[name]
      if(name==='Tear film & drops') mesh.visible=tears>.08
      xyz.set(rest)
      for(const [f,w] of base) {
        addShape(xyz,rest,f.face[name],w)
        if(eye) f.layers.forEach((layer,i)=>{
          const weight=x=>w*Math.max(0,1-Math.abs(4*x-i-1))
          addShape(xyz,rest,layer[name],weight(left),weight(right))
        })
      }
      update()
    }
    if(!changes) return
    for(const [name,{mesh,amount:scale}] of Object.entries(effects)) {
      const flash=name==='twinkle'
      const active=base.filter(([f])=>flash?f.flash:f.fx===name)
      const amount=active.reduce((v,[,w])=>v+w,0)
      scale.value=smooth((amount-.18)/.74)
      mesh.visible=scale.value>.01&&(!flash||u.fur.value<1)
      if(!amount) continue
      const {xyz,rest,update}=meshes[name]
      xyz.set(rest)
      for(const [f,w] of active) addShape(xyz,rest,flash?f.flash:f.effect,w/amount)
      update()
    }
  }
  function legs(l,r,belly) {
    const {xyz,rest,update}=meshes.Hip
    xyz.set(rest)
    for(const key in feet) {
      const weight=x=>clamp(1-Math.abs(x-key)/10)
      addShape(xyz,rest,feet[key],weight(l),weight(r))
    }
    belly.apply(xyz)
    update()
  }
  // The seated belly can be lower than the soles. Ground the whole character
  // instead of scaling the hip separately and breaking the hem registration.
  function floor(camera,pitch) {
    const {xyz}=meshes.Hip
    const [l,r]=[new Vector3(0,0,9),new Vector3(0,0,9)]
    const e=CHA.matrix.elements
    for(let i=0;i<xyz.length;i+=3) {
      const x=xyz[i],y=xyz[i+1],z=xyz[i+2]
      if(z>.53) continue
      const h=x*e[2]+y*e[6]+z*e[10]+e[14]
      const foot=x<0?l:r
      if(h<foot.z) foot.set(x,y,h)
    }
    const sink=Math.max(0,.02-Math.min(l.z,r.z))
    CHA.position.z+=sink
    CHA.updateMatrixWorld(true)
    const world=CHA.matrixWorld
    const base=new Vector3().applyMatrix4(world)
    const tail=new Vector3(-1.5,.59,.06).applyMatrix4(Tail.matrixWorld)
    tail.z-=.6
    for(const [i,foot] of [l,r].entries()) {
      const height=foot.z+sink
      const back=clamp(-foot.y*.72,0,.32)
      foot.set(i ? .74 : -.74,foot.y+back,0).applyMatrix4(world)
      foot.z=height
    }
    ;[base,l,r,tail].forEach((v,i)=>ground[i](camera,pitch,v))
  }
  function frame(p,t,weights,blink,lookX,lookY,react,camera,pitch,quality,tap=0) {
    if(u.layers.value!==quality || shells[0].geometry.instanceCount!==quality) {
      u.layers.value=quality
      for(const shell of shells) shell.geometry.instanceCount=quality
    }
    expression(weights,blink)
    const breath=Math.sin(2.06*t), bob=.015*breath, sway=Math.sin(1.48*t)
    const belly=bellyField(p,breath,tap)
    legs(p.kickL,p.kickR,belly)
    const base=belly.at(rig.Tail[2])
    Tail.position.set(base.x,rig.Tail[1]*base.sy+base.y,base.z)
    const nod=p.nod+.78*angle[0]+lookY*6+.96*breath+8*react
    const tilt=p.tilt+.78*angle[1]+.95*sway+react*9
    const turn=p.turn+.78*angle[2]+lookX*11+1.15*Math.sin(.97*t)
    CHA.position.set(p.x,p.y,p.z+.093*Math.max(react,0))
    CHA.rotation.set(p.lean*rad,p.sway*rad,p.twist*rad,'YXZ')
    Head.position.fromArray(rig.headOffset)
    Head.position.z+=rig.Head[2]+bob+Math.min(.11,.0038*(Math.abs(nod)+Math.abs(tilt)))
    Head.rotation.set(nod*rad,tilt*rad,turn*rad,'YXZ')
    Tail.rotation.set(-p.lean*rad,(p.tail+2.5*Math.sin(2.37*t)+react*6)*rad,(6.5*sway+6*react)*rad,'ZXY')
    const flutter=Math.sin(8*t)*Math.pow(Math.max(0,Math.cos(1.51*t)),10)
    u.twitch.value.set(.028*breath+.104*flutter+.21*react,-.035*sway-.07*flutter-.21*react)
    Head.updateMatrix()
    for(const setArm of arms) setArm(p,belly)
    jersey(joints,belly)
    CHA.updateMatrix()
    floor(camera,pitch)
    u.toBody.value.copy(CHA.matrixWorld).invert()
    u.toHead.value.copy(Head.matrixWorld).invert()
  }
  // Camera inspection only: never change the pose, shell count or lighting.
  function focus(tag,isolate,view,camera,target){
    if(isolate)for(const [name,{mesh}] of Object.entries(meshes)) {
      if(!['Forearm.','Sleeve.','Coverstitch.'].some(prefix=>name===prefix+tag))mesh.visible=false
    }
    const {point,frame}=centres[tag], middle=point.clone().applyMatrix4(CHA.matrixWorld)
    if(view==='palm'||view==='dorsal') {
      // Face the transported palm plane. Tip up, with a slight tilt toward
      // the crown so the shoulder isn't between the lens and the paw.
      const q=CHA.quaternion.clone().multiply(frame)
      camera.up.set(0,0,1).applyQuaternion(q)
      camera.position.set(0,view==='palm'?1:-1,.41).applyQuaternion(q).normalize().multiplyScalar(12).add(middle)
      camera.lookAt(middle)
    } else camera.position.sub(target).add(middle)
  }
  function detail(region) {
    if(region==='tail')return new Vector3(-1.05,.48,0).applyMatrix4(Tail.matrixWorld)
    return new Vector3(0,-.06,region==='belly'?.94:1.54).applyMatrix4(CHA.matrixWorld)
  }
  return {appearance,frame,focus,detail,dispose(){
    scene.traverse(m=>{
      if(!m.isMesh) return
      m.geometry.dispose()
      for(const mat of [].concat(m.material)) mat.dispose()
    })
    fabric.dispose()
  }}
}
