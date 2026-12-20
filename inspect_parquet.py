from thrift.protocol.TCompactProtocol import TCompactProtocol
from thrift.transport.TTransport import TMemoryBuffer
from thrift.Thrift import TType
import struct

def read(p,t):
 if t==TType.STRUCT:
  p.readStructBegin(); d={}
  while True:
   _,ty,i=p.readFieldBegin()
   if ty==TType.STOP: break
   d[i]=read(p,ty);p.readFieldEnd()
  p.readStructEnd();return d
 if t==TType.LIST or t==TType.SET:
  ty,n=p.readListBegin(); a=[read(p,ty) for _ in range(n)];p.readListEnd();return a
 if t==TType.MAP:
  k,v,n=p.readMapBegin(); a=[(read(p,k),read(p,v)) for _ in range(n)];p.readMapEnd();return a
 return {TType.BOOL:p.readBool,TType.BYTE:p.readByte,TType.I16:p.readI16,TType.I32:p.readI32,TType.I64:p.readI64,TType.DOUBLE:p.readDouble,TType.STRING:p.readBinary}[t]()
def metadata(path):
 with open(path,'rb') as f:
  f.seek(-8,2);n,magic=struct.unpack('<I4s',f.read(8));assert magic==b'PAR1';f.seek(-8-n,2);return read(TCompactProtocol(TMemoryBuffer(f.read(n))),TType.STRUCT)
