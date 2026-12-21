import struct
def decode(bank):
    n,seed=struct.unpack_from('<HH',bank,0)
    k1=(seed*0x2FD)&0xFFFF; msgs=[]
    for i in range(n):
        k=(k1*(i+1))&0xFFFF; k2=k|(k<<16)
        off,ln=struct.unpack_from('<II',bank,4+8*i); off^=k2; ln^=k2
        key=(0x91BD3*(i+1))&0xFFFF; chars=[]
        for j in range(ln):
            c=struct.unpack_from('<H',bank,off+2*j)[0]^key; chars.append(c); key=(key+0x493D)&0xFFFF
        msgs.append(chars)
    return seed,msgs
def encode(seed,msgs):
    n=len(msgs); k1=(seed*0x2FD)&0xFFFF
    out=bytearray(struct.pack('<HH',n,seed)); table=bytearray(); data=bytearray(); off=4+8*n
    for i,chars in enumerate(msgs):
        k=(k1*(i+1))&0xFFFF; k2=k|(k<<16)
        table+=struct.pack('<II',off^k2,len(chars)^k2)
        key=(0x91BD3*(i+1))&0xFFFF
        for c in chars: data+=struct.pack('<H',c^key); key=(key+0x493D)&0xFFFF
        off+=2*len(chars)
    return bytes(out+table+data)
