"""Fetch pinned BAM integration dependencies into configured runtime storage."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);args=p.parse_args()
root=args.root.expanduser().resolve();root.mkdir(parents=True,exist_ok=True)
pins=json.loads((Path(__file__).resolve().parents[1]/'sources.json').read_text())
for name,record in pins.items():
 target=root/'sources'/name
 if not target.exists():
  subprocess.run(['git','clone','--filter=blob:none','--no-checkout',record['url'],str(target)],check=True)
  subprocess.run(['git','-C',str(target),'checkout','--detach',record['commit']],check=True)
 actual=subprocess.check_output(['git','-C',str(target),'rev-parse','HEAD'],text=True).strip()
 if actual!=record['commit']:raise SystemExit('Source mismatch: '+name)
 if subprocess.check_output(['git','-C',str(target),'status','--porcelain'],text=True).strip():raise SystemExit('Source is modified: '+name)
 print(name+': '+actual)
