#!/usr/bin/env python3
"""Verify forecast lineage, saved-model predictions, numerical reporting, and files."""
from pathlib import Path
import sys,json,hashlib,subprocess,re,os
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'.deps').exists():sys.path.append(str(ROOT/'.deps'))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.cache/matplotlib'))
import numpy as np,pandas as pd,joblib,pymupdf
from sklearn.metrics import mean_absolute_error,mean_squared_error

checks=[]
def check(name,condition,detail=''):
 checks.append({'check':name,'passed':bool(condition),'detail':str(detail)})
 if not condition:raise AssertionError(name+': '+str(detail))

def main():
 raw=ROOT/'data/raw/data_2022_2023.csv';audit=json.loads((ROOT/'artifacts/data_audit.json').read_text())
 check('Raw data checksum matches provenance',hashlib.sha256(raw.read_bytes()).hexdigest()==audit['source_sha256'])
 clean=pd.read_csv(ROOT/'data/processed/clean_routines.csv',parse_dates=['start','end'])
 d=pd.read_csv(ROOT/'data/processed/model_matrix.csv',parse_dates=['start','end','max_history_end'])
 t=pd.read_csv(ROOT/'artifacts/test_predictions.csv',parse_dates=['start','end','max_history_end'])
 check('Primary test row identifiers unique',t.row_id.is_unique)
 check('No clean key duplicated',not clean.duplicated(['athlete','Competition','Round','Apparatus']).any())
 check('Positive bounded targets',clean.E_Score.between(0,10,inclusive='right').all())
 h=d[d.n_prior.gt(0)]
 check('Every recorded history ends before target competition',h.max_history_end.lt(h.start).all())
 tr=d[d.end.lt('2023-09-01')&d.n_prior.gt(0)]
 check('Chronological training / test separation',tr.end.max()<t.start.min())
 check('No event shared between training and test',not set(tr.Competition)&set(t.Competition))
 check('Identical primary test cohort across models',len(t)==audit['test_n'] and t.n_prior.gt(0).all())
 # Independently reconstruct sampled history summaries directly from clean records.
 # This checks saved lineage and arithmetic rather than invoking feature-builder code.
 sampled=d.sample(35,random_state=4241)
 for r in sampled.itertuples():
  g=clean[(clean.athlete==r.athlete)&(clean.Apparatus==r.Apparatus)&(clean.end<r.start)]
  assert len(g)==r.n_prior
  if len(g):
   assert np.isclose(g.E_Score.mean(),r.hist_mean_e,atol=1e-10)
   assert np.isclose(g.D_Score.mean(),r.hist_mean_d,atol=1e-10)
   ev=g.groupby(['Competition','start','end'],as_index=False).agg(E_Score=('E_Score','mean'),D_Score=('D_Score','mean')).sort_values(['end','start','Competition'])
   assert len(ev)==r.n_events
   assert np.isclose(ev.E_Score.iloc[-1],r.last_e,atol=1e-10)
   assert np.isclose(ev.E_Score.tail(3).mean(),r.recent3_e,atol=1e-10)
 check('Independent raw-record reconstruction of 35 random histories',True)
 sel=json.loads((ROOT/'artifacts/frozen_selection.json').read_text());cv=pd.read_csv(ROOT/'tables/cv_selected_models.csv')
 check('Model selected solely by recorded validation criterion',sel['selected_overall_model']==cv.sort_values(['cv_rmse','model']).model.iloc[0])
 results=pd.read_csv(ROOT/'tables/test_model_comparison.csv').set_index('model')
 for model in ['Elastic net','Random forest','Gradient boosting']:
  m=joblib.load(ROOT/'artifacts'/f'{model.lower().replace(" ","_")}.joblib')
  predictions=m.predict(t)
  check(f'Saved {model} reproduces test predictions',np.allclose(predictions,t[model],rtol=1e-9,atol=1e-9))
  names=m['preprocess'].get_feature_names_out()
  check(f'{model} design excludes current scores and identities',not any(any(v in n for v in ['E_Score','D_Score','row_id','athlete','Round','Competition','Country','Rank','Penalty','Location']) for n in names))
 for model in results.index:
  r=results.loc[model];p=t[model].to_numpy();y=t.E_Score.to_numpy()
  check(f'{model} reported MAE/RMSE match saved observations',np.isclose(r.mae,mean_absolute_error(y,p),atol=1e-9) and np.isclose(r.rmse,np.sqrt(mean_squared_error(y,p)),atol=1e-9))
 q=pd.read_csv(ROOT/'artifacts/test_prediction_intervals.csv');ir=pd.read_csv(ROOT/'tables/prediction_interval_evaluation.csv').set_index('apparatus')
 check('Prediction intervals are ordered',q.lower_10.le(q.upper_90).all())
 coverage=((q.E_Score>=q.lower_10)&(q.E_Score<=q.upper_90)).mean()
 check('Interval coverage matches saved outcomes',np.isclose(coverage,ir.loc['Overall','coverage'],atol=1e-9))
 pdf=pymupdf.open(ROOT/'reports/final_report.pdf')
 check('Main report at most ten pages',len(pdf)<=10,f'{len(pdf)} pages including references')
 text='\n'.join(p.get_text() for p in pdf)
 for s in ['Abstract','Related work','Research questions and contributions','Acknowledgments and AI-use statement','References','Nathaniel Maretzki']:
  check('Report includes '+s,s in text)
 for n in ['0.558','0.618','9.7%','84.2%']:
  check('Principal computed result appears in PDF: '+n,n in text)
 bounds=[]
 for i,page in enumerate(pdf):
  for b in page.get_text('dict')['blocks']:
   if b['type']!=0:continue
   x0,y0,x1,y1=b['bbox']
   if x0<10 or x1>602 or y0<8 or y1>780:bounds.append((i+1,b['bbox']))
 check('PDF text remains inside page bounds',not bounds,bounds)
 check('No missing-glyph boxes in extracted text','\ufffd' not in text and '\u25a0' not in text)
 check('All six final figures exported in PNG and vector PDF',all((ROOT/'figures'/f'{name}.{ext}').exists() for name in ['01_data_and_design','02_model_comparison','03_apparatus_and_history','04_ablation_and_coefficients','05_residuals_and_competitions','06_prediction_intervals'] for ext in ['png','pdf']))
 deck=pymupdf.open(ROOT/'presentation/presentation_slides.pdf');check('Presentation has eight slides',len(deck)==8)
 from pptx import Presentation
 ppt=Presentation(ROOT/'presentation/presentation_slides.pptx')
 source=json.loads((ROOT/'presentation/slides_source.json').read_text())
 check('Editable PowerPoint has eight slides',len(ppt.slides)==8)
 check('Every PowerPoint slide contains its script in speaker notes',all(sl.notes_slide.notes_text_frame.text.strip()==src.get('speaker_notes',src['narration']).strip() for sl,src in zip(ppt.slides,source)))
 check('PowerPoint shapes remain inside slide bounds',all(shape.left>=0 and shape.top>=0 and shape.left+shape.width<=ppt.slide_width+100 and shape.top+shape.height<=ppt.slide_height+100 for sl in ppt.slides for shape in sl.shapes))
 manifest=json.loads((ROOT/'presentation/timing_manifest.json').read_text())
 check('Suggested slide timings sum to five minutes',sum(s['suggested_duration_seconds'] for s in manifest['slides'])==300)
 script=(ROOT/'presentation/narration_script.md').read_text()
 check('Script contains narration for every slide',all(f'## Slide {i}:' in script for i in range(1,9)))
 check('No video or audio deliverable included',not any((ROOT/'presentation').glob('*.mp4')) and not any((ROOT/'presentation').glob('*.aiff')))
 (ROOT/'documentation/verification_results.json').write_text(json.dumps({'all_passed':True,'checks':checks},indent=2)+'\n')
 print(f'All {len(checks)} verification checks passed.',flush=True)

if __name__=='__main__':main()
