"""Native 512 WebP cutouts for hand inspection, independent of the frame cache."""
from PIL import Image,ImageDraw,ImageFont
from encode import decode,matte
from edition import CYCLES,OUT,TMP,stem,TICK,TITLES,SHOW,args
import sys

# Each triple = decoded frame / crop centre X,Y on the 240px storyboard.
# Inspect the gripping side, the extremal reach and the return, at 1:1 pixels.
KEYS={
  2: [(0,83,145),(5,121,136),(11,155,139),(17,126,147)],
  5: [(2,143,170),(4,164,140),(8,155,104),(13,96,178)],
  8: [(0,119,128),(6,119,128),(12,119,128),(18,119,128)],
 20: [(0,69,157),(4,172,157),(8,172,157),(12,75,157)],
 16: [(0,157,132),(3,161,143),(6,150,129),(10,160,139)],
 18: [(1,116,147),(4,116,144),(8,116,144),(12,116,146)],
  6: [(0,127,180),(4,125,179),(6,128,182),(10,127,179)],
  7: [(0,168,136),(5,161,123),(9,71,137),(12,159,129)],
 13: [(0,118,147),(5,118,155),(8,118,181),(15,118,141)],
 12: [(0,171,153),(4,171,126),(7,164,99),(11,167,114)]}


def proof(i):
    movie=decode(OUT/'animated'/(stem(i)+'.webp'),CYCLES[i],512)
    w,h=370,230;sheet=Image.new('RGB',((w+4)*4+4,h+32),'#233036');d=ImageDraw.Draw(sheet)
    for k,(f,x,y) in enumerate(KEYS[i]):
        l=max(0,min(512-w,round(x*512/240)-w//2));t=max(0,min(512-h,round(y*512/240)-h//2))
        tile=movie[f].crop((l,t,l+w,t+h));x0=4+(w+4)*k
        sheet.paste(matte(tile,'#e3e9e9'),(x0,28))
        d.text((x0+6,5),f'{i:02d}   /   F{f:02d}   /   {f*TICK} ms',fill='white',font_size=14)
    sheet.save(TMP/f'paws-{i:02d}.png')


def overview():
    """Show the pickup, contact, overshoot and recovery of each delivered GIF."""
    keys={2:(1,4,6,11,15),5:(2,4,7,11,13),6:(1,4,6,8,10),7:(2,5,7,9,12),8:(0,6,11,14,18),
          12:(2,4,7,11,14),13:(2,5,8,13,16),16:(0,3,6,9,11),18:(1,4,6,8,12),20:(0,3,6,8,13)}
    label=176;page=Image.new('RGB',(label+5*240,244*len(keys)),'#e7efee');d=ImageDraw.Draw(page)
    try:title=ImageFont.truetype('NotoSansCJK-Bold.ttc',27,index=2)
    except OSError:title=None
    for row,(i,offsets) in enumerate(keys.items()):
        path=OUT/'animated'/(stem(i)+'.gif');seq=decode(path,CYCLES[i],240);y=244*row+2
        d.rectangle((0,y,label,y+239),fill='#f2f8f6')
        d.text((24,y+53),f'{i:02d}',fill='#147968',font_size=22)
        if title:d.text((24,y+84),TITLES[i-1],fill='#213c39',font=title)
        d.text((24,y+143),f'{len(seq)} F   /   {len(seq)*TICK/1000:.2f} s',fill='#486963',font_size=18)
        for col,f in enumerate(offsets):page.paste(matte(seq[f],'white'),(label+240*col,y))
    page.save(SHOW/'loops-240.png')


if __name__=='__main__':
    for i in list(map(int,args)) or CYCLES:proof(i)
    if not args:overview()
