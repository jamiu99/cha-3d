"""uv run --no-project --with pillow python src/assemble.py"""
from pathlib import Path
from PIL import Image

from edition import SHOW as out
views=[]
for view in ('front','three','side','rear','back'):
    im=Image.open(out/'plates'/f'view-{view}.png')
    assert im.mode=='RGBA'
    l,t,r,b=im.getbbox(); print(view,im.size,(l,t,r,b))
    assert min(l,t,im.width-r,im.height-b)>8, f'check crop: {view}'
    views.append(im)
w,h=views[0].size
strip=Image.new('RGBA',(len(views)*w,h))
for i,im in enumerate(views):
    assert im.size==(w,h)
    strip.paste(im,(w*i,0))
strip.save(out/'turnaround.png')
