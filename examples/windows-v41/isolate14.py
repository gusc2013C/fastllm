import ctypes as c,json,re,time,subprocess
from pathlib import Path
root=Path.home()/'AI/DeepSeek-1214'
s=(root/'bank41.log').read_bytes().split(b'[Start]')[-1].decode(errors='replace')
pid=int(re.findall(r'Started server process \[(\d+)\]',s)[-1])
pins=list(map(int,re.findall(r'use cpu (\d+), bind to numa',s)))
k=c.WinDLL('kernel32',use_last_error=True)
P=c.c_void_p
W=c.c_ushort
class Aff(c.Structure):
 _fields_=[('mask',c.c_uint64),('g',W),('reserved',W*3)]
k.OpenThread.restype=P
k.GetThreadGroupAffinity.argtypes=[P,c.POINTER(Aff)]
k.SetThreadGroupAffinity.argtypes=[P,c.POINTER(Aff),c.POINTER(Aff)]
k.GetProcessIdOfThread.argtypes=[P]
k.CloseHandle.argtypes=[P]
def threads():
 ids=subprocess.check_output(['powershell','-nop','-c',f'(Get-Process -Id {pid}).Threads.Id']).split()
 out={}
 for tid in ids:
  h=k.OpenThread(0x0040,False,int(tid))
  if not h:continue
  a=Aff()
  if k.GetThreadGroupAffinity(h,c.byref(a)) and a.mask.bit_count()==1:
   cpu=a.g*64+a.mask.bit_length()-1
   out.setdefault(cpu,[]).append(int(tid))
  k.CloseHandle(h)
 return out
import os,sys,statistics
from workload import one
def choose():
 # Pick 3 of 4 physical cores per L3, sampling both SMT siblings.
 py=os.environ.get("FT41_MONITOR_PY",sys.executable)
 cmd="import psutil,json;print(json.dumps(psutil.cpu_percent(interval=2.5,percpu=True)))"
 samples=json.loads(subprocess.check_output([py,'-c',cmd]))
 assert len(samples)==128
 order=list(pins)
 for base in range(0,128,8):
  ii=[i for i,cpu in enumerate(pins) if cpu//8==base//8]
  assert len(ii)==3
  cores=list(range(base,base+8,2))
  cores.sort(key=lambda x:samples[x]+samples[x+1])
  for i,cpu in zip(ii,cores[:3]):order[i]=cpu
 def score(ids):return round(sum(samples[x]+samples[x+1] for x in ids)/100,2)
 print('selection',score(pins),score(order),order,flush=True)
 return order
import bankctl as ctl
rows=ctl.listener()
assert any(r[3]=='LISTENING' and int(r[4])==pid for r in rows)
assert all(r[3] in ('LISTENING','TIME_WAIT') for r in rows)
assert len(set(pins))==len(pins)==48
ts=threads()
assert set(ts)==set(pins) and all(len(v)==1 for v in ts.values())
handles=[]
def setpins(order):
 for (h,prev),cpu in zip(handles,order):
  a=Aff(1<<(cpu%64),cpu//64)
  assert k.SetThreadGroupAffinity(h,c.byref(a),None),c.get_last_error()
 assert set(threads())==set(order)
try:
 for cpu in pins:
  h=k.OpenThread(0x0060,False,ts[cpu][0])
  assert h and k.GetProcessIdOfThread(h)==pid
  a=Aff()
  assert k.GetThreadGroupAffinity(h,c.byref(a)) and a.g==cpu//64 and a.mask==1<<(cpu%64)
  handles.append((h,a))
 for i in range(3):
  setpins(pins)
  one("prime14",i,0,96)
  isolated=choose()
  for mode in ([0,1,1,0] if i!=1 else [1,0,0,1]):
   setpins(isolated if mode else pins)
   one("isolate14",i,mode,128)
finally:
 failed=0
 for h,prev in handles:
  if not k.SetThreadGroupAffinity(h,c.byref(prev),None):failed+=1
  k.CloseHandle(h)
 print("restored",len(handles)-failed,"of",len(handles),flush=True)
 assert not failed and ts==threads()
