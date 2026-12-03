import struct,glob
def secs(b):
    e_shoff,=struct.unpack_from('<Q',b,0x28); es,en,si=struct.unpack_from('<HHH',b,0x3A)
    out=[]
    for i in range(en):
        n,t,f,a,o,s,l,inf,al,ent=struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*es)
        out.append(dict(n=n,o=o,s=s,l=l))
    sh=out[si]; st=b[sh['o']:sh['o']+sh['s']]
    for x in out:
        e=st.find(b'\0',x['n']); x['name']=st[x['n']:e].decode('ascii','replace')
    return out
def versions(path):
    b=open(path,'rb').read(); ss=secs(b)
    v=next((x for x in ss if x['name']=='__versions'),None)
    if not v: return []
    raw=b[v['o']:v['o']+v['s']]; out=[]
    for off in range(0,len(raw)-63,64):
        crc,=struct.unpack_from('<Q',raw,off)
        nm=raw[off+8:off+64].split(b'\0')[0].decode('ascii','replace')
        if nm: out.append((nm,crc))
    return out
oracle={}; conf={}
for p in glob.glob('build/vmods/*.ko'):
    for n,c in versions(p):
        if n in oracle and oracle[n]!=c: conf.setdefault(n,set()).add(c)
        else: oracle[n]=c
for ko in ('build/dist/mstd.ko','build/dist/modhide.ko'):
    print("\n=== %s ===" % ko)
    bad=0; noref=0
    for n,c in sorted(versions(ko)):
        d=oracle.get(n)
        if d is None:
            print("  NO-REF   %-32s 0x%08x"%(n,c)); noref+=1
        elif d!=c:
            print("  CRC-DIFF %-32s ko=0x%08x dev=0x%08x"%(n,c,d)); bad+=1
    print("  summary: diff=%d noref=%d total=%d"%(bad,noref,len(versions(ko))))
