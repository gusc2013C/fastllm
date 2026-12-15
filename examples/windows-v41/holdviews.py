import os,time,ctypes as c,json,bankowner as a
p=a.root
meta=json.loads(a.state.read_text())
assert a.ready(meta['prefix']) and a.stamp()==meta['stamp']
views=[]
for i in range(4):
 h=a.openmap(4,0,meta['prefix']+str(i))
 if not h:raise RuntimeError('no bank')
 v=a.view(h,4,0,0,a.size)
 a.close(h)
 if not v:raise RuntimeError('mapping failed')
 views.append(v)
t=time.monotonic()
for j,v in enumerate(views):
 for off in range(0,a.size,256<<20):
  if a.stop.exists() or not a.state.exists() or json.loads(a.state.read_text())['pid']!=meta['pid']:raise SystemExit()
  n=min(a.size-off,256<<20)
  b=memoryview((c.c_ubyte*n).from_address(v+off)).cast('B')[::4096].tobytes()
  if off%(16<<30)==0:print(j,off>>30,round(time.monotonic()-t,2),flush=True)
print('all views active',round(time.monotonic()-t,2),flush=True)
while a.state.exists() and not a.stop.exists() and json.loads(a.state.read_text())['pid']==meta['pid']:time.sleep(1)
