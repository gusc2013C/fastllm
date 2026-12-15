from pathlib import Path
import time,json
from checkforecast import one
for n in (2,1,0):
 one('second-prime',n,0,96)
 for mode in ([1,0,0,1] if n!=1 else [0,1,1,0]):
  one('reverse',n,mode,144)
Path('forecast41.txt').write_text('0')
print('complete',flush=True)
