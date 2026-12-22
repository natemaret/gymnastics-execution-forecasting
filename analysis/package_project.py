#!/usr/bin/env python3
"""Package deliverables and original source materials, excluding local tool installs."""
from pathlib import Path
import json,hashlib,zipfile
ROOT=Path(__file__).resolve().parents[1]
ignore={'.deps','.cache','.venv','__pycache__'}
manifest=ROOT/'documentation/deliverable_manifest.json';archive=ROOT/'submission_package.zip'
files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and not any(part in ignore for part in p.relative_to(ROOT).parts) and p.name!='.DS_Store' and p not in [archive,manifest]]
rows=[{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
manifest.write_text(json.dumps({'root':'final_proj','description':'Final report, analysis, figures/tables, editable slides and per-slide scripts; original supplied materials preserved. No audio or video.','files':rows},indent=2)+'\n')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files+[manifest]:z.write(p,arcname=str(Path('final_proj')/p.relative_to(ROOT)))
with zipfile.ZipFile(archive) as z:
 if z.testzip() is not None:raise RuntimeError('Archive integrity check failed')
 assert not any(n.endswith(('.mp4','.aiff','.wav','.mp3')) for n in z.namelist())
print(f'Packaged {len(files)+1} files, {archive.stat().st_size/1024/1024:.1f} MB. Archive integrity verified.')
