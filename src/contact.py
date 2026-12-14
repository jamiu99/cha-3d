"""Build actual-size proofs on a chosen matte without modifying the deliverables."""
from PIL import Image
from edition import TMP,args
import sys

def sheet(paths,cols=5,size=240,color='white'):
    board=Image.new('RGB',(size*cols,size*((len(paths)+cols-1)//cols)),color)
    for i,path in enumerate(paths):
        im=Image.open(path).convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)
        board.paste(im,((i%cols)*size,(i//cols)*size),im)
    return board

if __name__=='__main__':
    for name in args:
        fs=sorted(TMP.glob(name+'-??.png'))
        if fs:sheet(fs,min(5,len(fs))).save(TMP/(name+'.png'))
