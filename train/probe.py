import urllib.request, zlib, sys, concurrent.futures as cf
H='https://g-772fa5.cd4fe.0ec8.data.globus.org/1/published/publication_967/submitted_data/data/audio/'
def first(y,n):
    r=urllib.request.Request(f'{H}beehives_{y}/audio_{y}_chunk_{n}.tar.gz',headers={'Range':'bytes=0-8191','User-Agent':'research-download'})
    b=urllib.request.urlopen(r,timeout=60).read(); d=zlib.decompressobj(31).decompress(b)
    names=[]
    i=0
    while i+512<=len(d):
        nm=d[i:i+100].rstrip(b'\0').decode('utf8','replace')
        if not nm: break
        sz=int(d[i+124:i+135].strip(b'\0 ') or b'0',8); names.append((nm,sz)); i+=512+(sz+511)//512*512
    return y,n,names
with cf.ThreadPoolExecutor(4) as ex:
    for y,n,x in sorted(ex.map(lambda a:first(*a),[(2021,i) for i in range(1,19)]+[(2022,i) for i in range(1,132)])): print(y,n,x[:3])
