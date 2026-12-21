import sys, struct, hashlib
sys.path.insert(0,'/tmp/claude-0/s/387484131896/scratchpad/layer'); sys.path.insert(0,'/tmp/claude-0/s/387484131896/scratchpad/tex')
import ndspy.rom, ndspy.narc, ndspy.codeCompression as cc
import gen4msg
from nsbtx import parse
S='/tmp/claude-0/s/387484131896/scratchpad/'
V=ndspy.rom.NintendoDSRom.fromFile(S+sys.argv[2]); A=ndspy.rom.NintendoDSRom.fromFile(S+sys.argv[3]); X=ndspy.rom.NintendoDSRom.fromFile(S+sys.argv[1]); OUT=S+sys.argv[4]
log=[]
def name_of(r,i):
    try: return r.filenames.filenameOf(i)
    except Exception: return None
# 1) whole-file swaps: files Christmas changed and AP left as vanilla (visual only)
GAMEPLAY={'fielddata/encountdata/pl_enc_data.narc','poketool/trainer/trdata.narc','poketool/trainer/trpoke.narc','application/zukanlist/zkn_data/zukan_enc_platinum.narc'}
for i,f in enumerate(X.files):
    n=name_of(X,i)
    if not n or n in GAMEPLAY: continue
    vi=V.filenames.idOf(n); ai=A.filenames.idOf(n)
    if vi is None or ai is None: continue
    if X.files[i]!=V.files[vi] and A.files[ai]==V.files[vi]:
        A.files[ai]=X.files[i]; log.append('swap '+n)
# 2) map texture sets: member swap; on conflict copy palettes by name
def merge_narc_members(path, member_merge):
    nv=ndspy.narc.NARC(V.getFileByName(path)); na=ndspy.narc.NARC(A.getFileByName(path)); nx=ndspy.narc.NARC(X.getFileByName(path))
    for i in range(min(len(nv.files),len(nx.files),len(na.files))):
        if nx.files[i]==nv.files[i]: continue
        if na.files[i]==nv.files[i]: na.files[i]=nx.files[i]; log.append(f'{path}[{i}] swap')
        else:
            new=member_merge(nv.files[i],na.files[i],nx.files[i])
            if new is not None: na.files[i]=new; log.append(f'{path}[{i}] merged')
            else: log.append(f'{path}[{i}] SKIPPED (conflict)')
    A.setFileByName(path, na.save())
def merge_palettes(v,a,x):
    _,Pa=parse(a); _,Px=parse(x); _,Pv=parse(v)
    pv={p['name']:p for p in Pv}; px={p['name']:p for p in Px}
    out=bytearray(a); n=0
    for p in Pa:
        q=px.get(p['name']); o=pv.get(p['name'])
        if not q or not o or q['n']!=p['n']: continue
        av=a[p['off']:p['off']+2*p['n']]; vv=v[o['off']:o['off']+2*o['n']]
        if av!=vv: continue                      # AP changed this palette itself: keep AP's
        out[p['off']:p['off']+2*p['n']]=x[q['off']:q['off']+2*q['n']]; n+=1
    return bytes(out) if n else None
merge_narc_members('fielddata/areadata/area_map_tex/map_tex_set.narc', merge_palettes)
# 3) text: bank swap; on conflict merge message by message
def merge_bank(v,a,x):
    sv,mv=gen4msg.decode(v); sa,ma=gen4msg.decode(a); sx,mx=gen4msg.decode(x)
    if len(mx)!=len(mv): return None
    out=list(ma); n=0
    for i in range(min(len(mv),len(ma))):
        if mx[i]!=mv[i] and ma[i]==mv[i]: out[i]=mx[i]; n+=1
    log.append(f'   text bank merged {n} messages')
    return gen4msg.encode(sa,out) if n else None
merge_narc_members('msgdata/pl_msg.narc', merge_bank)
# 4) weather table (arm9): match each map header entry ignoring weather byte
TABLE=0x020E601C-0x02000000; N=0x3798//24
v9=V.arm9; x9=X.arm9; a9=bytearray(A.arm9)
sig=lambda e:(e[0],e[2:4],e[10:14])
vent=[v9[TABLE+24*i:TABLE+24*i+24] for i in range(N)]
xent=[x9[TABLE+24*i:TABLE+24*i+24] for i in range(N)]
best=(0,None)
for off in range(0,len(a9)-24*N,4):
    if sig(a9[off+24:off+48])!=sig(vent[1]): continue
    sc=sum(sig(a9[off+24*i:off+24*i+24])==sig(vent[i]) for i in range(N))
    if sc>best[0]: best=(sc,off)
start=best[1] if best[0]>=N-5 else None
changed=0
if start is None: log.append('WEATHER TABLE NOT FOUND')
else:
    for i in range(N):
        if xent[i][20]!=vent[i][20] and a9[start+24*i+20]==vent[i][20]:
            a9[start+24*i+20]=xent[i][20]; changed+=1
    A.arm9=bytes(a9); log.append(f'weather table at arm9+{start:#x} ({best[0]}/{N} matched): {changed} maps changed')
# 5) Hail fix in battle overlay 16 (relocated by context)
ov,oa,ox=V.loadArm9Overlays(),A.loadArm9Overlays(),X.loadArm9Overlays()
def dec(o):
    try: return cc.decompress(o.data),True
    except Exception: return o.data,False
v16,_=dec(ov[16]); x16,_=dec(ox[16]); a16,comp=dec(oa[16]); a16=bytearray(a16)
orig16=bytes(a16)
for i in [i for i in range(len(v16)) if v16[i]!=x16[i]]:
    ctx=v16[i-32:i+32]; p=orig16.find(ctx)
    if p>=0 and orig16.find(ctx,p+1)<0: a16[p+32]=x16[i]; log.append(f'ov16 hail byte patched at {p+32:#x}')
    else: log.append('ov16 hail byte NOT FOUND')
oa[16].data=bytes(a16); oa[16].compressed=False
A.files[oa[16].fileID]=oa[16].save(compress=False)
A.arm9OverlayTable=ndspy.code.saveOverlayTable(oa)
A.saveToFile(OUT)
print('\n'.join(l for l in log if 'swap' not in l or 'narc[' not in l))
print('member swaps:',sum('swap' in l and '[' in l for l in log),' file swaps:',sum(l.startswith('swap ') for l in log))
