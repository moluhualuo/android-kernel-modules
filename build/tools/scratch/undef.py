import struct,sys
def parse(path):
    b=open(path,'rb').read()
    e_shoff,=struct.unpack_from('<Q',b,0x28); es,en,si=struct.unpack_from('<HHH',b,0x3A)
    secs=[]
    for i in range(en):
        name,typ,flags,addr,offset,size,link,info,align,entsize=struct.unpack_from('<IIQQQQIIQQ',b,e_shoff+i*es)
        secs.append(dict(name_off=name,offset=offset,size=size,link=link))
    shstr=secs[si]; st=b[shstr['offset']:shstr['offset']+shstr['size']]
    for s in secs:
        e=st.find(b'\0',s['name_off']); s['name']=st[s['name_off']:e].decode()
    return b,secs
def undefs(path):
    b,secs=parse(path)
    syms=next(s for s in secs if s['name']=='.symtab'); strt=secs[syms['link']]
    stab=b[strt['offset']:strt['offset']+strt['size']]
    out=[]
    for off in range(0,syms['size'],24):
        nameoff,info,other,shndx,value,size=struct.unpack_from('<IBBHQQ',b,syms['offset']+off)
        if shndx==0 and nameoff:
            e=stab.find(b'\0',nameoff); out.append(stab[nameoff:e].decode())
    return out
for p in sys.argv[1:]:
    u=sorted(set(undefs(p)))
    print("== %s: %d undefined" % (p,len(u)))
    print(" ".join(u))
