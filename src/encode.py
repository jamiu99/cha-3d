"""Two transparent formats, with independent readback and actual-size edge proofs."""
from pathlib import Path
import sys
from PIL import Image,ImageChops,ImageFilter,ImageStat,ImageSequence
from edition import OUT,TMP,CYCLES,PROOF,TICK,stem,frames,args


def matte(im,bg):
    result=Image.new('RGB',im.size,bg);result.paste(im,mask=im.getchannel('A'));return result


def board(images,columns,backgrounds):
    rows=(len(images)+columns-1)//columns
    page=Image.new('RGB',(240*columns,240*rows*len(backgrounds)),'white')
    for k,bg in enumerate(backgrounds):
        for j,im in enumerate(images):
            page.paste(matte(im,bg),(j%columns*240,(rows*k+j//columns)*240))
    return page


def preview(ids):
    for i in ids or CYCLES:
        paths=[frames(i)/f'{f:03d}.png' for f in PROOF[i]]
        seq=[Image.open(p).convert('RGBA').resize((240,240),Image.Resampling.LANCZOS) for p in paths]
        board(seq,min(5,len(seq)),['white']).save(TMP/f'motion-{i:02d}.png')


def indexed(images,count):
    # Quantize only unassociated RGB in solid pixels. No matte is mixed into
    # the edges. A shared palette + no dithering prevents twinkling in the fur.
    strip=Image.new('RGB',(240,240*len(images)))
    for j,im in enumerate(images):
        visible=im.getchannel('A').point(lambda a:255 if a>=128 else 0)
        strip.paste(im.convert('RGB'),(0,j*240),visible)
    # The tiny pink tongue and blue nose bubble each occupy <0.1% of a cell.
    # Reserve a quarter of the table for rare hues, the rest for skin gradients.
    rare=count//4
    pal=strip.quantize(colors=count-rare,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    accents=strip.quantize(colors=rare,method=Image.Quantize.MAXCOVERAGE,dither=Image.Dither.NONE)
    colors=pal.getpalette()[:3*(count-rare)]+accents.getpalette()[:3*rare]
    colors+=colors[:3]*((768-len(colors))//3)
    palette=Image.new('P',(1,1));palette.putpalette(colors)
    result=[]
    for im in images:
        alpha=im.getchannel('A').filter(ImageFilter.GaussianBlur(.34))
        clear=alpha.point(lambda a:255 if a<128 else 0)
        image=im.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE)
        image=image.point([v if v<count else 0 for v in range(256)])
        image.putpalette(colors);image.paste(255,(0,0,240,240),clear)
        image.info['transparency']=255;result.append(image)
    return result


def decode(path,n,size):
    images=[]
    with Image.open(path) as anim:
        assert anim.n_frames==n and anim.size==(size,size) and anim.info['loop']==0,(path,anim.n_frames)
        for frame in ImageSequence.Iterator(anim):
            im=frame.convert('RGBA');images.append(im)
            assert frame.info['duration']==TICK,(path,frame.info)
            assert im.getchannel('A').getextrema()==(0,255)
            l,t,r,b=im.getbbox()
            assert min(l,t,size-r)>=2 and (path.name.startswith('06-') or size-b>=2),(path,len(images),im.getbbox())
    return images


def publish(ids):
    folder=OUT/'animated';folder.mkdir(parents=True,exist_ok=True)
    for i in ids or CYCLES:
        n=CYCLES[i]
        source=[Image.open(frames(i)/f'{f:03d}.png').convert('RGBA') for f in range(n)]
        assert all(im.size==(512,512) for im in source)
        small=[im.resize((240,240),Image.Resampling.LANCZOS) for im in source]
        gif=folder/(stem(i)+'.gif');webp=folder/(stem(i)+'.webp')
        for count in (255,192,144,96,64):
            seq=indexed(small,count)
            seq[0].save(gif,save_all=True,append_images=seq[1:],duration=TICK,loop=0,disposal=2,
                        background=255,transparency=255,optimize=False)
            if gif.stat().st_size<=500000:break
        else:raise ValueError(f'GIF over 500 kB: {gif}')
        source[0].save(webp,save_all=True,append_images=source[1:],duration=TICK,loop=0,
                       lossless=True,method=4,allow_mixed=False)
        result=decode(gif,n,240);full=decode(webp,n,512)
        for original,copy in zip(source,full):
            assert original.getchannel('A').tobytes()==copy.getchannel('A').tobytes(),webp
        # Compare the wrapped step with internal steps on decoded frames. No
        # duplicate closing frame: the next sample is phase zero itself.
        flat=[matte(im,'#888888') for im in result]
        diffs=[sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3 for a,b in zip(flat,flat[1:]+flat[:1])]
        assert diffs[-1]<1.55*max(diffs[:-1])+.05,(gif,diffs)
        print(stem(i),n,'x',TICK,'ms',gif.stat().st_size,'GIF bytes',count,'colours',webp.stat().st_size,
              'WebP bytes. Seam/max step',round(diffs[-1],3),round(max(diffs),3),flush=True)
        # Work from the decoded GIF, not the prettier 8-bit-alpha source.
        hero=[result[round(k*(n-1)/5)] for k in range(6)]
        board(hero,6,['white','#222532']).save(TMP/f'loop-{i:02d}.png')
        board(result,6,['white']).save(TMP/f'all-{i:02d}.png')

if __name__=='__main__':
    job,*ids=args
    (preview if job=='motion' else publish)(list(map(int,ids)))
