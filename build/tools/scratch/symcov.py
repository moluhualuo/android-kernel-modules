import struct,glob,sys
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
        if nm: out.append(nm)
    return out
def undefs(path):
    b=open(path,'rb').read(); ss=secs(b)
    sym=next(x for x in ss if x['name']=='.symtab'); strt=ss[sym['l']]
    stab=b[strt['o']:strt['o']+strt['s']]; out=[]
    for off in range(0,sym['s'],24):
        no,inf,ot,sh,val,sz=struct.unpack_from('<IBBHQQ',b,sym['o']+off)
        if sh==0 and no:
            e=stab.find(b'\0',no); out.append(stab[no:e].decode())
    return out
dev=set()
for p in glob.glob('build/vmods/*.ko')+glob.glob('build/refgki/*.ko'):
    dev.update(versions(p))
print("device oracle symbols:",len(dev))
for ko in ('build/dist/mstd.ko','build/dist/modhide.ko'):
    u=set(undefs(ko)); miss=sorted(u-dev)
    print("\n%s: %d undef, %d not-in-oracle" % (ko,len(u),len(miss)))
    print("  MISSING:", " ".join(miss))
