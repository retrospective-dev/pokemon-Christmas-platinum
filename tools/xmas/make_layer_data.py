# Builds christmas_layer.zip: per-file bsdiff patches from AP's base ROM to the Christmas-merged base ROM.
import sys, json, hashlib, zipfile, bsdiff4
import ndspy.rom, ndspy.codeCompression as cc
S='/tmp/claude-0/s/387484131896/scratchpad/'
A=ndspy.rom.NintendoDSRom.fromFile(S+sys.argv[1]); M=ndspy.rom.NintendoDSRom.fromFile(S+sys.argv[2])
h=lambda b: hashlib.sha1(b).hexdigest()
man={'files':[], 'arm9':None, 'overlays':[]}
z=zipfile.ZipFile(S+'layer/out/'+sys.argv[3],'w',zipfile.ZIP_DEFLATED)
for i,f in enumerate(M.files):
    try: n=M.filenames.filenameOf(i)
    except Exception: n=None
    if not n: continue
    ai=A.filenames.idOf(n)
    if ai is None or A.files[ai]==f: continue
    pname=f'p{len(man["files"]):03d}.bsdiff'; z.writestr(pname,bsdiff4.diff(bytes(A.files[ai]),bytes(f)))
    man['files'].append({'path':n,'base_sha1':h(A.files[ai]),'result_sha1':h(f),'patch':pname})
if A.arm9!=M.arm9:
    z.writestr('arm9.bsdiff',bsdiff4.diff(bytes(A.arm9),bytes(M.arm9))); man['arm9']={'base_sha1':h(A.arm9),'result_sha1':h(M.arm9),'patch':'arm9.bsdiff'}
oa,om=A.loadArm9Overlays(),M.loadArm9Overlays()
def dec(o):
    try: return cc.decompress(o.data)
    except Exception: return o.data
for k in om:
    da,dm=dec(oa[k]),dec(om[k])
    if da!=dm:
        pn=f'ov{k}.bsdiff'; z.writestr(pn,bsdiff4.diff(bytes(da),bytes(dm))); man['overlays'].append({'id':k,'base_sha1':h(da),'result_sha1':h(dm),'patch':pn})
z.writestr('manifest.json',json.dumps(man,indent=1)); z.close()
print(len(man['files']),'files;','arm9' if man['arm9'] else 'no arm9',';',len(man['overlays']),'overlays')
