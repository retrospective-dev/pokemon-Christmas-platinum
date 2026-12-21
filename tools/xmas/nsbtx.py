import struct,sys
def u16(b,o): return struct.unpack_from('<H',b,o)[0]
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def read_dict(b,o):
    n=b[o+1]; p=o+8+(n+1)*4
    esz=u16(b,p); p+=4
    ents=[bytes(b[p+i*esz:p+(i+1)*esz]) for i in range(n)]; p+=n*esz
    names=[b[p+i*16:p+i*16+16].split(b'\0')[0].decode('latin1') for i in range(n)]
    return list(zip(names,ents)), [o+4+(n+1)*4+4+i*esz for i in range(n)]
def parse(b):
    assert b[:4] in (b'BTX0',b'BMD0')
    nb=u16(b,14); t=None
    for i in range(nb):
        o=u32(b,16+4*i)
        if b[o:o+4]==b'TEX0': t=o
    if t is None: return [],[]
    texdata=t+u32(b,t+0x14); paldata=t+u32(b,t+0x38); palsize=u32(b,t+0x30)<<3
    texdict,_=read_dict(b,t+0x3C); paldict,_=read_dict(b,t+u32(b,t+0x34))
    texs=[]
    for name,e in texdict:
        off=u16(e,0)<<3; par=u16(e,2)
        fmt=(par>>10)&7; w=8<<((par>>4)&7); h=8<<((par>>7)&7)
        texs.append(dict(name=name,off=texdata+off,fmt=fmt,w=w,h=h))
    pals=[dict(name=n,off=paldata+(u16(e,0)<<3)) for n,e in paldict]
    pals.sort(key=lambda p:p['off'])
    for i,p in enumerate(pals):
        end=pals[i+1]['off'] if i+1<len(pals) else paldata+palsize
        p['n']=(min(end,len(b))-p['off'])//2
    return texs,pals
if __name__=='__main__':
    b=open(sys.argv[1],'rb').read(); T,P=parse(b)
    for t in T: print('T',t['name'],t['fmt'],t['w'],t['h'])
    for p in P: print('P',p['name'],p['n'])
