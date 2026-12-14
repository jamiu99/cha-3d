import {Matrix4,Vector3} from 'three'
import {smooth} from './motion.js'

// Aim before posing: the contact shadows are billboards facing the camera.
export function aimCamera(camera,p,{yaw,pitch,height,zoom,plate}) {
  const {sin,cos}=Math
  const lift=p.focus*.28+1.28*Math.max(0,1-1/zoom)
  const centreY=.31-.40*smooth((p.lean-9)/19)
  const x=plate??((-.34*cos(yaw)+centreY*sin(yaw)+p.focus*.19)/Math.max(1,zoom*zoom))
  const target=new Vector3(x*cos(yaw),x*sin(yaw),plate===undefined?(height<450?1.72:1.82)+lift:1.82)
  camera.position.set(sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)).multiplyScalar(12).add(target)
  camera.lookAt(target)
  return target
}

// Orthographic support in camera space, not a projected world AABB (which
// wastes a lot of space when the tail points toward the lens). The named
// meshes carry the posed skins; their fur instances share those vertices.
const localToView=new Matrix4()
function silhouette(camera,scene) {
  let left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity
  camera.updateMatrixWorld()
  scene.traverseVisible(mesh=>{
    if(!mesh.isMesh||!mesh.name)return // shadow planes and duplicate shells
    const e=localToView.multiplyMatrices(camera.matrixWorldInverse,mesh.matrixWorld).elements
    const a=mesh.geometry.attributes.position.array,{defines,uniforms}=mesh.material[0]
    const ear=defines.EAR,twitch=uniforms.twitch.value
    const fx=defines.EFFECT&&uniforms.fxOrigin.value,scale=fx?uniforms.fx.value:1
    const pad=defines.BROWS ? .069 : Number(defines.PILE||0)
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity
    for(let i=0;i<a.length;i+=3) {
      let x=a[i],y=a[i+1],z=a[i+2]
      // Account for the vertex-only motion in material.js before projection.
      if(ear&&z>3.19) {
        const w=smooth((z-3.19)/.42)*smooth((Math.abs(x)-.28)/.38)*(1-smooth(y/.5))*(x<0?twitch.x:twitch.y)
        x+=w*(z-3.22);z-=w*(x-(x<0?-.65:.95))
      } else if(fx) {
        x=x*scale+Math.sign(x)*fx.x*(1-scale);y=y*scale+fx.y*(1-scale);z=z*scale+fx.z*(1-scale)
      }
      const u=e[0]*x+e[4]*y+e[8]*z+e[12],v=e[1]*x+e[5]*y+e[9]*z+e[13]
      x0=Math.min(x0,u);x1=Math.max(x1,u);y0=Math.min(y0,v);y1=Math.max(y1,v)
    }
    left=Math.min(left,x0-pad);right=Math.max(right,x1+pad)
    bottom=Math.min(bottom,y0-pad);top=Math.max(top,y1+pad)
  })
  return {left,right,bottom,top}
}

// Keep the existing composition in the safe region. Ease into a pan just
// before an edge reaches it, without a time filter that can lag behind a paw.
function pan(lo,hi,span) {
  const mid=(lo+hi)/2,slack=Math.max(0,(span*.92-(hi-lo))/2)
  const excess=Math.abs(mid)-slack,knee=Math.min(.15,slack)
  if(excess>=knee)return Math.sign(mid)*excess
  return Math.sign(mid)*Math.max(0,excess+knee)**2/(4*knee)
}

export function frameCamera(camera,scene,{width,height,zoom,plate,paw,detail}) {
  const aspect=width/height
  let span=plate===undefined?Math.max(height<450?5.37:5.02,4.54/aspect):4.48/aspect
  let x=0,y=0
  // Inspection cameras have intentional crops. Fade out the guard as the
  // user zooms in, so 100% never acts as a hard stop on the zoom control.
  const guard=1-smooth((zoom-1)/.4)
  if(guard&&plate===undefined&&!paw&&!detail) {
    const {left,right,bottom,top}=silhouette(camera,scene)
    // Only change scale if even a perfectly centred silhouette would not
    // fit. Reserve 3.4% on each side to allow for pixel rounding and AA.
    const fit=Math.max(span,(right-left)/(.932*aspect),(top-bottom)/.932)
    x=guard*pan(left,right,fit*aspect);y=guard*pan(bottom,top,fit)
    span+=(fit-span)*guard
  }
  const h=span/(2*zoom),w=h*aspect
  camera.left=x-w;camera.right=x+w;camera.bottom=y-h;camera.top=y+h
  camera.updateProjectionMatrix()
}
