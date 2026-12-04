"""One local speech model at a time; scheduling never changes quality rules."""
from pathlib import Path
import os,sys,time,msvcrt,runpy
APP=Path('D:/Apps/HorseRide');lock=open(APP/'data/maintenance/history-audio-model.lock','a+b');lock.write(b'0');lock.flush();lock.seek(0);deadline=time.monotonic()+900
while True:
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);break
 except OSError:
  if time.monotonic()>deadline:raise SystemExit('Speech resource busy; deferred, never approved')
  time.sleep(1)
try:
 sys.argv[0]=str(APP/'server/local-speech-review.py');runpy.run_path(sys.argv[0],run_name='__main__')
finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
