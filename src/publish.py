"""Lossless contact sheets and small delivery copies. Called by tools/sticker."""
import sys
from PIL import Image
from edition import SHOW,OUT,TMP,TITLES,stem,args
from contact import sheet


def static(ids):
    dest=OUT/'static-240';dest.mkdir(exist_ok=True,parents=True)
    paths=[OUT/'static'/(stem(i)+'.png') for i in range(1,21)]
    for i in ids or range(1,21):
        im=Image.open(paths[i-1]);assert im.mode=='RGBA' and im.size==(1024,1024)
        l,t,r,b=im.getbbox();print(stem(i),'bounds',im.getbbox(),'occupancy',round(max(r-l,b-t)/1024,3))
        assert min(l,t,1024-r)>9 and (i==6 or 1024-b>9),i
        im.resize((240,240),Image.Resampling.LANCZOS).save(dest/paths[i-1].name)
    if all(p.exists() and (dest/p.name).exists() for p in paths):
        large=Image.new('RGBA',(5120,4096))
        for i,p in enumerate(paths):large.paste(Image.open(p),(i%5*1024,i//5*1024))
        large.save(SHOW/'stickers.png')
        small=[dest/p.name for p in paths]
        sheet(small).save(SHOW/'stickers-240.png')
        sheet(small,color='#EDEDED').save(TMP/'static-grey.png')
        sheet(small,color='#232633').save(TMP/'static-dark.png')
        # Inspect *delivered* alpha bounds and pixels after re-reading the atlas.
        atlas=Image.open(SHOW/'stickers.png')
        for i,p in enumerate(paths):
            x,y=i%5*1024,i//5*1024
            assert atlas.crop((x,y,x+1024,y+1024)).tobytes()==Image.open(p).tobytes(),p
            copy=Image.open(small[i]); assert copy.mode=='RGBA' and copy.size==(240,240)
            l,t,r,b=copy.getbbox();assert min(l,t,240-r)>=4 and (i==5 or 240-b>=4),p
        print('Verified 20 transparent pairs and atlas pixels.')

if __name__=='__main__':
    job,*ids=args; ids=list(map(int,ids))
    for folder in (SHOW,TMP):folder.mkdir(exist_ok=True,parents=True)
    if job=='static':static(ids)
    elif job=='anim':
        import encode,paw_proof
        from edition import CYCLES
        encode.publish(ids)
        for i in ids or CYCLES:paw_proof.proof(i)
        if all((OUT/'animated'/(stem(i)+'.gif')).exists() for i in CYCLES):
            paw_proof.overview()
