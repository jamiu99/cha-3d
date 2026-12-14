"""uv run --no-project --with pillow python tests/shots.py [vinyl|fur] [views|bounce|hands|palms|turns|shoulders|tail|run|transitions|faces|actions|framing|mobile|live]
Run after `pnpm build`. No server or driver; all captures open demo.html via file:.
"""
from pathlib import Path
from subprocess import run
import sys, json, os, shutil
from PIL import Image, ImageDraw, ImageStat

root=Path(__file__).resolve().parents[1]
work=root/'.checks'
work.mkdir(exist_ok=True)
evidence=root/'tests'/'evidence'
evidence.mkdir(exist_ok=True)
phases={'idle':0,'wave':1.23,'jump':.58,'bow':1.04,'cheeks':1.31,'run':.19,'sit':.68,'dance':1.81}
stage=(55,133,699,776)  # Entire canvas at 1200 x 900, including the safety margins.
chrome=os.environ.get('CHROME') or next((p for n in ['chrome-headless-shell','chromium','google-chrome'] if (p:=shutil.which(n))),None)
look='vinyl'


def shot(name, params, size='1200,900', *flags):
    if not chrome: raise SystemExit('Set CHROME to a Chromium headless shell executable.')
    path=work/(look+'-'+name+'.png')
    flags=(["--no-sandbox"] if os.environ.get('CHROME_NO_SANDBOX')=='1' else [])+list(flags)
    path.unlink(missing_ok=True)
    result=run([chrome,'--headless','--disable-background-networking','--no-proxy-server',
                '--use-angle=swiftshader','--enable-unsafe-swiftshader','--window-size='+size,
                '--virtual-time-budget=8000','--screenshot='+str(path),*flags,
                (root/'demo.html').as_uri()+'?look='+look+'&'+params],check=True,timeout=70,stderr=-1)
    # Chromium can write a PNG and exit successfully after a JS/GL failure.
    errors=[line for line in result.stderr.splitlines() if b'Uncaught ' in line or b'Shader Error' in line]
    if errors:raise RuntimeError(errors)
    im=Image.open(path).convert('RGB')
    assert im.size==tuple(map(int,size.split(','))) and im.getextrema()[0][0]<75, name
    return im


def sheet(name, images, cols, size, bg='#f4f4f2'):
    w,h=size
    out=Image.new('RGB',(cols*(w+4),(h+24)*((len(images)+cols-1)//cols)),'white')
    draw=ImageDraw.Draw(out)
    for i,(label,im) in enumerate(images):
        x=i%cols*(w+4); y=i//cols*(h+24)
        tile=Image.new('RGB',(w,h),bg)
        im.thumbnail((w,h),Image.Resampling.LANCZOS)
        tile.paste(im,((w-im.width)//2,(h-im.height)//2),im if im.mode=='RGBA' else None)
        out.paste(tile,(x,y)); draw.text((x+5,y+h+4),label,fill='#141414')
    out.save(work/(look+'-'+name+'.png'))
    if name=='views':out.save(evidence/(look+'.webp'),quality=95,method=5)


# Register the 4.48-unit turntable to the same 146 px/unit pattern used for
# the Blender plates. Coordinates are on the pattern, not the browser page.
def lighting(im,label):
    scale=im.width/(4.48*146)
    origin=(im.width/2-scale*(393-.30*146),im.height/2-scale*(665-1.82*146))
    chart=im.transform((600,680),Image.Transform.AFFINE,(scale,0,origin[0],0,scale,origin[1]),Image.Resampling.BICUBIC)
    y709=chart.convert('L',(.2126,.7152,.0722,0))
    def patch(x,y):return ImageStat.Stat(y709.crop((x-3,y-3,x+4,y+4))).mean[0]
    coords=[(300,195),(350,412),(270,515),(540,515),(393,497),(393,551),(393,581),(393,594)]
    h,c,l,r,m,b,s,u=vals=[patch(x,y) for x,y in coords]
    ramp=[patch(350,y) for y in [240,372,390,401,412]]
    face=(h-c)/h;shirt=abs(l-r)/max(l,r)
    hist=y709.crop((255,187,484,252)).histogram();clip=hist[255]/sum(hist)
    print(f'{label}: Y709 forehead/chin, shirt L/R/mid/lower, below hem/lower:',*[f'{x:.1f}' for x in vals],
          f'| face {face:.2%}, shirt {shirt:.2%}, clipped {clip:.3%}',flush=True)
    print('  cheek to chin:',*[f'{x:.1f}' for x in ramp],flush=True)
    return .15<=face<=.18 and shirt<=.25 and clip<.002 and .87*m<b<m and s<u and all(x>y for x,y in zip(ramp,ramp[1:]))


def check(job):
    if job=='views':
        # Use the published, unaltered tiles: no dependency on private renders.
        board=Image.open(root.parent/'renders'/'looks.png').convert('RGB')
        rows=('vinyl','fur')
        left,header,w,h=168,90,654,622
        assert board.size==(left+4*w+32,header+len(rows)*h+32),'update turntable registration for the new sheet'
        top=header+rows.index(look)*h
        frames=[]
        for i,(k,yaw) in enumerate([('front',0),('three',-39),('side',90),('back',180)]):
            x=left+w*i;ref=Image.new('RGB',(w,w),'white')
            ref.paste(board.crop((x,top,x+w,top+h)),(0,(w-h)//2))
            im=shot(k,'t=0&plate&yaw='+str(yaw)).crop(stage)
            frames.extend([(f'Blender / {look} / {k}  {yaw} deg',ref),(f'Web / {look} / {k}  {yaw} deg',im)])
            if not i:
                plate_ok=lighting(ref,look+' / Blender')
                web_ok=lighting(im,look+' / Web')
        sheet('views',frames,2,(644,644),'white')
        assert plate_ok,look+' Blender lighting regression'
        assert web_ok,look+' Web lighting regression'
    if job=='bounce':
        frames=[]
        tap_widths=[]
        for key,yaw,times in [('idle',43,[0,.76,1.52,2.29]),('tap',25,[0,.07,.24,.45]),
                              ('sit',60,[0,.68,1.73,2.65]),('jump',82,[.2,.45,.78,.99]),
                              ('run',32,[.05,.19,.36,.57]),('bow',66,[.34,.87,1.4,2.35]),
                              ('dance',-34,[.09,.49,1.2,1.85])]:
            for t in times:
                query='act=idle&t=0&tap='+str(t) if key=='tap' else f'act={key}&t={t}'
                im=shot(f'bounce-{key}-{t}',query+f'&detail=belly&yaw={yaw}&zoom=1.4')
                if key=='tap':
                    # Catch the inspection clock advancing while Chromium settles:
                    # the green belly expands sideways on press, then overshoots.
                    row=(im.getpixel((x,459)) for x in range(56,698))
                    tap_widths.append(sum(g-r>22 for r,g,b in row))
                frames.append((f'{key}  {t}s  yaw {yaw}',im.crop((56,243,698,697))))
        rest,press,rebound,settling=tap_widths
        assert press>rest+10 and rebound<rest-3 and abs(settling-rest)<6, tap_widths
        sheet('bounce',frames,4,(463,327))
    if job=='faces':
        images=[]
        for key in json.loads((root.parent/'src/expressions.json').read_text())['_portraits']:
            im=shot(key,'expr='+key+'&t=0&zoom=1.62')
            images.append((key,im.crop((84,137,670,602))))
        sheet('faces',images,5,(320,255))
    if job=='actions':
        times={'idle':[0,.8,2.3,3.4],'wave':[.18,.7,1.3,2.24],'jump':[.17,.41,.58,.9],
               'bow':[.25,.7,1.5,2.3],'cheeks':[.31,.84,1.52,2.4],'run':[.05,.19,.36,.57],
               'sit':[0,.68,1.73,2.65],'dance':[.24,.6,1.49,1.81]}
        for group,names in enumerate((list(times)[:4],list(times)[4:])):
            images=[]
            for key in names:
                for t,yaw in zip(times[key],[0,0,32,-59]):
                    im=shot(key+'-'+str(t),f'act={key}&t={t}&yaw={yaw}')
                    images.append((f'{key}  {t}  yaw {yaw}',im.crop(stage)))
            sheet('actions'+str(group),images,4,(384,378))
    if job=='hands':
        images=[]
        for key,t in phases.items():
            for side,yaw in [('L',-90),('R',90)]:
                for angle,label in [(0,'front'),(yaw,'side'),(180,'back')]:
                    # As for src/hands.py, hide occluders for the technical cuts.
                    # Only the camera moves: the arm stays in its original pose.
                    params=f'act={key}&t={t}&yaw={angle}&paw={side.lower()}&zoom=3.1'
                    im=shot(f'paw-{key}-{side}-{label}',params+('&isolate' if angle else ''))
                    cut=' cutaway' if angle else ''
                    images.append((f'{key}  {t}s   /   {side}   {label}{cut}   /   310%',im.crop((122,199,632,709))))
        sheet('hands',images,6,(462,462))
    if job=='palms':
        images=[]
        for key,t in phases.items():
            for side in 'LR':
                for label in ['palm','dorsal']:
                    params=f'act={key}&t={t}&paw={side.lower()}&zoom=3.1&isolate&view={label}'
                    im=shot(f'paw-{key}-{side}-{label}',params)
                    images.append((f'{key}  {t}s   /   {side}   {label} cutaway   /   310%',im.crop((122,199,632,709))))
        sheet('palms',images,4,(394,394))
    if job=='turns':
        images=[]
        for key,t in phases.items():
            for yaw in [0,90,180,43]:
                im=shot(f'turn-{key}-{yaw}',f'act={key}&t={t}&yaw={yaw}')
                images.append((f'{key}  {t}s  yaw {yaw}',im.crop(stage)))
        sheet('turns',images,4,(512,504))
    if job=='shoulders':
        images=[]
        for key,t in phases.items():
            for yaw in [0,180,-48]:
                params=f'act={key}&t={t}&detail=shoulders&zoom=1.45&yaw={yaw}'
                im=shot(f'shoulder-{key}-{yaw}',params)
                images.append((f'{key}  {t}s  yaw {yaw}  /  145%',im.crop((56,274,698,653))))
        sheet('shoulders',images,3,(642,379))
    if job=='tail':
        images=[]
        for key,t,yaw,zoom in [('idle',0,180,1.6),('idle',0,180,3.1),('wave',1.23,147,1.68),
                              ('dance',1.81,215,1.68),('run',.57,180,1.6),('sit',.68,150,1.68)]:
            params=f'act={key}&t={t}&detail=tail&zoom={zoom}&yaw={yaw}'
            im=shot(f'tail-{key}-{yaw}-{zoom}',params)
            images.append((f'{key}  {t}s  yaw {yaw}  /  {zoom:.0%}',im.crop((56,201,698,702))))
        sheet('tail',images,2,(642,501))
    if job=='run':
        images=[]
        for i in range(12):
            t=i*.76/12
            im=shot(f'stride-{i}',f'act=run&t={t}')
            images.append((f'run  {t:.3f}s',im.crop(stage)))
        sheet('run',images,4,(384,378))
    if job=='transitions':
        images=[]
        for i,(src,t) in enumerate(phases.items()):
            for j,dest in enumerate(phases):
                yaw=[0,-41,63,145,-92,25,-156,0][(i+j)%8]
                params=f'from={src}&start={t}&act={dest}&t=.39&yaw={yaw}'
                im=shot(f'blend-{src}-{dest}',params)
                images.append((f'{src} > {dest}  yaw {yaw}',im.crop(stage)))
        sheet('transitions',images,8,(249,245))
    if job=='framing':
        # Keep the full canvas, including the four margins, on both layouts.
        images=[]
        for key,query in [('dance 0.60s','act=dance&t=.6'),('dance 2.10s','act=dance&t=2.1'),
                          ('dance to jump','from=dance&start=.6&act=jump&t=.39')]:
            for size,box in [('1200,900',stage),('1366,768',(91,98,791,666)),('390,844',(14,72,361,393))]:
                im=shot(f'framing-{len(images)}',query,size)
                images.append((f'{key} / {size.replace(",","x")}',im.crop(box)))
        sheet('framing',images,3,(520,520),'#fff')
    if job=='mobile':
        shot('phone','expr=laugh&act=wave&t=.6&yaw=40','390,844')
        shot('small','t=.1','360,740')
        shot('laptop','t=.19&act=run','1366,768')
        shot('fallback','','1200,900','--disable-webgl')
    if job=='live': shot('live','')

if __name__=='__main__':
    args=sys.argv[1:]
    looks=[args.pop(0)] if args and args[0] in ('vinyl','fur') else ['vinyl','fur']
    jobs=['views','bounce','turns','shoulders','tail','hands','palms','mobile','run','actions','framing','transitions','faces','live']
    for look in looks:
        for job in args or jobs:
            if job not in jobs:raise SystemExit('Unknown job: '+job)
            check(job)
