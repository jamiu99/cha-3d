"""Assemble each native render without cropping, stretching or resampling it."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'renders';prefix=sys.argv[1] if len(sys.argv)>1 else 'hands'
folder=path/'tmp'/prefix;final=prefix=='hands'
entries=sorted(folder.glob('[1-6]-[1-4]-*.png'));size=Image.open(entries[0]).width
titles=['站姿','挥手','摊手','捧脸','指向','抓瓜'];angles=['正面','侧面','掌心','手背']
head=86;side=110;gap=4
page=Image.new('RGB',(side+6*(size+gap),head+4*(size+gap)),'#fafafa')
d=ImageDraw.Draw(page)
try:font=ImageFont.truetype('NotoSansCJK-Bold.ttc',30,index=2)
except OSError:
    font=ImageFont.load_default(size=23)
    titles=['Rest','Wave','Shrug','Cheeks','Point','Hold'];angles=['Front','Side','Palm','Back']
for j,title in enumerate(titles):d.text((side+j*(size+gap)+size//2,head//2),title,'#314540',font,anchor='mm')
for k,title in enumerate(angles):d.text((side//2,head+k*(size+gap)+size//2),title,'#314540',font,anchor='mm')
seen=set()
for item in entries:
    im=Image.open(item);assert im.size==(size,size) and im.mode=='RGBA'
    j,k=[int(v)-1 for v in item.name.split('-')[:2]]
    assert (j,k) not in seen;seen.add((j,k))
    bg=Image.new('RGB',im.size,'#EDEDED' if k in (0,2) else '#e1e6e5')
    bg.paste(im,mask=im.getchannel('A'));page.paste(bg,(side+j*(size+gap),head+k*(size+gap)))
if final:assert len(seen)==24 and size>=400
page.save(path/'hands.png' if final else folder.with_suffix('.png'))
page.thumbnail((1680,1300),Image.Resampling.LANCZOS);page.save(folder.parent/(prefix+'-small.png'))
print('Proof:',prefix,len(seen),'tiles',size,'px')
