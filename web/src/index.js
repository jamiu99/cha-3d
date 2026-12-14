import { WebGLRenderer, Scene, OrthographicCamera, Raycaster } from 'three'
import { aimCamera, frameCamera } from './framing.js'
import { modelData, puppet } from './model.js'
import { recoil } from './belly.js'
import { icon, thumbnail } from './icons.js'
import { actions, pose, enter, entryTime, rad, clamp, smooth, mix } from './motion.js'
import css from './viewer.css'

const labels={default:'日常',squeeze:'眯眼笑',wink:'调皮',omg:'震惊'}
const expressions=['default','laugh','squeeze','wink','stars','bashful','love','proud','sly','sleepy','surprise','omg','puzzled','awkward','dizzy','please','bawl','angry','disdain','speechless']
const tool=(name,label,content='')=>`<button type="button" data-tool="${name}" title="${label}" aria-label="${label}">${icon(name)}${content}</button>`
const help=(a,b,c)=>`<span>${icon('orbit')}${a}</span><span>${icon('zoom')}${b}</span><span>${icon('hand')}${c}</span>`
function interfaceHTML(faces) {
  return `<style>${css}</style><div class="cha-layout">
  <div class="cha-theatre"><div class="cha-stage">
    <canvas class="cha-canvas" aria-label="互动的猹，拖动旋转，双击复位" tabindex="0"></canvas>
    <div class="cha-toolbar"><div class="cha-tools cha-looks" role="group" aria-label="质感"><button type="button" data-look="vinyl">软胶</button><button type="button" data-look="fur">绒毛</button></div><div class="cha-tools">${tool('camera','保存照片','拍照')}</div><div class="cha-tools">${tool('expand','全屏')}</div></div>
    <div class="cha-toolbar cha-bottom"><div class="cha-tools">${tool('minus','缩小')}<output>100%</output>${tool('plus','放大')}<i class="cha-rule"></i>${tool('reset','复位')}</div></div>
  </div>
  <div class="cha-help cha-desktop">${help('拖动旋转','滚轮缩放','双击复位')}</div>
  <div class="cha-help cha-mobile">${help('滑动旋转','双指缩放','双击复位')}</div>
  </div><div class="cha-controls">
    <div class="cha-group" role="group" aria-label="表情">
      <div class="cha-head"><strong>${icon('face')}表情</strong>${tool('shuffle','随机表情','随机')}</div>
      <div class="cha-keys">${expressions.map(k=>`<button type="button" data-expr="${k}">${thumbnail(k)}${labels[k]||faces[k].label}</button>`).join('')}</div>
    </div>
    <div class="cha-group" role="group" aria-label="动作">
      <div class="cha-head"><strong>${icon('move')}动作</strong>${tool('pause','暂停','暂停')}</div>
      <div class="cha-keys cha-acts">${Object.entries(actions).map(([k,label])=>`<button type="button" data-act="${k}">${label}</button>`).join('')}</div>
    </div>
  </div></div>`
}
function mountCha(container,{background='#f4f4f2',look='vinyl'}={}) {
  if(look!=='fur')look='vinyl'
  const view=document.createElement('div')
  view.className='cha-view'
  const $=selector=>view.querySelector(selector)
  const controller=new AbortController()
  const listen=(target,type,fn,opts)=>target.addEventListener(type,fn,{...opts,signal:controller.signal})
  const setBackground=color=>{
    if(typeof color==='number') color='#'+color.toString(16).padStart(6,'0')
    view.style.setProperty('--paper',color)
  }
  setBackground(background)
  const canvas=document.createElement('canvas')
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true})
  container.appendChild(view)
  if(!gl) {
    view.innerHTML=`<style>${css}</style><div class="cha-stage"><img class="cha-still" alt="穿绿色短袖的猹"></div>`
    const setLook=key=>{if(key==='vinyl'||key==='fur')$('img').src=CHA_POSTERS[key]}
    setLook(look)
    return {setBackground,setLook,setAction(){},setExpression(){},dispose:()=>view.remove()}
  }
  view.innerHTML=interfaceHTML(modelData().faces)
  const stage=$('.cha-stage'), placeholder=$('canvas')
  for(const {name,value} of placeholder.attributes) canvas.setAttribute(name,value)
  placeholder.replaceWith(canvas)
  const renderer=new WebGLRenderer({canvas,context:gl,alpha:true,antialias:true})
  const camera=new OrthographicCamera(-1,1,1,-1,.1,40)
  camera.up.set(0,0,1)
  const scene=new Scene(), actor=puppet(scene)
  const q=new URLSearchParams(location.search)
  const numeric=(k,d)=>q.has(k)&&Number.isFinite(+q.get(k))?+q.get(k):d
  let expr=expressions.includes(q.get('expr'))?q.get('expr'):'default'
  let act=Object.hasOwn(actions,q.get('act'))?q.get('act'):'idle'
  let paused=q.has('t'), time=Math.max(0,numeric('t',0)), cycle=time, sinceChange=1
  const paw=paused&&['l','r'].includes(q.get('paw'))?q.get('paw'):null
  const detail=paused&&['tail','shoulders','belly'].includes(q.get('detail'))?q.get('detail'):null
  // Turntable centres from the four orthographic look plates.
  const plate=paused&&q.has('plate')?({0:-.30,90:.26,180:.30,'-39':-.675})[numeric('yaw',0)]:undefined
  if(plate!==undefined)stage.querySelectorAll('.cha-toolbar').forEach(el=>el.hidden=true)
  // Freeze an explicit inspection phase, but let real taps play even when
  // the action clock is paused. A virtual-time screenshot may span many RAFs.
  let frozenTap=paused&&q.has('tap'), tapTime=frozenTap?clamp(numeric('tap',2),0,2):2
  let prevPose, current=pose(act,cycle), weights={[expr]:1}, prevWeights
  if(paused&&Object.hasOwn(actions,q.get('from'))) {
    const start=Math.max(0,numeric('start',0))
    prevPose=pose(q.get('from'),start)
    cycle-=entryTime; time+=start
  }
  const pick=(type,key)=>view.querySelectorAll(`[data-${type}]`).forEach(b=>b.setAttribute('aria-pressed',b.dataset[type]===key))
  pick('expr',expr); pick('act',act); pick('look',look)
  let fur=Number(look==='fur'), startFur=fur, lookTime=1
  function setLook(key) {
    if(dead||key===look||(key!=='vinyl'&&key!=='fur'))return
    look=key;pick('look',look);startFur=fur;lookTime=0;request()
  }
  const updatePause=()=>{
    const b=$('[data-tool=pause]')
    b.title=paused?'继续':'暂停'; b.setAttribute('aria-label',b.title)
    b.innerHTML=icon(paused?'play':'pause')+b.title
  }
  updatePause()
  let zoom=clamp(numeric('zoom',1),.62,3.1), zoomGoal=zoom
  let yaw=numeric('yaw',0)*rad,pitch=clamp(numeric('pitch',plate===undefined?3:0),0,62)*rad,yawGoal=yaw,pitchGoal=pitch
  let lookX=0,lookY=0,goalX=0,goalY=0, reactTime=5, nextBlink=2+Math.random()*3, blinkTime=2
  let width=1,height=1,quality=20,scale=1,visible=true,dead=false,dirty=true,raf=0,last=0,slow=0
  const resize=()=>{
    width=Math.max(1,stage.clientWidth); height=Math.max(1,stage.clientHeight)
    const ratio=Math.min(Math.max(devicePixelRatio,1.32),2,Math.sqrt(1350000/(width*height)))*scale
    renderer.setSize(Math.round(width*ratio),Math.round(height*ratio),false)
    dirty=true; request()
  }
  function draw(dt) {
    if(!paused) {
      time+=dt; cycle+=dt
      nextBlink-=dt; blinkTime+=dt
      if(nextBlink<0) {blinkTime=0; nextBlink=Math.random()<.13?.34:2.3+Math.random()*4}
    }
    sinceChange+=dt; reactTime+=dt;lookTime+=dt
    fur=mix(startFur,Number(look==='fur'),smooth(lookTime/.26))
    actor.appearance(fur)
    if(!paused) frozenTap=false
    if(!frozenTap) tapTime+=dt
    if(prevWeights) {
      const t=smooth(sinceChange/.32)
      weights={}
      for(const k in prevWeights) if((1-t)*prevWeights[k]>.0001) weights[k]=(1-t)*prevWeights[k]
      weights[expr]=(weights[expr]||0)+t
      if(t===1) prevWeights=null
    }
    current=cycle<0?enter(prevPose,act,cycle+entryTime):pose(act,cycle)
    if(cycle>=0) prevPose=null
    const ease=(a,b,k)=>Math.abs(a-b)<.0001?b:mix(a,b,1-Math.exp(-k*dt))
    lookX=ease(lookX,goalX,5);lookY=ease(lookY,goalY,5)
    yaw=ease(yaw,yawGoal,20);pitch=ease(pitch,pitchGoal,20);zoom=ease(zoom,zoomGoal,18)
    const view={width,height,yaw,pitch,zoom,plate,paw,detail}
    const target=aimCamera(camera,current,view)
    const react=reactTime<.82?Math.sin(reactTime*13)*Math.exp(-reactTime*3.55):0
    const blink=Math.max(smooth(blinkTime/.092)*smooth((.233-blinkTime)/.13),smooth(reactTime/.066)*smooth((.19-reactTime)/.114))
    actor.frame(current,time,weights,blink,lookX,lookY,react,camera,pitch,quality,recoil(tapTime))
    frameCamera(camera,scene,view)
    if(paw)actor.focus(paw,q.has('isolate'),q.get('view'),camera,target)
    else if(detail)camera.position.sub(target).add(actor.detail(detail))
    renderer.render(scene,camera)
    dirty=!!(lookTime<.26||prevWeights||reactTime<.82||(!frozenTap&&tapTime<1.08)||yaw!==yawGoal||pitch!==pitchGoal||zoom!==zoomGoal||lookX!==goalX||lookY!==goalY)
  }
  function request() {
    if(!raf&&!dead&&!document.hidden&&visible) raf=requestAnimationFrame(loop)
  }
  function loop(now) {
    raf=0
    if(dead||document.hidden||!visible) return
    const dur=last?now-last:0
    if(!paused && dur>35) slow+=1
    else slow=Math.max(0,slow-.33)
    if(slow>13 && quality>10) {
      quality-=5;scale*=.87;slow=0;resize()
    }
    draw(Math.min(.082,dur/1000));last=now
    if(!paused||dirty) request(); else last=0
  }
  function stop() {cancelAnimationFrame(raf);raf=last=0}
  const observer=new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting
    if(visible) request();else stop()
  })
  observer.observe(stage)
  const sizeObserver=new ResizeObserver(resize)
  sizeObserver.observe(stage)
  listen(document,'visibilitychange',()=>document.hidden?stop():request())
  listen(canvas,'webglcontextrestored',request)
  function setExpression(key) {
    if(dead || !expressions.includes(key)||expr===key) return
    expr=key;pick('expr',expr);sinceChange=0;prevWeights=weights;request()
  }
  function setAction(key) {
    if(dead||!Object.hasOwn(actions,key)) return
    const fromRest=act==='idle'&&!prevPose&&['wave','jump','bow','cheeks'].includes(key)
    act=key;pick('act',act);prevPose=current;cycle=fromRest?0:-entryTime
    paused=false;updatePause();request()
  }
  function changeZoom(z) {
    zoomGoal=clamp(z,.62,3.1)
    $('output').value=Math.round(zoomGoal*100)+'%';request()
  }
  function reset() {
    yaw%=2*Math.PI
    if(Math.abs(yaw)>Math.PI) yaw-=Math.sign(yaw)*2*Math.PI
    yawGoal=goalX=goalY=0;pitchGoal=3*rad;changeZoom(1)
  }
  function photo() {
    draw(0)
    const image=document.createElement('canvas'); image.width=canvas.width; image.height=canvas.height
    const ctx=image.getContext('2d')
    ctx.fillStyle=getComputedStyle(stage).backgroundColor;ctx.fillRect(0,0,image.width,image.height)
    ctx.drawImage(canvas,0,0)
    const a=document.createElement('a');a.href=image.toDataURL();a.download='猹.png';a.click()
  }
  const full=()=>{
    const b=$('[data-tool=expand]'), on=document.fullscreenElement===stage||stage.classList.contains('cha-wide')
    b.title=on?'退出全屏':'全屏';b.setAttribute('aria-label',b.title);b.innerHTML=icon(on?'shrink':'expand')
    resize()
  }
  listen(document,'fullscreenchange',full)
  const toggleWide=()=>{stage.classList.toggle('cha-wide');full()}
  const buttons={reset, camera:photo, minus:()=>changeZoom(zoomGoal/1.2),plus:()=>changeZoom(zoomGoal*1.2),
    pause(){paused=!paused;updatePause();request()},
    shuffle(){const others=expressions.filter(k=>k!==expr);setExpression(others[Math.floor(Math.random()*others.length)])},
    expand(){
      if(document.fullscreenElement===stage) document.exitFullscreen()
      else if(stage.requestFullscreen&&!stage.classList.contains('cha-wide')) stage.requestFullscreen().catch(toggleWide)
      else toggleWide()
    }}
  listen(view,'click',e=>{
    const b=e.target.closest('button')?.dataset
    if(b?.tool) buttons[b.tool]()
    else if(b?.look) setLook(b.look)
    else if(b?.expr) setExpression(b.expr)
    else if(b?.act) setAction(b.act)
  })
  const pointers=new Map()
  let dragged=false,lastTap=-1000
  const pinch=()=>{const [a,b]=pointers.values();return Math.max(2,Math.hypot(a.x-b.x,a.y-b.y))}
  const point=e=>{const r=canvas.getBoundingClientRect();return {x:2*(e.clientX-r.left)/r.width-1,y:2*(e.clientY-r.top)/r.height-1}}
  listen(canvas,'pointerdown',e=>{
    if(e.button!==0) return
    canvas.setPointerCapture(e.pointerId)
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,ox:e.clientX,oy:e.clientY})
    dragged=pointers.size>1;goalX=goalY=0;request()
  })
  listen(canvas,'pointermove',e=>{
    const p=pointers.get(e.pointerId)
    if(!p) {
      if(e.pointerType==='mouse'&&!paused) {
        const v=point(e); goalX=v.x;goalY=v.y;request()
      }
      return
    }
    const dx=e.clientX-p.x,dy=e.clientY-p.y, dist=pointers.size===2?pinch():0
    p.x=e.clientX;p.y=e.clientY
    if(Math.hypot(p.x-p.ox,p.y-p.oy)>4) dragged=true
    if(dist) changeZoom(zoomGoal*pinch()/dist)
    else if(dragged) {
      yawGoal-=dx*4.9/Math.min(width,height)
      pitchGoal=clamp(pitchGoal+dy*2.7/height,0,62*rad);request()
    }
  })
  listen(canvas,'pointerleave',()=>{goalX=goalY=0;request()})
  listen(canvas,'lostpointercapture',e=>pointers.delete(e.pointerId))
  listen(canvas,'pointerup',e=>{
    if(!pointers.delete(e.pointerId)||dragged) return
    if(e.timeStamp-lastTap<330) {reset();lastTap=-1000;return}
    lastTap=e.timeStamp
    const {x,y}=point(e),ray=new Raycaster()
    ray.setFromCamera({x,y:-y},camera)
    const targets=[]
    scene.traverseVisible(m=>{if(m.isMesh && m.name) {m.geometry.computeBoundingSphere();targets.push(m)}})
    const [hit]=ray.intersectObjects(targets,false)
    if(hit) {
      const {object,point}=hit,local=object.worldToLocal(point)
      if(['Mint','Coverstitch','Hip'].includes(object.name)&&local.y<-.22&&local.z>.22&&local.z<1.54) {
        frozenTap=false;tapTime=0
      } else reactTime=0
      request()
    }
  })
  listen(canvas,'dblclick',reset)
  listen(canvas,'wheel',e=>{e.preventDefault();changeZoom(zoomGoal*Math.exp(-e.deltaY*(e.deltaMode?.04:.0014)))},{passive:false})
  listen(canvas,'keydown',e=>{
    if(e.key==='ArrowLeft') yawGoal-=.22
    else if(e.key==='ArrowRight') yawGoal+=.22
    else if(e.key==='ArrowUp'||e.key==='ArrowDown') pitchGoal=clamp(pitchGoal+(e.key==='ArrowUp'?.12:-.12),0,62*rad)
    else if(e.key==='+'||e.key==='=') buttons.plus()
    else if(e.key==='-') buttons.minus()
    else if(e.key==='0') reset()
    else if(e.key==='Enter') reactTime=0
    else return
    e.preventDefault();request()
  })
  resize(); changeZoom(zoom)
  function dispose() {
    if(dead) return
    dead=true;stop();controller.abort();observer.disconnect();sizeObserver.disconnect()
    actor.dispose();renderer.dispose();view.remove()
  }
  return {setBackground,setAction,setExpression,setLook,dispose}
}
window.mountCha=mountCha
