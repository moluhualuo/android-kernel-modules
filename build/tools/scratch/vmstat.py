import glob, collections
def vermagic(path):
    b=open(path,'rb').read(300000)
    i=b.find(b'vermagic=')
    if i<0: return None
    j=b.find(b'\0',i)
    return b[i+9:j].decode('ascii','replace')
c=collections.Counter()
for p in glob.glob('build/vmods/*.ko'):
    c[vermagic(p)]+=1
for v,n in c.most_common():
    print(f"{n:4d}  {v}")
print("total", sum(c.values()))
