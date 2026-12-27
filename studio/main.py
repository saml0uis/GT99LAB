import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import portable as p
import sys,os
def main():
 args=sys.argv[1:]
 p.banner('Setup' if '--wizard' in args else 'Hybrid Workshop' if '--workshop' in args else 'Event Studio')
 if '--setup' in args:
  source=args[args.index('--setup')+1]
 elif '--select' in args or not p.LOCATION.is_file():
  print('Choose the folder containing the original game.exe. Use a separate writable folder for Studio.\nFirst setup reads installed assets and builds a local cache. Disk needs are calculated from the selected content.')
  source=input('Paste or drop game folder here, then press Enter > ').strip().strip('"')
  if not source:raise ValueError('Setup cancelled.')
 else:
  source=p.mounted()[0]
 p.setup(source)
 if '--setup' in args or '--wizard' in args:
  print('Setup complete. Start Event Studio or Hybrid Workshop from the extracted folder.')
  return
 if '--workshop' in args:
  import workshop
  workshop.main()
  return
 if '--play' in args:
  import runner
  runner.run(args[args.index('--play')+1])
 else:
  import server
  p.note('Launching local Event Studio')
  server.main()
if __name__=='__main__':
 try:main()
 except KeyboardInterrupt:sys.exit(1)
 except Exception as e:
  print('[ STOP ] GT99LAB -',str(e) or type(e).__name__,file=sys.stderr)
  print('For a different game folder, run "GT99LAB Event Studio.cmd" --select',file=sys.stderr)
  sys.exit(1)

