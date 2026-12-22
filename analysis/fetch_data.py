#!/usr/bin/env python3
"""Restore the pinned public source CSV, verifying its checksum before writing."""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'data/raw';meta=json.loads((p/'provenance.json').read_text());dest=p/'data_2022_2023.csv'
if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()==meta['sha256']:
 print('Pinned data already present and verified.')
else:
 with urllib.request.urlopen(meta['download_url'],timeout=60) as r:blob=r.read()
 if hashlib.sha256(blob).hexdigest()!=meta['sha256']:raise RuntimeError('Source checksum differs; existing file was not overwritten.')
 dest.write_bytes(blob);print('Downloaded and verified pinned source data.')
