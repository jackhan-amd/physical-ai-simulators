"""Apply the reviewed, pinned integration patches without resetting user changes."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);args=p.parse_args()
recipe=Path(__file__).resolve().parents[1]
pins=json.loads((recipe/'sources.json').read_text())
for item in json.loads((recipe/'compatibility.json').read_text())['patches']:
 source=args.root.expanduser().resolve()/'sources'/item['source'];patch=recipe/item['patch']
 if hashlib.sha256(patch.read_bytes()).hexdigest()!=item['sha256']:raise SystemExit('Patch hash mismatch: '+item['source'])
 actual=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
 if actual!=pins[item['source']]['commit']:raise SystemExit('Source pin mismatch: '+item['source'])
 cmd=['git','-C',str(source),'apply']
 if subprocess.run(cmd+['--reverse','--check',str(patch)],capture_output=True).returncode==0:
  print(item['source']+': declared patch already applied');continue
 subprocess.run(cmd+['--check',str(patch)],check=True)
 subprocess.run(cmd+[str(patch)],check=True)
 print(item['source']+': applied declared compatibility patch')
