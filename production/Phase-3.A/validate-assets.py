import argparse,json,hashlib,pathlib,sys
p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();root=pathlib.Path(a.root); rows=json.loads(pathlib.Path(__file__).with_name('asset-registry.json').read_text(encoding='utf-8'));bad=[]
for r in rows:
 f=root/r['path']
 if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=r['sha256']:bad.append(r['path'])
print(json.dumps({'total':len(rows),'pass':len(rows)-len(bad),'fail':bad},ensure_ascii=False,indent=2));sys.exit(bool(bad))
