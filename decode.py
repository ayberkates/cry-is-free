from inspect_parquet import *
import ctypes,zlib
z=ctypes.CDLL('libzstd.so.1');z.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];z.ZSTD_decompress.restype=ctypes.c_size_t

def hybrid(b,w,n):
 out=[];i=0
 while len(out)<n:
  h=0;s=0
  while True:
   a=b[i];i+=1;h|=(a&127)<<s;s+=7
   if a<128:break
  assert h>0
  if h&1:
   count=(h>>1)*8;size=count*w//8;v=int.from_bytes(b[i:i+size],'little');i+=size;mask=(1<<w)-1
   out.extend((v>>(j*w))&mask for j in range(min(count,n-len(out))))
  else:
   size=(w+7)//8;v=int.from_bytes(b[i:i+size],'little');i+=size;out.extend([v]*min(h>>1,n-len(out)))
 return out

def column(f,c):
 assert c[1]==6 and c[4]==6
 f.seek(c.get(11,c[9]));b=f.read(c[7]);t=TMemoryBuffer(b);p=TCompactProtocol(t);out=[];dictionary=[]
 while t.cstringio_buf.tell()<len(b):
  h=read(p,TType.STRUCT);compressed=t.read(h[3]);assert zlib.crc32(compressed)==h[4]%2**32
  buf=ctypes.create_string_buffer(h[2]);size=z.ZSTD_decompress(buf,h[2],compressed,len(compressed));assert size==h[2];raw=buf.raw
  if h[1]==2:
   pos=0
   for _ in range(h[7][1]):
    n=struct.unpack_from('<I',raw,pos)[0];pos+=4;dictionary.append(raw[pos:pos+n]);pos+=n
   assert pos==len(raw)
  elif h[1]==0:
   n=h[5][1];length=struct.unpack_from('<I',raw)[0];defs=hybrid(raw[4:4+length],1,n);ids=iter(hybrid(raw[5+length:],raw[4+length],sum(defs)));out.extend(dictionary[next(ids)] if d else None for d in defs)
  else: raise ValueError(h)
 assert len(out)==c[5];return out

def rows(path):
 names=['replay_tag','game_mode','ranked_league','result','payload_json']
 with open(path,'rb') as f:
  for rg in metadata(path)[4]:
   cols={c[3][3][0].decode():c[3] for c in rg[1]};vals=[column(f,cols[n]) for n in names]
   for v in zip(*vals):yield dict(zip(names,[x.decode() if x is not None else None for x in v]))
