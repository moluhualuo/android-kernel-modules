import struct,sys
def modinfo(path):
    b=open(path,'rb').read()
    e_shoff,=struct.unpack_from('<Q',b,0x28); es,en,si=struct.unpack_from('<HHH',b,0x3A)
    secs=[]
    for i in range(en):
        n,t,f,a,o,s,l,inf,al,ent=struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*es)
        secs.append(dict(n=n,o=o,s=s))
    sh=secs[si]; st=b[sh['o']:sh['o']+sh['s']]
    for x in secs:
        e=st.find(b'\0',x['n']); x['name']=st[x['n']:e].decode()
    m=next(x for x in secs if x['name']=='.modinfo')
    raw=b[m['o']:m['o']+m['s']]; d={}
    for it in raw.split(b'\0'):
        if b'=' in it:
            k,v=it.split(b'=',1); d[k.decode()]=v.decode('ascii','replace')
    return d
for p in sys.argv[1:]:
    d=modinfo(p)
    print("%-40s license=%-12r name=%-8r intree=%r" % (p,d.get('license'),d.get('name'),d.get('intree')))
