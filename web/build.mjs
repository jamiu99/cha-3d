import { build } from 'esbuild'
import { readFileSync as read, writeFileSync as write, mkdirSync } from 'node:fs'
import { inflateSync, deflateSync } from 'node:zlib'
import { MeshoptSimplifier as simplify } from 'meshoptimizer'
import { unpack } from './src/data.js'

// Reuse vertex buffers, but simplify the index buffers for the repeated coat.
// Thin trim and shape-changing socket borders matter more than flat surfaces.
await simplify.ready
const bin=read('assets/cha.bin'), {parts}=unpack(bin)
const raw=inflateSync(bin), n=raw.readUInt32LE()
const header=JSON.parse(raw.subarray(4,4+n)), data=[raw.subarray(4+n+(n&1))]
let offset=data[0].length, count=0
for(const [name,p] of Object.entries(parts)) {
  if(!p.nap) continue
  const target={Bun:14800,Brush:5900,Hip:6500}[name]??(p.section?4120:1320)
  for(const [i,[mat,indices]] of p.groups.entries()) {
    if(mat!=='Ivory') continue
    const mask=Float32Array.from(p.nap,x=>x/255)
    // Preserve the crown, the short transition at the tail root and the
    // elbow rings that can bend in either direction after export.
    const lock=Uint8Array.from(mask,(_,i)=>Number(name==='Bun' && p.rest[3*i+2]>3.48 && p.rest[3*i]>.66 ||
      name==='Brush' && i<5*168 && i%4===0 ||
      p.section && i%header.rig.arm.sides%4===0 && i*3<p.stride*header.rig.arm.rings))
    const [simple]=simplify.simplifyWithAttributes(Uint32Array.from(indices),p.rest,3,mask,1,[.051],lock,3*target,.012,['LockBorder'])
    const ids=Uint16Array.from(simple)
    header.parts[name].groups[i].push([offset,ids.length])
    data.push(Buffer.from(ids.buffer,ids.byteOffset,ids.byteLength)); offset+=ids.byteLength
    count+=ids.length/3
  }
}
const json=Buffer.from(JSON.stringify(header)), size=Buffer.alloc(4)
size.writeUInt32LE(json.length)
const blob=deflateSync(Buffer.concat([size,json,Buffer.alloc(json.length%2),...data]),{level:9})
const bundle=await build({entryPoints:['src/index.js'],format:'iife',platform:'browser',target:'es2020',
  loader:{'.css':'text'}, define:{CHA_DATA:JSON.stringify(blob.toString('base64')),
  CHA_POSTERS:JSON.stringify(Object.fromEntries([['vinyl','front'],['fur','fur']].map(([look,file])=>
    [look,'data:image/webp;base64,'+read(`assets/${file}.webp`).toString('base64')])) )},
  bundle:true,minify:true,legalComments:'inline',write:false,
  footer:{js:['three','fflate'].map(name=>`/*! ${name}\n${read(`node_modules/${name}/LICENSE`,'utf8')}\n*/`).join('\n')}})
const js=bundle.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')
const page=read('src/demo.html','utf8').replace('/* viewer */',()=>js)
if(Buffer.byteLength(js)>9e6) throw new Error('Bundle exceeds 9 MB')
mkdirSync('dist',{recursive:true})
write('dist/viewer.js',js); write('demo.html',page)
console.log(`${count} shell triangles; viewer.js ${Buffer.byteLength(js)} B, demo.html ${Buffer.byteLength(page)} B`)
if(Buffer.byteLength(page)>15e6) throw new Error('Demo exceeds 15 MB')
