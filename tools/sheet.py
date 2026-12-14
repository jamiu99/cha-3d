import sys
from PIL import Image
out,cols,cell,*fs=sys.argv[1:]; cols=int(cols);cell=int(cell)
rows=-(-len(fs)//cols); W=Image.new('RGB',(cols*cell,rows*cell),(136,170,204))
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGBA'); im.thumbnail((cell-8,cell-8)) if im.width>cell else None
    W.paste(im,((i%cols)*cell+4,(i//cols)*cell+4),im)
W.save(out)
