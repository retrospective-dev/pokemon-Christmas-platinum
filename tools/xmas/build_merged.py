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
            global CUR_INDEX; CUR_INDEX=i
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
def keep_ap(v,a,x): return None   # never override a member AP changed
import re as _re
_order=[l.strip() for l in open('/home/user/pokeplatinum/res/field/scripts.order')]
_tb={m[1]:int(m[2]) for m in (_re.match(r'\s*TEXT_BANK_(\w+)\s*=\s*(\d+),',l) for l in open('/home/user/pokeplatinum/build/generated/text_banks.h')) if m}
TEXT_REMAP={_order.index('scripts_twinleaf_town_player_house_1f'):_tb['TWINLEAF_TOWN_PLAYER_HOUSE_1F']}
PENDING_TEXT={}
CUR_INDEX=None
def _bank(r,bi): return gen4msg.decode(bytes(ndspy.narc.NARC(r.getFileByName('msgdata/pl_msg.narc')).files[bi]))
def script_entries(b):
    """Gen 4 script file: s32 offsets (relative to the end of each field) until the u16 0xFD13 marker."""
    ents=[];pos=0
    while struct.unpack_from('<H',b,pos)[0]!=0xFD13:
        rel=struct.unpack_from('<i',b,pos)[0]; ents.append(pos+4+rel); pos+=4
    return ents,pos+2
def append_script_entries(v,a,x):
    """AP rewrote this map's script: keep AP's code and entries, append the entries Christmas added."""
    ve,_=script_entries(v); ae,acode=script_entries(a); xe,_=script_entries(x)
    if len(xe)<=len(ve) or xe[:len(ve)]!=[e for e in xe[:len(ve)]]: return None
    extra=xe[len(ve):]; start=min(extra)
    if any(e<max(xe[:len(ve)]) for e in extra): return None      # added scripts must sit after the originals
    tail=bytearray(x[start:])
    if CUR_INDEX in TEXT_REMAP:
        bi=TEXT_REMAP[CUR_INDEX]
        seed,amsgs=PENDING_TEXT.get(bi) or _bank(A,bi); _,xmsgs=_bank(X,bi); amsgs=list(amsgs)
        ops={bytes(x[e+8:e+10]) for e in extra}
        assert len(ops)==1, 'appended scripts are not NPCMessage-shaped'
        for e in extra:
            old=x[e+10]; amsgs.append(xmsgs[old]); tail[e-start+10]=len(amsgs)-1
        PENDING_TEXT[bi]=(seed,amsgs)
        log.append(f'   text for appended scripts moved to bank {bi} ids {len(amsgs)-len(extra)}..{len(amsgs)-1}')
    tail=bytes(tail)
    n=len(ae)+len(extra); hdr=4*n+2; shift=hdr-acode
    body=a[acode:]
    if len(body)%2: body+=b'\0'
    targets=[t+shift for t in ae]+[hdr+len(body)+(e-start) for e in extra]
    out=bytearray()
    for k,t in enumerate(targets): out+=struct.pack('<i',t-(4*k+4))
    out+=struct.pack('<H',0xFD13)+body+tail
    log.append(f'   script merged: AP {len(ae)} entries + {len(extra)} Christmas entries')
    return bytes(out)
merge_narc_members('fielddata/script/scr_seq.narc', append_script_entries)
merge_narc_members('fielddata/eventdata/zone_event.narc', keep_ap)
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
if PENDING_TEXT:
    nt=ndspy.narc.NARC(A.getFileByName('msgdata/pl_msg.narc'))
    for bi,(seed,msgs) in PENDING_TEXT.items(): nt.files[bi]=gen4msg.encode(seed,msgs); log.append(f'text bank {bi}: AP messages + Christmas lines ({len(msgs)} total)')
    A.setFileByName('msgdata/pl_msg.narc', nt.save())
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
    for i in range(N if not __import__('os').environ.get('SKIP_WEATHER') else 0):
        if xent[i][20]!=vent[i][20] and a9[start+24*i+20]==vent[i][20]:
            val=xent[i][20]
            if __import__('os').environ.get('WEATHER_VALUE') and val==6: val=int(__import__('os').environ['WEATHER_VALUE'])
            if i in [int(x) for x in (__import__('os').environ.get('WEATHER_SKIP_MAPS') or '342').split(',') if x]: continue
            a9[start+24*i+20]=val; changed+=1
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

import os as _os
if _os.environ.get('SKIP_CLOCK'): A.saveToFile(OUT); print('\n'.join(log)); raise SystemExit
# 6) Badge-driven Christmas Eve clock (hook GetTimeCallback -> cave in unused ScrCmd_Unused_2A1)
import subprocess, tempfile, os, statistics
sys.path.insert(0,'/tmp/claude-0/s/387484131896/scratchpad/layer'); import fuzzyfind as F
syms=F.load_syms('/home/user/pokeplatinum/build/main.nef.xMAP')
a9=bytearray(A.arm9); v9b=bytes(V.arm9)
need=['SaveData_Ptr','SaveData_GetVarsFlags','SaveData_GetTrainerInfo','SystemFlag_CheckGameCompleted','TrainerInfo_BadgeCount','GetTimeCallback','ScrCmd_Unused_2A1']
hits={}
for w in need:
    addr,size=syms[w]; hits[w]=(addr,[0x02000000+h for h in F.find(bytes(a9),v9b[addr-0x02000000:addr-0x02000000+size])])
shift=statistics.median([h[0]-a for a,h in hits.values() if len(h)==1])
res={}
for w,(addr,hs) in hits.items():
    t,votes=(None,0)
    if w not in ('ScrCmd_Unused_2A1','GetTimeCallback'):
        t,votes=F.resolve_by_callers(w,syms,v9b,bytes(a9))
    if t and votes>=2: res[w]=t&~1; log.append(f'  {w}: {t:#x} by {votes} callers')
    elif len(hs)==1: res[w]=hs[0]; log.append(f'  {w}: {hs[0]:#x} by unique byte match')
    else: raise SystemExit('badge time: could not resolve '+w)
cave=res['ScrCmd_Unused_2A1']; hook=res['GetTimeCallback']+0x32
assert a9[hook-0x02000000:hook-0x02000000+6]==bytes.fromhex('00206060 10bd'.replace(' ','')), 'unexpected GetTimeCallback tail'
d=tempfile.mkdtemp(); asm='/tmp/claude-0/s/387484131896/scratchpad/layer/badgetime.s'
subprocess.run(['arm-none-eabi-as','-mcpu=arm946e-s','-mthumb',asm,'-o',d+'/b.o'],check=True)
subprocess.run(['arm-none-eabi-objcopy','-O','binary','-j','.text',d+'/b.o',d+'/b.bin'],check=True)
code=bytearray(open(d+'/b.bin','rb').read()); assert len(code)<=syms['ScrCmd_Unused_2A1'][1]
# encode each Thumb BL ourselves (plain Thumb->Thumb BL, never BLX)
rel=subprocess.run(['arm-none-eabi-objdump','-r',d+'/b.o'],capture_output=True,text=True).stdout
def bl(at,target):
    o=target-(at+4); assert -0x400000<=o<0x400000 and o%2==0
    return struct.pack('<HH',0xF000|((o>>12)&0x7FF),0xF800|((o>>1)&0x7FF))
nbl=0
for line in rel.splitlines():
    pr=line.split()
    if len(pr)==3 and pr[1].startswith('R_ARM_THM_CALL'):
        o=int(pr[0],16); code[o:o+4]=bl(cave+o,res[pr[2]]); nbl+=1
assert nbl==5, rel
code=bytes(code)
a9[cave-0x02000000:cave-0x02000000+len(code)]=code
off=cave-(hook+4); hi=0xF000|((off>>12)&0x7FF); lo=0xF800|((off>>1)&0x7FF)
a9[hook-0x02000000:hook-0x02000000+6]=struct.pack('<HHH',hi,lo,0xBD10)
A.arm9=bytes(a9); log.append(f'badge clock: hook {hook:#x} -> cave {cave:#x} ({len(code)} bytes); '+', '.join(f'{k}={v:#x}' for k,v in res.items()))

A.saveToFile(OUT)
print('\n'.join(l for l in log if 'swap' not in l or 'narc[' not in l))
print('member swaps:',sum('swap' in l and '[' in l for l in log),' file swaps:',sum(l.startswith('swap ') for l in log))
