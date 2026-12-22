#!/usr/bin/env python3
"""Recompute the analysis, report, slides/scripts, and verification without network."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
for args in [['run_analysis.py'],['build_report.py','--refresh'],['build_presentation.py'],['verify_project.py'],['package_project.py']]:
 subprocess.run([sys.executable,str(ROOT/'analysis'/args[0]),*args[1:]],cwd=ROOT,check=True)
print('Analysis, report, slides, script, and verification complete.')
