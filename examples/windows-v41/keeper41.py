import ctypes as c, mmap, time, os, concurrent.futures as cf, sys
from pathlib import Path
root=Path.home()/'AI/DeepSeek-1214'
files=[root/'ssd-model'/('model-000%d-of-00048.safetensors'%i) for i in (47,48)]
def avail():
 k=c.windll.kernel32
 v=(c.c_ulonglong*8)();v[0]=64
 assert k.GlobalMemoryStatusEx(v)
 return v[2]/(1<<30)
import json
stop=root/'keeper.stop'; pid=root/'keeper.pid'
maps=[]
try:
 if pid.exists():raise RuntimeError('Check existing keeper.pid first')
 for f in files:
  with f.open('rb') as fd:
   maps.append(mmap.mmap(fd.fileno(),0,access=mmap.ACCESS_READ))
 pid.write_text(str(os.getpid()))
 def report(tag):
  t=time.monotonic()
  for mm in maps:
   _=mm[::(4<<20)]
  print(tag,time.ctime(),round(time.monotonic()-t,3),round(avail(),1),flush=True)
 report('sample')
 t=time.monotonic()
 for mm in maps:
  for offset in range(0,len(mm),128<<20):
   if stop.exists() or avail()<32:raise SystemExit()
   _=mm[offset:offset+(128<<20):4096]
 print('map full',time.ctime(),round(time.monotonic()-t,3),round(avail(),1),flush=True)
 while not stop.exists():
  if (root/'keeper.check').exists():
   report('sample')
   (root/'keeper.check').unlink(missing_ok=True)
  time.sleep(2)
finally:
 for mm in maps:mm.close()
 if pid.exists() and pid.read_text()==str(os.getpid()):
  pid.unlink()
  stop.unlink(missing_ok=True)
