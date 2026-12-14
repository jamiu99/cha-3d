import {DataTexture, RepeatWrapping, LinearFilter, ShaderMaterial, DoubleSide, FrontSide, Vector2, Vector3, Matrix4} from 'three'

function fibreMap() {
  // Fixed seeds keep individual tufts rooted when the camera or the pose moves.
  const a=new Uint8Array(512*512*4)
  let x=871
  for(let i=0; i<a.length; i++) {
    x^=x<<13; x^=x>>>17; x^=x<<5
    a[i]=x&255
  }
  const t=new DataTexture(a,512,512)
  t.wrapS=t.wrapT=RepeatWrapping
  t.magFilter=t.minFilter=LinearFilter
  t.needsUpdate=true
  return t
}

const vertexShader=`
uniform vec2 twitch, blink;
uniform float layers, brow, fx, fur;
#ifdef BUN
  attribute float concha;
#endif
uniform vec3 fxOrigin;
uniform vec3 leftPaw,rightPaw;
uniform mat4 toBody, toHead;
attribute vec3 bindPos;
#ifdef ARM
  attribute vec3 along;
#endif
attribute vec4 trim;
varying vec3 n, pos;
varying vec2 yarn;
varying float ao;
#ifdef PLUSH
  varying vec3 light, root;
  varying float height, nap;
#endif

void main(){
  vec3 p=position;
  #ifdef EAR
    float flap=p.x<0. ? twitch.x : twitch.y;
    float w=smoothstep(3.19,3.61,p.z)*smoothstep(.28,.66,abs(p.x))*(1.-smoothstep(.0,.5,p.y));
    p.x+=w*flap*(p.z-3.22);
    p.z-=w*flap*(p.x-(p.x<0.?-.65:.95));
  #endif
  #ifdef BROWS
    // Hidden brows are tucked into the skull in Blender. Let the thin stroke
    // grow on top of the nap instead of passing through several shells.
    if(p.z>2.69 && brow>.005) p.y-=.069*(1.-brow);
  #endif
  #ifdef EFFECT
    vec3 centre=fxOrigin;
    centre.x*=sign(p.x);
    float scale=fx;
    #ifdef FLASH
      scale*=1.-fur;
    #endif
    p=mix(centre,p,scale);
  #endif
  n=normalize(normalMatrix*normal);
  pos=p;
  ao=1.;
  vec3 body=(toBody*modelMatrix*vec4(p,1.)).xyz;
  #ifdef PLUSH
    root=bindPos;
    nap=max(trim.x,max(trim.z*blink.x,trim.w*blink.y));
    #ifdef HIP
      // The leg openings slide around the ellipsoid when sitting. Vertices
      // previously tucked under the hem need fur when they roll into view.
      nap=(1.-smoothstep(.60,.712+.046*abs(p.x),pos.z))*(1.-.71*trim.y);
    #endif
    #ifdef SHELL
      height=1.-float(gl_InstanceID)/layers;
      vec3 down=vec3(0.,0.,-.59);
      #ifdef TAIL
        down=vec3(-.48,.19,-.36);
      #endif
      vec3 tousle=sin(bindPos.yzx*114.+bindPos.zxy*46.)*.22 + .12*cos(183.*bindPos.zxy);
      #ifdef ARM
        down=along*.54;
        tousle*=.53;
      #endif
      vec3 dir=normalize(normal+(down+tousle)*(.6+.4*height));
      p+=dir*(height*nap*PILE*fur);
    #else
      height=0.;
    #endif
    // Display-space roll-off for broad studio boxes. Wrapped fill keeps the
    // terminator soft; the thin warm rim transmits light without a hard glint.
    float key=dot(n,vec3(-.55,.58,.6));
    float rim=pow(1.-max(0.,n.z),2.);
    float shade=.805+.182*smoothstep(-.64,.71,key)-.031*rim+.016*n.y;
    vec3 tint=mix(vec3(1.,.993,.989),vec3(1.,.991,.975),fur);
    tint+=vec3(.014,.005,.002)*rim*(1.-fur);
    #ifdef ARM
      vec3 skull=(toHead*modelMatrix*vec4(pos,1.)).xyz-vec3(0.,0.,.20);
      float gap=length(skull*vec3(.735,.92,1.07));
      shade-=.054*(1.-smoothstep(-.57,.41,n.y))+.019*(1.-smoothstep(.02,.57,n.z));
      ao-=.165*(1.-smoothstep(.89,1.18,gap));
      ao-=.055*trim.y;
      float side=length(body.xy*vec2(.94,1.18));
      ao-=.125*(1.-smoothstep(.97,1.32,side));
      tint+=vec3(-.022,.002,-.025)*(1.-smoothstep(1.,1.38,side));
    #else
      ao-=.31*trim.y*fur;
    #endif
    #ifdef BUN
      vec3 below=pos-vec3(.03,-1.13,2.486);
      ao-=.21*exp(-64.*dot(below,below));
      // A smooth jaw gradient and a little green bounce at the point of
      // contact. Both are evaluated on the sculpt, not in screen pixels.
      float jaw=1.-smoothstep(1.71+fur*.064,2.32-.135*fur,pos.z);
      shade=.97-.105*pow(max(0.,n.x),2.)-.033*rim+.005*n.y;
      shade-=jaw*(.149+.003*fur)+.022*max(0.,-n.y);
      tint+=vec3(-.017,.001,-.025)*jaw*jaw*(1.-fur);
      vec2 ear=(pos.xz-vec2(.924,3.326))/vec2(.098,.075);
      float well=exp(-dot(ear,ear))*smoothstep(.025,.153,-pos.y);
      ao-=(.098*concha+.165*well)*(1.-fur);
      float contact=min(distance(body,leftPaw),distance(body,rightPaw));
      ao-=.32*(1.-smoothstep(.19,.48,contact));
    #endif
    #ifdef HIP
      float hem=.605+.077*pow(abs(body.x)*.85,2.)-.018*body.y;
      ao-=.015+.235*smoothstep(hem-.116,hem+.013,p.z)+.039*(1.-smoothstep(.0,.112,p.z));
      ao-=.085*(1.-smoothstep(.0,.64,abs(p.x)))*(1.-smoothstep(.2,.72,abs(p.y)));
    #endif
    #ifdef TAIL
      ao-=.092*(1.-smoothstep(.78,1.6,length(body.xy)));
      // Soft penumbra from the near paw, especially on the backswing. Keep
      // this in view space so it disappears when the tail is in front.
      vec3 delta=mat3(viewMatrix)*transpose(mat3(toBody))*(body-leftPaw);
      ao-=.083*smoothstep(.04,.31,-delta.z)*(1.-smoothstep(.21,.57,length(delta.xy)));
    #endif
    light=tint*min(.976,shade)*ao;
    #ifdef TAIL
      // Invert brush.knot's tilted coordinate frame. Both flanks share
      // arc and elevation, with no discontinuity at the wrap of the tube.
      // Read the dye near the visible surface of the pile. Otherwise a gap
      // between strands exposes a stripe displaced by a full hair length
      // when seen obliquely. Leave some parallax and ease off at the rim.
      vec3 eye=vec3(modelViewMatrix[0].z,modelViewMatrix[1].z,modelViewMatrix[2].z);
      float depth=.032*fur*nap-dot(p-root,normal);
      vec3 coat=p+eye*depth*(.77*smoothstep(.12,.62,n.z)/max(n.z,.42));
      float r=dot(coat.xy-vec2(0.,.650),vec2(-.93,.356))/.969788;
      float b=.205+.104*r+.238*smoothstep(.32,1.723,r);
      float h=(coat.z-.576+.065*sin(r*1.91)-.009*r)/(.895*b);
      yarn=vec2(r+.145*h-.039*h*h,h);
    #endif
  #endif
  #ifdef KNIT
    yarn=uv;
    // Approximate the lower jaw in its moving frame. AO tracks head tilt
    // and nods, with no collar geometry or fixed stripe around the neck.
    vec3 skull=(toHead*modelMatrix*vec4(pos,1.)).xyz;
    vec2 xy=skull.xy*vec2(.79,1.02);
    float gap=-.62-skull.z+.115*dot(xy,xy);
    ao-=.344*(1.-smoothstep(-.018,.162,gap))*(1.-smoothstep(.74,1.09,length(xy)));
    float contact=min(distance(body,leftPaw),distance(body,rightPaw));
    ao-=.24*(1.-smoothstep(.19,.46,contact));
    // One field for both panels; switching UV charts must not leave a step
    // in brightness where the sleeve meets the jersey.
    float pit=abs(body.x)+.35*(body.z-1.3);
    ao-=.216*smoothstep(.80,.99,pit)*smoothstep(1.08,1.24,body.z)
          *(1.-smoothstep(1.,1.207,pit))*(1.-smoothstep(1.32,1.655,body.z));
  #endif
  gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
}`

const fragmentShader=`
varying vec3 n,pos;
varying float ao;
varying vec2 yarn;
uniform sampler2D noiseTex;
uniform float blush, fur, mouth, wet;
#ifdef PLUSH
  varying vec3 light,root;
  varying float height,nap;
#endif
uniform int dye;
void main(){
  vec3 col;
  #ifdef PLUSH
    // Project the same noise column all the way up each combed strand. The
    // independent channels vary density, tint and tip length. Opaque surviving
    // samples write depth, so eyes, paws and seams can occlude the pile.
    vec3 p=root;
    #ifdef ARM
      p*=1.2;
    #endif
    vec3 a=abs(cross(dFdx(p),dFdy(p)));
    vec2 st=(a.z>max(a.x,a.y) ? p.xy : a.x>a.y ? p.yz : p.xz);
    vec4 seed=texture2D(noiseTex,st*.476);
    #ifdef TAIL
      // Two signed-distance capsules. Filter *before* discarding shell
      // fragments; individual fibre roots carry only a tiny edge variation.
      float farBar=step(1.5395,yarn.x);
      float d=length(vec2(yarn.x-mix(1.365,1.714,farBar),
                     max(0.,abs(yarn.y)*mix(.486,.553,farBar)-mix(.153,.177,farBar))))-.061;
      float aa=clamp(.68*fwidth(d)+.002*fur,.003,.032);
      float white=smoothstep(-aa,aa,d+(seed.a-.5)*.006);
    #endif
    #ifdef SHELL
      if(nap<.04 || seed.r < .36+height*.58+(seed.b-.5)*.17) discard;
      float fibre=.925+.097*height+(seed.g-.5)*.12;
    #else
      float fibre=.938+(seed.g-.5)*.098;
    #endif
    float contrast=.255+.105*smoothstep(.38,.96,n.z);
    #ifdef ARM
      contrast*=.71;
    #endif
    col=light*mix(1.,mix(.998,fibre+.025,smoothstep(.0,.55,nap)*contrast),fur);
    #ifdef TAIL
      vec3 ink=mix(vec3(.018,.015,.021)+.124*smoothstep(.18,.68,n.y),vec3(.02,.015,.012),fur);
      col=mix(ink,col,white);
    #endif
    #ifdef BUN
      vec3 q=(abs(pos-vec3(0.,2.,0.))-vec3(.597,3.015,2.485))*vec3(2.96,.98,4.45);
      float pink=(1.-smoothstep(.0,1.,length(q)))*blush;
      col*=mix(vec3(1.),vec3(1.08,.485,.56),pink*.82);
    #endif
  #else
    vec3 N=normalize(n);
    if(!gl_FrontFacing) N=-N;
    float key=dot(N,vec3(-.646,.605,.466));
    #ifdef KNIT
      float l=.688+.296*smoothstep(-.53,.78,key)+.013*N.y+.024*(1.-abs(N.x))*max(0.,N.y);
      #ifdef CHEST
        float hem=yarn.y-.136;
        l-=.068*fur*exp(-12500.*hem*hem);
        l-=.035*(1.-smoothstep(.62,1.26,pos.z));
      #endif
      float thread=1.;
      if(fur>0.&&dye!=3){
        vec2 uv=yarn/(dye==2?vec2(.022,.0113):vec2(.0138,.0113));
        vec2 resolved=1.-smoothstep(vec2(.32),vec2(.88),fwidth(uv));
        float wale=cos(6.283185*uv.x);
        float loop=sin(6.283185*uv.y+wale*1.61);
        thread+=(dye==2?.078:.051)*wale*resolved.x+.032*loop*resolved.y;
        thread+=(texture2D(noiseTex,yarn*.65).r-.5)*.099;
      }
      vec3 mint=dye==3 ? vec3(.51,.745,.53) : vec3(.582,.825,.61);
      col=mix(vec3(.48,.852,.45),mint,fur)*l*mix(1.,thread,fur)*ao;
      col+=vec3(.009,.012,.01)*(1.-N.z);
    #else
      // Two soft specular reflections: a rectangular key and a narrow pin.
      float keyL=max(0.,dot(N,vec3(-.414,.319,.8527)));
      float pin=max(0.,dot(N,vec3(.30,.21,.9305)));
      float gloss=pow(keyL,41.)+.19*pow(pin,91.);
      float lambert=.67+.33*max(0.,key);
      if(dye==1) col=vec3(.041,.031,.026)*lambert+.054*pow(keyL,12.);
      else if(dye==2) col=vec3(.176,.01,.021)*(.62+.37*N.z);
      else if(dye==3) {
        float edge=smoothstep(.05,.16,abs(pos.x));
        col=vec3(.994,.374,.426)*(.71+.26*N.z+.11*N.y-.12*edge)+.066*gloss;
      }
      else if(dye==4) col=mix(vec3(.018,.015,.027),vec3(.038,.027,.018),fur)+.071*pow(keyL,8.)+.153*gloss;
      else if(dye==5) col=vec3(1.);
      else if(dye==6) col=vec3(.067,.055,.046)*lambert+.12*pow(keyL,6.)+.47*gloss;
      else if(dye==7) col=vec3(.01);
      else if(dye==8) col=vec3(1.,.723,.052)*(.89+.16*lambert)+.36*gloss;
      else if(dye==9) col=vec3(1.,.186,.314)*lambert+.54*gloss;
      else if(dye==12){
        if(wet+fur<.001)discard;
        col=mix(vec3(.026,.021,.033),vec3(1.),mix(wet,1.,fur));
      }
      else if(dye==13)col=vec3(1.,.708,.05)+.23*gloss;
      else col=mix(vec3(.263,.742,.966),vec3(.81,.959,1.),pow(1.-abs(N.z),1.8)+.22*N.y)+.65*gloss;
      if(dye==3)col=mix(vec3(.971,.959,.945)*(.86+.14*N.z),col,mix(mouth,1.,fur));
      #ifdef FOLD
        col=mix(vec3(.824,.819,.805),col,fur);
      #endif
    #endif
  #endif
  gl_FragColor=vec4(col,1.);
}`

const inks=['','Ink','Throat','Petal','Onyx','Glint','Rhinarium','Nares','Sunshine','Cherry','Splash','Rain','Corneal catch','Sparkle']
const knit=['','Jersey','Rib','Topstitch']
export function palette() {
  const texture=fibreMap()
  const uniforms={fur:{value:-1},mouth:{value:0},wet:{value:0},noiseTex:{value:texture},blink:{value:new Vector2()},blush:{value:0},
    twitch:{value:new Vector2()}, layers:{value:20}, brow:{value:0}, toBody:{value:new Matrix4()}, toHead:{value:new Matrix4()},
    leftPaw:{value:new Vector3()}, rightPaw:{value:new Vector3()}}
  function make(name,material,shell,effect) {
    const flags={}
    const cloth=knit.indexOf(material)>0
    if(cloth) flags.KNIT=1
    if(name==='Mint') flags.CHEST=1
    if(name==='Ears') flags.FOLD=1
    if(name==='twinkle')flags.FLASH=1
    if(name==='Bun'||name==='Ears') flags.EAR=1
    if(name==='Philtrum & brows') flags.BROWS=1
    if(effect) flags.EFFECT=1
    if(material==='Ivory') {
      flags.PLUSH=1
      flags.PILE=name==='Brush'?'.05':'.042'
      if(shell) flags.SHELL=1
      if(name==='Bun') flags.BUN=1
      if(name==='Brush') flags.TAIL=1
      if(name==='Hip') flags.HIP=1
      if(name.startsWith('Forearm')) {flags.ARM=1;flags.PILE='.031'}
    }
    return new ShaderMaterial({vertexShader,fragmentShader,defines:flags,
      uniforms:{...uniforms,...effect,dye:{value:(cloth?knit:inks).indexOf(material)}},
      side:cloth?DoubleSide:FrontSide})
  }
  return {uniforms,make,dispose:()=>texture.dispose()}
}
