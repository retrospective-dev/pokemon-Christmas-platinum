import re, struct
def load_syms(xmap):
    syms={}
    for line in open(xmap):
        m=re.match(r'\s+(020[0-9A-F]{5}) ([0-9A-F]{8}) \.text\s+(\S+)\s+\(',line)
        if m: syms[m[3]]=(int(m[1],16),int(m[2],16))
    return syms
def mask(body):
    """wildcard mask for a Thumb function: BL pairs and literal-pool words pointing into RAM/ROM"""
    m=[True]*len(body); hw=[struct.unpack_from('<H',body,i)[0] for i in range(0,len(body)-1,2)]
    i=0
    while i<len(hw):
        if (hw[i]&0xF800)==0xF000 and i+1<len(hw) and (hw[i+1]&0xE800)==0xE800:
            for k in range(4): m[2*i+k]=False
            i+=2; continue
        i+=1
    for off in range(0,len(body)-3,4):
        w=struct.unpack_from('<I',body,off)[0]
        if 0x02000000<=w<0x02400000 or 0x027E0000<=w<0x02800000:
            for k in range(4): m[off+k]=False
    return m
def find(hay, body, step=2, limit=4):
    m=mask(body); fixed=[i for i in range(len(body)) if m[i]]
    first=fixed[0]; hits=[]
    p=hay.find(body[first:first+1])
    for pos in range(0,len(hay)-len(body),step):
        if all(hay[pos+i]==body[i] for i in fixed):
            hits.append(pos)
            if len(hits)>=limit: break
    return hits

def bl_targets(buf, base):
    out=[]
    for i in range(0,len(buf)-3,2):
        hi,lo=struct.unpack_from('<HH',buf,i)
        if (hi&0xF800)==0xF000 and (lo&0xF800) in (0xF800,0xE800):
            off=((hi&0x7FF)<<12)|((lo&0x7FF)<<1)
            if off&0x400000: off-=0x800000
            out.append((i,base+i+4+off))
    return out
def resolve_by_callers(name, syms, v9, a9, max_callers=15):
    """Find a function's address in a modified build by locating its callers there and reading their BL targets."""
    from collections import Counter
    target=syms[name][0]; votes=Counter(); n=0
    for fn,(a,s) in sorted(syms.items(), key=lambda kv: kv[1][0]):
        if not (0x02000000<=a<0x02100000) or s<8 or fn==name: continue
        body=v9[a-0x02000000:a-0x02000000+s]
        sites=[i for i,t in bl_targets(body,a) if t==target]
        if not sites: continue
        hs=find(a9,body,limit=2)
        if len(hs)!=1: continue
        for i,t in bl_targets(a9[hs[0]:hs[0]+s],0x02000000+hs[0]):
            if i in sites: votes[t]+=1
        n+=1
        if n>=max_callers: break
    return votes.most_common(1)[0] if votes else (None,0)
