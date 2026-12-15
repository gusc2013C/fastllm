import json,ctypes as c,time,sys,os,re
from pathlib import Path
p=Path.home()/'AI/DeepSeek-1214'
sys.path.insert(0,str(p));import bankowner as a
m=json.loads(a.state.read_text());h=a.openmap(4,0,m['prefix']+'0')
if not h:raise SystemExit('cache owner is unavailable')
v=a.view(h,4,0,0,1<<20)
if not v:raise SystemExit('cache metadata unavailable')
meta=(c.c_int*(30720*7)).from_address(v+4096)
print(time.ctime(), 'entries',sum(meta[6::7]),'ready',a.ready(m['prefix']),'valid files',m['stamp']==a.stamp())
a.unmap(v);a.close(h)
s=(p/'bank41.log').read_bytes().split(b'[Start]')[-1].decode(errors='replace')
pid=int(re.search(r',\d+ (\d+) server.py',s)[1])
k=c.windll.kernel32
h=k.OpenProcess(0x1000,0,pid)
def read():
 io=(c.c_ulonglong*6)()
 mem=(c.c_ulonglong*8)();mem[0]=64
 k.GlobalMemoryStatusEx(mem)
 k.GetProcessIoCounters(h,c.byref(io))
 return time.time(),io[3],mem[2],mem[4]
x=read();time.sleep(3);b=read()
print('pid',pid,'GiB read',round(b[1]/2**30,2),'MB/s',round((b[1]-x[1])/3e6),'free GiB',round(b[2]/2**30,1),'commit left',round(b[3]/2**30,1))
print(s[-118:])
