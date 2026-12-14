"""Assemble transparent contact sheets without re-matting the alpha edges."""
import sys
from pathlib import Path
from PIL import Image
from edition import SHOW as out,args
name=args[0]
if name=='range':
    from poses import TESTS
    folder,ids='poses',[row[0] for row in TESTS]
elif name=='expressions':
    import json
    book=json.loads(Path(__file__).with_name('expressions.json').read_text(encoding='utf8'))
    folder,ids='faces',list(book['_portraits'])
else:
    raise SystemExit('choose range or expressions')
n=len(ids); assert n%5==0
paths=[out/folder/f'{name}-{i:02d}-{key}.png' for i,key in enumerate(ids,1)]
w,h=Image.open(paths[0]).size
assert min(w,h)>=480
sheet=Image.new('RGBA',(5*w,n//5*h))
proof=Image.new('RGBA',(5*240,n//5*240))
for i,path in enumerate(paths):
    im=Image.open(path); assert im.size==(w,h) and im.mode=='RGBA'
    l,t,r,b=im.getbbox()
    assert min(l,t,w-r)>3, (path,im.getbbox())
    if name=='range': assert b<h-3, path
    sheet.paste(im,((i%5)*w,(i//5)*h))
    # Filtering the full page would bleed the cropped jersey into the next row.
    proof.paste(im.resize((240,240),Image.Resampling.LANCZOS),((i%5)*240,(i//5)*240))
sheet.save(out/(name+'.png'))
proof.save(out/(name+'-240.png'))
print(name,sheet.size,n)
