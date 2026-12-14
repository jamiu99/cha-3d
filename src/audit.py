"""Offline QA using only the published sticker pairs (no Blender or frame cache)."""
from PIL import Image,ImageChops,ImageFilter,ImageStat
from edition import CYCLES,OUT,TICK,TITLES,stem
from encode import decode


def inspect(i,n):
    name=stem(i);folder=OUT/'animated'
    path=folder/(name+'.gif');size=path.stat().st_size
    assert size<=500000 and 800<=TICK*n<=2000
    gif=decode(path,n,240);webp=decode(folder/(name+'.webp'),n,512)
    peak=0
    for j,(frame,original) in enumerate(zip(gif,webp)):
        ref=original.resize((240,240),Image.Resampling.LANCZOS)
        alpha=ref.getchannel('A').filter(ImageFilter.GaussianBlur(.34))
        mask=alpha.point(lambda a:255 if a>=128 else 0)
        # Exact binary alpha also catches stale pixels from incorrect GIF disposal.
        assert mask.tobytes()==frame.getchannel('A').tobytes(),(name,j,'matte')
        edge=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(3)))
        diff=ImageChops.difference(ref.convert('RGB'),frame.convert('RGB'))
        error=sum(ImageStat.Stat(diff,mask=edge).mean)/3
        peak=max(peak,error)
    assert peak<12,(name,peak)
    print(f'{name}  {n} frames  {n*TICK}ms  {size} bytes  max frame mean RGB error at inner edge: {peak:.2f}/255')


if __name__=='__main__':
    for i in range(1,len(TITLES)+1):
        for folder,width in [('static',1024),('static-240',240)]:
            with Image.open(OUT/folder/(stem(i)+'.png')) as im:
                assert im.mode=='RGBA' and im.size==(width,width) and im.getchannel('A').getextrema()==(0,255)
    for i,n in CYCLES.items():inspect(i,n)
    print(f'{len(TITLES)} PNG pairs; {len(CYCLES)} animation pairs, {sum(CYCLES.values())} frames checked per format.')
