#!/usr/bin/env python3
"""Christmas Platinum layer for Archipelago.

Run this on the .nds that Archipelago's Pokemon Platinum patcher produced for your seed:

    pip install ndspy bsdiff4
    python christmas_ap_layer.py "AP_..._P1_Name.nds" "Christmas_Platinum_AP.nds"

It adds the Christmas visuals (snowy ground, trees, roofs, lighting, battle backgrounds, heavy snow
weather outdoors with no battle Hail), festive town/trainer/shop/nurse text and festive item
descriptions. It never touches items, encounters, trainer parties or anything else your seed changes:
each piece is only applied if that part of the ROM is exactly Archipelago's base version.
"""
import sys, json, hashlib, zipfile, os
import bsdiff4, ndspy.rom, ndspy.narc, ndspy.code, ndspy.codeCompression as cc
here=os.path.dirname(os.path.abspath(__file__))
h=lambda b: hashlib.sha1(b).hexdigest()
def pick_data(rom):
    # choose the data file (Rev 0 or Rev 1 base) whose base fingerprints match this ROM
    best=None
    for name in ('christmas_layer_rev1.zip','christmas_layer_rev0.zip'):
        path=os.path.join(here,name)
        if not os.path.exists(path): continue
        z=zipfile.ZipFile(path); man=json.loads(z.read('manifest.json')); score=0
        for e in man['files']:
            fid=rom.filenames.idOf(e['path'])
            if fid is not None and h(rom.files[fid]) in (e['base_sha1'],e['result_sha1']): score+=1
        score+=sum(1 for e in man.get('members',[])[:40] if rom.filenames.idOf(e['path']) is not None)
        if man['arm9'] and h(rom.arm9) in (man['arm9']['base_sha1'],man['arm9']['result_sha1']): score+=5
        if best is None or score>best[0]: best=(score,name,z,man)
    return best
def main(src,dst):
    rom=ndspy.rom.NintendoDSRom.fromFile(src); done=skipped=0
    best=pick_data(rom)
    if not best or best[0]==0: sys.exit('This ROM does not look like an Archipelago Pokemon Platinum ROM (v0.2.x). Nothing changed.')
    _,name,z,man=best; print('Using',name)
    for e in man['files']:
        fid=rom.filenames.idOf(e['path'])
        if fid is None: print('  skip (missing)',e['path']); skipped+=1; continue
        cur=rom.files[fid]
        if h(cur)==e['result_sha1']: done+=1; continue
        if h(cur)!=e['base_sha1']: print('  skip (changed by AP/seed)',e['path']); skipped+=1; continue
        rom.files[fid]=bsdiff4.patch(bytes(cur),z.read(e['patch'])); done+=1
    narcs={}
    for e in man.get('members',[]):
        fid=rom.filenames.idOf(e['path'])
        if fid is None: skipped+=1; continue
        nc=narcs.setdefault(e['path'],ndspy.narc.NARC(bytes(rom.files[fid])))
        if e['index']>=len(nc.files): skipped+=1; continue
        cur=bytes(nc.files[e['index']])
        if h(cur)==e['result_sha1']: done+=1; continue
        if h(cur)!=e['base_sha1']: print('  skip (changed by AP/seed)',e['path'],'#',e['index']); skipped+=1; continue
        nc.files[e['index']]=bsdiff4.patch(cur,z.read(e['patch'])); done+=1
    for path,nc in narcs.items(): rom.files[rom.filenames.idOf(path)]=nc.save()
    if man['arm9']:
        e=man['arm9']
        if h(rom.arm9)==e['base_sha1']: rom.arm9=bsdiff4.patch(bytes(rom.arm9),z.read(e['patch'])); done+=1
        elif h(rom.arm9)!=e['result_sha1']: print('  skip weather table (arm9 differs from AP base)'); skipped+=1
    ovs=rom.loadArm9Overlays(); touched=False
    for e in man['overlays']:
        o=ovs[e['id']]
        try: d=cc.decompress(o.data) if o.compressed else o.data
        except Exception: d=o.data
        if h(d)==e['result_sha1']: continue
        if h(d)!=e['base_sha1']: print('  skip overlay',e['id']); skipped+=1; continue
        o.data=bsdiff4.patch(bytes(d),z.read(e['patch'])); o.compressed=False; touched=True; done+=1
        rom.files[o.fileID]=o.save(compress=False)
    if touched: rom.arm9OverlayTable=ndspy.code.saveOverlayTable(ovs)
    rom.saveToFile(dst)
    print(f'Christmas layer applied: {done} parts, {skipped} skipped -> {dst}')
if __name__=='__main__':
    if len(sys.argv)<3: print(__doc__); sys.exit(1)
    main(sys.argv[1],sys.argv[2])
