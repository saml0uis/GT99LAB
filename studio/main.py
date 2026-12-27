import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import portable as p
import sys,os
def player_setup(game,args):
 import subprocess
 folder=game/'EVENTS'
 home=folder/'GT99LAB'
 raw=p.original(game)
 exe=game/'game.exe'
 bundle=p.APP.parent
 player=bundle/'GT99LAB Player.exe'
 expected=p.read(bundle/'Documentation/BUILD.json')['player']['sha256']
 def installed():
  digest=p.hashfile(exe)
  receipt=(home/(digest+'.installed')).read_bytes().splitlines()
  version=receipt[1] if len(receipt)>1 else b''
  if version not in (b'RC7',b'RC8'):
   raise ValueError('Older Player detected. For RC6, use RC6 Restore first, then rerun Setup. Keep EVENTS/GT99LAB and re-export editable packs.')
  reader=p.path(home,'Reader.exe')
  pin='0ffe7a8e916fee74853e3521fdaaf6d70a06a7a238749af41d13511d24b8dcfc' if version==b'RC7' else expected
  p.insist(reader.is_file() and p.hashfile(reader)==pin and not (home/'Reader.exe.config').exists() and
           p.path(home,'progress-ids.txt').is_file(),'Player files missing or mismatched. Use the matching Player to restore or repair before playing.')
  with exe.open('rb') as f:
   f.seek(832)
   section=f.read(40)
   p.insist(section[:8]==b'.reader\0','Unrecognized Player installation.')
   f.seek(int.from_bytes(section[20:24],'little'))
   p.insist(int.from_bytes(f.read(4),'little')==reader.stat().st_size and
            f.read(reader.stat().st_size)==reader.read_bytes(),'Installed reader differs from game.exe. Restore using the matching Player.')
  return version.decode()
 if raw!=exe:
  print('Player '+installed()+' already installed. Kept the existing patch and verified backup.')
 elif not p.read(p.RT/'inventory.json')['nativeAllowed']:
  print('Authoring only. Player needs supported GT2 career data and physics. No game changes.')
  return
 elif '--authoring-only' in args or '--setup' in args:
  print('Authoring only. Run 1 - Setup GT99LAB.cmd interactively to add Player.')
  return
 else:
  print('\nGT99LAB PLAYER   /   Optional installation')
  print('Game file       ',exe)
  print('Original backup ',home/'game.093.original')
  print('Yes backs up and patches game.exe once and creates EVENTS for automatic JSON loading.')
  print('No keeps authoring and isolated tests only. Close GT99 and back up saves before continuing.')
  while True:
   try:answer=input('Install bundled Player in this game folder? [Y/n] > ').strip().lower()
   except EOFError:answer='n'
   if answer in ('','y','yes'):break
   if answer in ('n','no'):
    print('Authoring only selected. No game changes. Rerun Setup to add Player later.')
    return
   print('Enter Y for Player or N for authoring only.')
  p.insist(player.resolve()==player and player.is_file() and p.hashfile(player)==expected,
           'Missing or changed bundled Player. Extract the full ZIP again.')
  print('Installing Player and checking the backup. Please wait...',flush=True)
  result=subprocess.run([str(player),'install',str(game)],cwd=bundle,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
  p.insist(result.returncode==0,'Player setup failed. '+(result.stderr or result.stdout).decode(errors='replace').strip()+
           ' Authoring is configured. Fix the issue and rerun Setup.')
  p.insist(p.original(game)==home/'game.093.original' and installed()=='RC8','Player verification failed.')
  print('Player installed. Verified the original backup and installed reader.')
 print('Drop exported JSON packs here:',folder)
 print('Start game.exe normally. Open Leagues > Custom Events. Restart the game after changing packs.')



def main():
 args=sys.argv[1:]
 p.banner('Setup' if '--wizard' in args else 'Hybrid Workshop' if '--workshop' in args else 'Event Studio')
 if '--setup' in args:
  source=args[args.index('--setup')+1]
 elif '--select' in args or not p.LOCATION.is_file():
  print('Choose the folder containing game.exe (original or Player installed). Use a separate writable folder for Studio.\nFirst setup reads installed assets and builds a local cache. Disk needs are calculated from the selected content.')
  source=input('Paste or drop game folder here, then press Enter > ').strip().strip('"')
  if not source:raise ValueError('Setup cancelled.')
 else:
  source=p.mounted()[0]
 p.setup(source)
 if '--setup' in args or '--wizard' in args:
  if '--wizard' in args:player_setup(p.GAME,args)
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

