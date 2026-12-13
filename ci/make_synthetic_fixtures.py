#!/usr/bin/env python3
"""Generates 100% SYNTHETIC fixtures (no owner data, no owner artwork) in the exact shapes the tests read:
  ci/_work/synth/003_synthetic_master_data.sql   47 draft records (same INSERT shape as migration 003)
  ci/_work/synth/017_synthetic_c02.sql           1 more (48 total)
  ci/_work/synth/series_content.json + artwork/NN.png   11 episodes, 11 generated PNGs (never real artwork)
Usage: make_synthetic_fixtures.py OUT_DIR"""
import json,os,sys,zlib,struct
out=sys.argv[1];os.makedirs(out+'/artwork',exist_ok=True)
# same kind distribution AND the same record ids as the real baseline (A01-A04, B01, K01, G01, PROFILE, C01, S01-S02, R01-R08, E01-E03, P01-P25) = 47 (+ C02 = 48)
IDS=[('A%02d'%i,'series') for i in range(1,5)]+[('B01','book'),('K01','course'),('G01','game'),('PROFILE','profile'),('C01','challenge')]+[('S%02d'%i,'solution') for i in (1,2)]+[('R%02d'%i,'career') for i in range(1,9)]+[('E%02d'%i,'education') for i in range(1,4)]+[('P%02d'%i,'project') for i in range(1,26)]
assert len(IDS)==47
def rec(i,kind,slug,data):
    return "insert into public.records(id,kind,slug,status,image_slot,data,created_at,updated_at) values ('%s','%s','%s','draft',null,$j$%s$j$::jsonb,now(),now());"%(i,kind,slug,json.dumps(data))
rows=[]
for n,(rid,k) in enumerate(IDS):
    if rid=='A01':d={'title':'Synthetic Series','overview':'','note':'SYNTHETIC test record','url':'','episodes':''}
    else:d={'title':'Synthetic %s %s'%(k,rid),'overview':'Synthetic overview %s.'%rid,'note':'SYNTHETIC test record'}
    if k=='solution' or k=='game':d['dev_status']='In Development'
    rows.append(rec(rid,k,'six-work-personas' if rid=='A01' else 'synthetic-%s'%rid.lower(),d))
open(out+'/003_synthetic_master_data.sql','w').write("-- SYNTHETIC\n"+"\n".join(rows)+"\n")
open(out+'/017_synthetic_c02.sql','w').write("-- SYNTHETIC\nselect 'C02','challenge','synthetic-c02','draft',null,$j$%s$j$::jsonb\n"%json.dumps({'title':'Synthetic hackathon','overview':'Synthetic','note':'SYNTHETIC'}))
def png(w,h,rgb):
    raw=b''.join(b'\x00'+bytes(rgb)*w for _ in range(h))
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
dims=[(800,849),(800,875),(800,875),(800,800),(800,800),(1280,853),(800,533),(800,875),(800,800),(800,533),(800,533)]
eps=[]
for i,(w,h) in enumerate(dims):
    f='syn_%02d.png'%(i+1);open(out+'/artwork/'+f,'wb').write(png(w,h,((i*23)%200+30,(i*57)%200+30,(i*91)%200+30)))
    eps.append({'order':i+1,'episode_label':('Special EP%02d'%(i-5) if i>5 else 'EP%02d'%i),'title':'Synthetic episode %d'%(i+1),'description':'Synthetic description %d.'%(i+1),'artwork':'artwork/'+f,'linkedin_url':'https://lnkd.in/p/synthetic' if i==10 else '','status':'draft'})
json.dump({'series':'Synthetic Series','overview':'Synthetic overview for CI.','episodes':eps},open(out+'/series_content.json','w'),indent=1)
print('synthetic fixtures ->',out)
