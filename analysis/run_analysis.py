#!/usr/bin/env python3
"""Reproduce the event-separated gymnastics forecasting study (no network needed)."""
from __future__ import annotations
import os, sys, json, re, hashlib, platform, time, warnings, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if (ROOT/'.deps').exists(): sys.path.append(str(ROOT/'.deps'))
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'.cache'/'matplotlib'))
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
import pandas as pd
import scipy, sklearn, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import ElasticNet
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import ParameterGrid
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.base import clone
import joblib

SEED = 4241
TEST_START = pd.Timestamp('2023-09-01')
APP = ['BB','FX','UB','VT']
COLORS = ['#256075','#c16a32','#547d4f','#86558b','#5379ae','#b18c2c','#405460']
FEATURE_GROUPS = {
 'Recent history': ['last_e','recent3_e','last_d','days_since'],
 'Long-run history': ['hist_mean_e','hist_sd_e','hist_mean_d','n_prior','n_events'],
}
FULL = sum(FEATURE_GROUPS.values(), [])
FEATURE_SETS = {'Apparatus only': [], 'Recent only': FEATURE_GROUPS['Recent history'],
                'Long-run only': FEATURE_GROUPS['Long-run history'], 'All history': FULL}
FOLDS = [('2023-01-01','2023-04-01'), ('2023-04-01','2023-06-01'), ('2023-06-01','2023-09-01')]
MODEL_NAMES = ['Apparatus mean','Historical mean','Last event','Pooled history','Elastic net','Random forest','Gradient boosting']
AUDIT = {}

def save_json(obj, path):
 def cast(v):
  if isinstance(v, (np.integer,)): return int(v)
  if isinstance(v, (np.floating,)): return float(v)
  if isinstance(v, (pd.Timestamp,Path)): return str(v)
  if isinstance(v, np.ndarray): return v.tolist()
  raise TypeError(type(v).__name__)
 Path(path).write_text(json.dumps(obj, indent=2, default=cast, allow_nan=False)+'\n')

def csv(df,name): df.to_csv(ROOT/'tables'/f'{name}.csv',index=False,float_format='%.10g')

def normalize(v):
 s=unicodedata.normalize('NFKD',str(v))
 return re.sub(r'[^A-Z0-9]+','', ''.join(c for c in s if not unicodedata.combining(c)).upper())

def date_range(s):
 """Parse the three documented date-range formats without ambiguous inference."""
 s=s.replace('Sept','Sep').replace('June','Jun').replace('July','Jul')
 m=re.fullmatch(r'(\d+)-(\d+) ([A-Za-z]+) (\d{4})',s)
 if m:
  a,b,mo,y=m.groups(); return pd.to_datetime(f'{a} {mo} {y}'),pd.to_datetime(f'{b} {mo} {y}')
 m=re.fullmatch(r'(\d+) ([A-Za-z]+) (\d{4}) - (\d+) ([A-Za-z]+) (\d{4})',s)
 if m:
  a,mo,y,b,mo2,y2=m.groups();return pd.to_datetime(f'{a} {mo} {y}'),pd.to_datetime(f'{b} {mo2} {y2}')
 m=re.fullmatch(r'(\d+) ([A-Za-z]+)-(\d+) ([A-Za-z]+) (\d{4})',s)
 if m:
  a,mo,b,mo2,y=m.groups();return pd.to_datetime(f'{a} {mo} {y}'),pd.to_datetime(f'{b} {mo2} {y}')
 raise ValueError(f'Unrecognized event date: {s}')

def clean_data():
 raw_path=ROOT/'data/raw/data_2022_2023.csv';raw=pd.read_csv(raw_path)
 AUDIT['source_rows']=len(raw);AUDIT['source_sha256']=hashlib.sha256(raw_path.read_bytes()).hexdigest()
 AUDIT['source_version']='2c853bf132c2c2e00bc8376b28f257b17745d75b'
 w=raw.loc[raw.Gender.eq('w')].copy();w['row_id']=w.index
 AUDIT['women_raw_rows']=len(w);AUDIT['women_raw_identity_strings']=len(w[['FirstName','LastName','Country']].drop_duplicates())
 w['athlete']=w.apply(lambda r: '|'.join([normalize(r.FirstName),normalize(r.LastName),normalize(r.Country)]),axis=1)
 w['start'],w['end']=zip(*w.Date.map(date_range))
 corrections={
 '2022 Varna World Challenge Cup':('2022-05-26','2022-05-29','https://www.gymnastics.sport/asset.php?id=fidb_12199'),
 '2022 U.S. Championships':('2022-08-18','2022-08-21','https://usagym.org/events/2022-oofos-u-s-gymnastics-championships/'),
 '2023 U.S. Championships':('2023-08-24','2023-08-27','https://usagym.org/all-time-greats-set-for-2023-xfinity-u-s-gymnastics-championships/'),
 }
 corr=[]
 for event,(a,b,url) in corrections.items():
  ix=w.Competition.eq(event)
  corr.append({'competition':event,'original':'; '.join(w.loc[ix,'Date'].unique()),'start':a,'end':b,'source':url,'reason':'Correct erroneous month' if 'Varna' in event else 'Use full event window conservatively'})
  w.loc[ix,'start']=pd.Timestamp(a);w.loc[ix,'end']=pd.Timestamp(b)
 csv(pd.DataFrame(corr),'date_corrections')
 excluded=[]
 def drop(mask,reason):
  nonlocal w
  x=w.loc[mask].copy();x['exclusion_reason']=reason;excluded.append(x);w=w.loc[~mask].copy()
 drop(w.Apparatus.eq('VT2'),'Second vault: forecast first vault only')
 AUDIT['second_vault_rows_removed']=len(excluded[-1])
 drop(~w.Apparatus.isin(['BB','FX','UB','VT','VT1']),'Unexpected apparatus')
 w['Apparatus']=w.Apparatus.replace({'VT1':'VT'})
 drop(w.FirstName.isna() | w.LastName.isna() | w.Country.isna(),'Missing athlete identity')
 drop(~w.E_Score.between(0,10,inclusive='right') | ~w.D_Score.gt(0) | ~w.Score.gt(0),'Invalid or non-competed score')
 # Rank can differ for the same routine in all-around and apparatus tables.
 perf_key=['athlete','Competition','Round','Apparatus','D_Score','E_Score','Score','Penalty']
 drop(w.duplicated(perf_key,keep='first'),'Repeated identical performance with different ranking')
 AUDIT['duplicate_performances_removed']=len(excluded[-1])
 natural=['athlete','Competition','Round','Apparatus']
 conflicts=w.duplicated(natural,keep=False)
 drop(conflicts,'Conflicting performances under same athlete/event/round/apparatus key')
 AUDIT['conflicting_rows_removed']=len(excluded[-1])
 arithmetic=(w.D_Score+w.E_Score-w.Penalty.fillna(0)-w.Score).abs()>.011
 drop(arithmetic,'Inconsistent D + E - penalty = total (tolerance 0.011)')
 AUDIT['arithmetic_rows_removed']=len(excluded[-1])
 AUDIT['women_clean_rows']=len(w);AUDIT['women_clean_athletes']=w.athlete.nunique();AUDIT['women_events']=w.Competition.nunique();AUDIT['women_countries']=w.Country.nunique()
 ex=pd.concat(excluded,ignore_index=True);ex.to_csv(ROOT/'data/processed/excluded_records.csv',index=False)
 # Report normalization collisions and possible unmatched variants; never fuzzy-merge.
 ids=w[['athlete','FirstName','LastName','Country']].drop_duplicates();ids.to_csv(ROOT/'data/processed/identity_registry.csv',index=False)
 csv(w.groupby(['Competition','start','end']).agg(routines=('row_id','size'),athletes=('athlete','nunique')).reset_index().sort_values('start'),'event_registry')
 w=w.sort_values(['start','Competition','athlete','Apparatus','Round','row_id']).reset_index(drop=True)
 w.to_csv(ROOT/'data/processed/clean_routines.csv',index=False)
 assert not w.duplicated(natural).any()
 return w

def build_features(w,cap=None):
 """The target competition is never part of any row's feature history."""
 rows=[]
 for event,target in w.groupby('Competition',sort=False):
  start=target.start.iloc[0];limit=min(start,cap) if cap is not None else start
  hist=w.loc[w.end.lt(limit)]
  groups={k:g for k,g in hist.groupby(['athlete','Apparatus'],sort=False)}
  for _,r in target.iterrows():
   f={k:r[k] for k in ['row_id','athlete','Competition','Apparatus','Round','start','end','E_Score']}
   g=groups.get((r.athlete,r.Apparatus))
   f.update({c:np.nan for c in FULL});f.update(n_prior=0,n_events=0,max_history_end=pd.NaT)
   if g is not None:
    ev=g.groupby(['Competition','start','end']).agg(e=('E_Score','mean'),d=('D_Score','mean')).reset_index().sort_values(['end','start','Competition'])
    f.update(hist_mean_e=g.E_Score.mean(),hist_sd_e=g.E_Score.std(ddof=1),hist_mean_d=g.D_Score.mean(),
             last_e=ev.e.iloc[-1],recent3_e=ev.e.tail(3).mean(),last_d=ev.d.iloc[-1],
             n_prior=len(g),n_events=len(ev),days_since=(start-ev.end.iloc[-1]).days,max_history_end=g.end.max())
   rows.append(f)
 result=pd.DataFrame(rows).sort_values('row_id').reset_index(drop=True)
 assert result.loc[result.n_prior.gt(0),'max_history_end'].lt(result.loc[result.n_prior.gt(0),'start']).all()
 if cap is not None:
  assert result.loc[result.n_prior.gt(0),'max_history_end'].lt(cap).all()
 return result

def pipe(kind,features,params):
 transformers=[('apparatus',OneHotEncoder(handle_unknown='ignore',sparse_output=False),['Apparatus'])]
 if features:
  transformers.append(('history',Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),('scale',StandardScaler())]),features))
 pre=ColumnTransformer(transformers,remainder='drop')
 if kind=='Elastic net': model=ElasticNet(max_iter=30000,tol=1e-7,selection='cyclic',**params)
 elif kind=='Random forest': model=RandomForestRegressor(n_estimators=250,n_jobs=1,random_state=SEED,**params)
 elif kind=='Gradient boosting': model=GradientBoostingRegressor(random_state=SEED,loss='squared_error',**params)
 else: raise ValueError(kind)
 return Pipeline([('preprocess',pre),('model',model)])

def grids(kind):
 if kind=='Elastic net': return list(ParameterGrid({'alpha':[.001,.01,.1], 'l1_ratio':[.1,.5,.9]}))
 if kind=='Random forest':return list(ParameterGrid({'min_samples_leaf':[5,20], 'max_depth':[4,None], 'max_features':[.7,1.]}))
 if kind=='Gradient boosting':return list(ParameterGrid({'n_estimators':[100,250],'learning_rate':[.03,.08],'max_depth':[1,2],'min_samples_leaf':[15]}))
 raise ValueError(kind)

def metrics(y,p):
 return {'mae':mean_absolute_error(y,p),'rmse':np.sqrt(mean_squared_error(y,p)),'bias':float(np.mean(p-y))}

def shift_summary(oof,test):
 z=oof.loc[oof.model.eq('Elastic net')].copy();rows=[]
 for fold,g in z.groupby('fold'):
  rows.append({'period':f'Validation fold {fold}','n':len(g),'target_mean':g.E_Score.mean(),'target_sd':g.E_Score.std(),'fraction_E_below_6':g.E_Score.lt(6).mean(),**metrics(g.E_Score.to_numpy(),g.prediction.to_numpy())})
 g=test
 rows.append({'period':'Final test','n':len(g),'target_mean':g.E_Score.mean(),'target_sd':g.E_Score.std(),'fraction_E_below_6':g.E_Score.lt(6).mean(),**metrics(g.E_Score.to_numpy(),g['Elastic net'].to_numpy())})
 csv(pd.DataFrame(rows),'validation_test_shift')

def baseline_predict(kind,train,test,k=0):
 means=train.groupby('Apparatus').E_Score.mean();pop=test.Apparatus.map(means).to_numpy(float)
 if kind=='Apparatus mean': return pop
 h=test.hist_mean_e.to_numpy(float)
 if kind=='Historical mean':return np.where(np.isfinite(h),h,pop)
 if kind=='Last event':return test.last_e.fillna(pd.Series(pop,index=test.index)).to_numpy(float)
 if kind=='Pooled history':
  n=test.n_prior.to_numpy(float);return (n*np.nan_to_num(h)+k*pop)/(n+k)
 raise ValueError(kind)

def make_folds(d):
 folds=[]
 for a,b in FOLDS:
  a,b=pd.Timestamp(a),pd.Timestamp(b)
  tr=d.loc[d.end.lt(a) & d.n_prior.gt(0)]
  va=d.loc[d.start.ge(a)&d.start.lt(b)&d.n_prior.gt(0)]
  assert len(tr)>100 and len(va)>50 and tr.end.max()<va.start.min()
  folds.append((tr,va))
 return folds

def tune(kind,features,folds,label):
 records=[]
 options=grids(kind) if kind!='Pooled history' else [{'k':k} for k in [1,3,5,10,20]]
 best_score=float('inf');best=None;best_oof=None
 for params in options:
  vals=[];truth=[];preds=[];oof=[]
  for i,(tr,va) in enumerate(folds,1):
   if kind=='Pooled history':p=baseline_predict(kind,tr,va,**params)
   else:
    m=pipe(kind,features,params);m.fit(tr,tr.E_Score);p=m.predict(va)
   z=metrics(va.E_Score.to_numpy(),p)
   records.append({'feature_set':label,'model':kind,'params':json.dumps(params,sort_keys=True),'fold':i,'n_train':len(tr),'n_val':len(va),**z})
   truth.extend(va.E_Score);preds.extend(p)
   tmp=va[['row_id','athlete','Competition','Apparatus','E_Score']].copy();tmp['prediction']=p;tmp['fold']=i;oof.append(tmp)
  score=metrics(np.array(truth),np.array(preds))['rmse']
  if score<best_score:
   best_score=score;best=params;best_oof=pd.concat(oof,ignore_index=True)
 return best,best_score,pd.DataFrame(records),best_oof

def cluster_bootstrap(test,pred,ref=None,cluster='athlete',reps=2000):
 """Resample complete athlete clusters, using paired errors across models."""
 y=test.E_Score.to_numpy();p=np.asarray(pred);g=test[cluster].to_numpy();groups=np.unique(g)
 se=(p-y)**2;ae=np.abs(p-y)
 arr=[]
 for c in groups:
  m=g==c
  row=[m.sum(),ae[m].sum(),se[m].sum()]
  if ref is not None:row += [np.abs(np.asarray(ref)[m]-y[m]).sum(),((np.asarray(ref)[m]-y[m])**2).sum()]
  arr.append(row)
 arr=np.asarray(arr);rng=np.random.default_rng(SEED)
 # Aggregated errors make each bootstrap equivalent to concatenating sampled clusters.
 ix=rng.integers(0,len(groups),size=(reps,len(groups)));s=arr[ix].sum(axis=1)
 mae=s[:,1]/s[:,0];rmse=np.sqrt(s[:,2]/s[:,0]);out={}
 for name,v in [('mae',mae),('rmse',rmse)]:out.update({f'{name}_lo':np.quantile(v,.025),f'{name}_hi':np.quantile(v,.975)})
 if ref is not None:
  for name,v in [('delta_mae',mae-s[:,3]/s[:,0]),('delta_rmse',rmse-np.sqrt(s[:,4]/s[:,0]))]:
   out.update({f'{name}_lo':np.quantile(v,.025),f'{name}_hi':np.quantile(v,.975)})
 return out

def interval_score(y,lo,hi,alpha=.2):
 return hi-lo+2/alpha*(lo-y)*(y<lo)+2/alpha*(y-hi)*(y>hi)

def figure_setup():
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'axes.labelsize':10,'legend.fontsize':9,
 'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.16,'figure.dpi':140,'savefig.dpi':300,
 'pdf.fonttype':42,'ps.fonttype':42})

def figsave(fig,name):
 fig.savefig(ROOT/'figures'/f'{name}.png',bbox_inches='tight',dpi=300)
 fig.savefig(ROOT/'figures'/f'{name}.pdf',bbox_inches='tight')
 plt.close(fig)

def run():
 t0=time.time()
 for d in ['tables','figures','artifacts','data/processed','reports','documentation']:(ROOT/d).mkdir(parents=True,exist_ok=True)
 figure_setup()
 print('Cleaning data and constructing strict event histories',flush=True)
 w=clean_data();d=build_features(w);frozen=build_features(w,cap=TEST_START)
 d.to_csv(ROOT/'data/processed/model_matrix.csv',index=False)
 tr=d.loc[d.end.lt(TEST_START)&d.n_prior.gt(0)].copy()
 te=d.loc[d.start.ge(TEST_START)&d.n_prior.gt(0)].copy()
 cold=d.loc[d.start.ge(TEST_START)&d.n_prior.eq(0)].copy()
 fr=frozen.set_index('row_id').loc[te.row_id].reset_index()
 assert tr.end.max()<te.start.min() and not set(tr.Competition)&set(te.Competition)
 folds=make_folds(d)
 csv(pd.DataFrame([{'fold':i+1,'train_n':len(a),'val_n':len(b),'train_end':a.end.max(),'val_start':b.start.min(),'val_end':b.end.max(),'train_events':a.Competition.nunique(),'val_events':b.Competition.nunique()} for i,(a,b) in enumerate(folds)]),'cv_design')
 csv(pd.DataFrame([{'period':n,'routines':len(z),'athletes':z.athlete.nunique(),'events':z.Competition.nunique(),'prior_events_median':z.n_events.median(),'E_mean':z.E_Score.mean(),'E_sd':z.E_Score.std()} for n,z in [('Train',tr),('Test: prior history',te),('Test: no history',cold)]]),'cohort_summary')
 csv(w.groupby('Apparatus').agg(routines=('row_id','size'),athletes=('athlete','nunique'),mean=('E_Score','mean'),sd=('E_Score','std')).reset_index(),'apparatus_data_summary')
 selected={};cv_records=[];predictions={};cv_summary=[];models={};oof_records=[];ablation_rows=[]
 for name in MODEL_NAMES:
  print('Model:',name,flush=True)
  if name in ['Apparatus mean','Historical mean','Last event']:
   vp=[];vy=[]
   for trf,vaf in folds:
    p=baseline_predict(name,trf,vaf);vp.extend(p);vy.extend(vaf.E_Score)
   cvm=metrics(np.asarray(vy),np.asarray(vp));params={}
   predictions[name]=baseline_predict(name,tr,te)
  else:
   params,score,records,oof=tune(name,FULL,folds,'All history');cv_records.append(records)
   selected[name]=params;cv_summary.append({'model':name,'cv_rmse':score,'cv_mae':mean_absolute_error(oof.E_Score,oof.prediction)})
   oof['model']=name;oof_records.append(oof)
   if name=='Pooled history':predictions[name]=baseline_predict(name,tr,te,**params)
   else:
    m=pipe(name,FULL,params);m.fit(tr,tr.E_Score);predictions[name]=m.predict(te);models[name]=m
   continue
  cv_summary.append({'model':name,'cv_rmse':cvm['rmse'],'cv_mae':cvm['mae']})
 cvsum=pd.DataFrame(cv_summary);csv(cvsum,'cv_selected_models')
 # Freeze the winning learned model based on validation, before computing test metrics.
 learned=cvsum[cvsum.model.isin(['Elastic net','Random forest','Gradient boosting'])]
 winner=learned.sort_values(['cv_rmse','model']).model.iloc[0]
 all_winner=cvsum.sort_values(['cv_rmse','model']).model.iloc[0]
 save_json({'selected_hyperparameters':selected,'selected_learned_model':winner,'selected_overall_model':all_winner,'selection_metric':'pooled forward-validation RMSE','test_not_used_for_selection':True},ROOT/'artifacts/frozen_selection.json')
 print('Selected learned model:',winner,'; overall:',all_winner,flush=True)
 for kind in ['Elastic net','Random forest','Gradient boosting']:
  for label,features in FEATURE_SETS.items():
   print('Ablation:',kind,label,flush=True)
   if label=='All history':
    params=selected[kind];m=models[kind];cvr=float(learned.set_index('model').loc[kind,'cv_rmse'])
   else:
    params,cvr,records,oof=tune(kind,features,folds,label);cv_records.append(records)
    m=pipe(kind,features,params);m.fit(tr,tr.E_Score)
   p=m.predict(te);ci=cluster_bootstrap(te,p,predictions[kind],reps=2000)
   ablation_rows.append({'model':kind,'feature_set':label,'cv_rmse':cvr,'params':json.dumps(params,sort_keys=True),**metrics(te.E_Score.to_numpy(),p),**ci})
 csv(pd.DataFrame(ablation_rows),'feature_ablations')
 cvgrid=pd.concat(cv_records,ignore_index=True);csv(cvgrid,'cv_all_candidates')
 pd.concat(oof_records,ignore_index=True).to_csv(ROOT/'artifacts/selected_oof_predictions.csv',index=False)
 results=[]
 for name,p in predictions.items():
  r={'model':name,**metrics(te.E_Score.to_numpy(),p),**cluster_bootstrap(te,p,predictions['Historical mean'])}
  r['delta_mae']=r['mae']-mean_absolute_error(te.E_Score,predictions['Historical mean'])
  r['delta_rmse']=r['rmse']-np.sqrt(mean_squared_error(te.E_Score,predictions['Historical mean']))
  results.append(r)
 result=pd.DataFrame(results);csv(result,'test_model_comparison')
 pairs=[]
 for name,reference in [('Elastic net','Pooled history'),('Random forest','Elastic net'),('Gradient boosting','Elastic net')]:
  a=metrics(te.E_Score.to_numpy(),predictions[name]);b=metrics(te.E_Score.to_numpy(),predictions[reference])
  pairs.append({'model':name,'reference':reference,'delta_mae':a['mae']-b['mae'],'delta_rmse':a['rmse']-b['rmse'],**cluster_bootstrap(te,predictions[name],predictions[reference])})
 csv(pd.DataFrame(pairs),'paired_model_differences')
 pred=te.copy()
 for name,p in predictions.items():pred[name]=p
 pred.to_csv(ROOT/'artifacts/test_predictions.csv',index=False)
 shift_summary(pd.concat(oof_records,ignore_index=True),pred)
 sub=[]
 for column in ['Apparatus','Competition']:
  for val,g in te.groupby(column):
   for name,p in predictions.items():
    ix=te.index.get_indexer(g.index)
    sub.append({'grouping':column,'group':val,'model':name,'n':len(g),'athletes':g.athlete.nunique(),**metrics(g.E_Score.to_numpy(),p[ix])})
 bins=pd.cut(te.n_events,[0,1,3,6,np.inf],labels=['1','2–3','4–6','7+'])
 for val in bins.cat.categories:
  ix=np.flatnonzero(bins.eq(val).to_numpy());g=te.iloc[ix]
  if len(g):
   for name,p in predictions.items():sub.append({'grouping':'prior_events','group':val,'model':name,'n':len(g),'athletes':g.athlete.nunique(),**metrics(g.E_Score.to_numpy(),p[ix])})
 sub=pd.DataFrame(sub);csv(sub,'subgroup_performance')
 # Frozen histories, repeated-history cohort, event omission, and equal cluster weights.
 sens=[]
 for name in MODEL_NAMES:
  p=predictions[name]
  fp=baseline_predict(name,tr,fr,**selected.get(name,{})) if name not in models else models[name].predict(fr)
  sens.append({'analysis':'History frozen at Sep 1','model':name,'n':len(te),**metrics(te.E_Score.to_numpy(),fp)})
  ix=np.flatnonzero(te.n_events.ge(2).to_numpy());sens.append({'analysis':'At least 2 prior events','model':name,'n':len(ix),**metrics(te.E_Score.iloc[ix].to_numpy(),p[ix])})
  e=pd.DataFrame({'athlete':te.athlete.to_numpy(),'Competition':te.Competition.to_numpy(),'ae':abs(p-te.E_Score.to_numpy()),'se':(p-te.E_Score.to_numpy())**2})
  for unit in ['athlete','Competition']:
   g=e.groupby(unit)[['ae','se']].mean();sens.append({'analysis':f'Equal weight per {unit}','model':name,'n':len(g),'mae':g.ae.mean(),'rmse':np.sqrt(g.se.mean()),'bias':None})
  for event in sorted(te.Competition.unique()):
   ix=np.flatnonzero(te.Competition.ne(event).to_numpy());sens.append({'analysis':f'Omit {event}','model':name,'n':len(ix),**metrics(te.E_Score.iloc[ix].to_numpy(),p[ix])})
 csv(pd.DataFrame(sens),'sensitivity_analyses')
 crows=[];cp=cold.copy()
 for name in MODEL_NAMES:
  p=baseline_predict(name,tr,cold,**selected.get(name,{})) if name not in models else models[name].predict(cold)
  cp[name]=p;crows.append({'model':name,'n':len(cold),**metrics(cold.E_Score.to_numpy(),p)})
 csv(pd.DataFrame(crows),'cold_start_performance');cp.to_csv(ROOT/'artifacts/cold_start_predictions.csv',index=False)
 # Interpretable standardized coefficients; categories stay 0/1.
 en=models['Elastic net'];feature_names=en['preprocess'].get_feature_names_out();coef=en['model'].coef_
 csv(pd.DataFrame({'feature':feature_names,'coefficient':coef}).assign(abs_coefficient=np.abs(coef)).sort_values('abs_coefficient',ascending=False),'elastic_net_coefficients')
 # Permute blocks within apparatus, preserving the apparatus distribution. This is
 # a descriptive perturbation, not a formal sampling confidence interval.
 m=models[winner];base_rmse=np.sqrt(mean_squared_error(te.E_Score,m.predict(te)));rng=np.random.default_rng(SEED)
 imp=[]
 for group,cols in FEATURE_GROUPS.items():
  for repeat in range(30):
   x=te.copy()
   for a,g in te.groupby('Apparatus'):
    shuffled=rng.permutation(g.index)
    x.loc[g.index,cols]=te.loc[shuffled,cols].to_numpy()
   imp.append({'group':group,'repeat':repeat,'delta_rmse':np.sqrt(mean_squared_error(te.E_Score,m.predict(x)))-base_rmse})
 csv(pd.DataFrame(imp),'grouped_permutation_importance')
 # Optional distributional extension. Fixed shallow quantile trees, no test tuning.
 ir=[];ip=te[['row_id','athlete','Competition','Apparatus','E_Score']].copy();qs={}
 for q in [.1,.5,.9]:
  qm=pipe('Gradient boosting',FULL,{'n_estimators':150,'learning_rate':.03,'max_depth':2,'min_samples_leaf':20})
  qm.set_params(model__loss='quantile',model__alpha=q);qm.fit(tr,tr.E_Score);qs[q]=qm.predict(te)
  joblib.dump(qm,ROOT/'artifacts'/f'quantile_{q:.1f}.joblib')
 cross=int((qs[.1]>qs[.9]).sum());lo=np.minimum(qs[.1],qs[.9]);hi=np.maximum(qs[.1],qs[.9]);y=te.E_Score.to_numpy()
 ip['lower_10']=lo;ip['median']=qs[.5];ip['upper_90']=hi;ip.to_csv(ROOT/'artifacts/test_prediction_intervals.csv',index=False)
 for a,ix in [('Overall',np.arange(len(te)))]+[(a,np.flatnonzero(te.Apparatus.eq(a).to_numpy())) for a in APP]:
  ir.append({'apparatus':a,'n':len(ix),'coverage':np.mean((y[ix]>=lo[ix])&(y[ix]<=hi[ix])),'mean_width':np.mean(hi[ix]-lo[ix]),'interval_score':np.mean(interval_score(y[ix],lo[ix],hi[ix])),'median_mae':mean_absolute_error(y[ix],qs[.5][ix])})
 csv(pd.DataFrame(ir),'prediction_interval_evaluation')
 iq=tr.groupby('Apparatus').E_Score.quantile([.1,.9]).unstack()
 blo=te.Apparatus.map(iq[.1]).to_numpy();bhi=te.Apparatus.map(iq[.9]).to_numpy()
 csv(pd.DataFrame([{'method':name,'coverage':np.mean((y>=l)&(y<=h)),'mean_width':np.mean(h-l),'interval_score':np.mean(interval_score(y,l,h)),'lower_miss_rate':np.mean(y<l),'upper_miss_rate':np.mean(y>h)} for name,l,h in [('Conditional quantile boosting',lo,hi),('Training apparatus quantiles',blo,bhi)]]),'interval_baseline_comparison')
 for name,m in models.items():joblib.dump(m,ROOT/'artifacts'/f'{name.lower().replace(" ","_")}.joblib')
 AUDIT.update(test_start=str(TEST_START.date()),train_n=len(tr),test_n=len(te),cold_test_n=len(cold),test_athletes=te.athlete.nunique(),test_events=te.Competition.nunique(),quantile_crossings=cross,
              feature_count=len(FULL)+len(APP),selected_learned_model=winner,selected_overall_model=all_winner,run_seconds=time.time()-t0)
 save_json(AUDIT,ROOT/'artifacts/data_audit.json')
 save_json({'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,'scikit-learn':sklearn.__version__,'matplotlib':matplotlib.__version__,'seed':SEED},ROOT/'artifacts/environment.json')
 make_figures(w,d,te,result,sub,predictions,pd.DataFrame(ablation_rows),pd.DataFrame(ir),lo,hi,qs[.5])
 print(result[['model','mae','rmse','delta_rmse','delta_rmse_lo','delta_rmse_hi']].to_string(index=False),flush=True)
 print('Complete. Seconds:',round(time.time()-t0,1),flush=True)

def make_figures(w,d,te,result,sub,predictions,abl,ints,lo,hi,median):
 fig,ax=plt.subplots(1,2,figsize=(9,3.1),gridspec_kw={'width_ratios':[1.2,1]})
 vals=[w.loc[w.Apparatus.eq(a),'E_Score'] for a in APP]
 parts=ax[0].boxplot(vals,tick_labels=APP,patch_artist=True,showfliers=False,widths=.55)
 for patch,c in zip(parts['boxes'],COLORS):patch.set_facecolor(c);patch.set_alpha(.7)
 ax[0].set(xlabel='Apparatus',ylabel='Execution score (points)',title='A  Different scoring distributions')
 counts=d.groupby('Competition').agg(start=('start','first'),n=('row_id','size'),eligible=('n_prior',lambda x:(x>0).sum())).sort_values('start')
 ax[1].scatter(counts.start,counts.eligible,s=32,color=COLORS[0],label='Routines with history')
 ax[1].axvline(TEST_START,color=COLORS[1],ls='--',label='Test begins')
 ax[1].set(xlabel='Competition start',ylabel='Eligible routines',title='B  Chronological study design');ax[1].legend(frameon=False,fontsize=8);fig.autofmt_xdate();fig.tight_layout();figsave(fig,'01_data_and_design')
 fig,ax=plt.subplots(figsize=(7.4,3.6));r=result.iloc[::-1];yy=np.arange(len(r))
 for offset,metric,c,label in [(-.13,'mae',COLORS[1],'MAE'),(.13,'rmse',COLORS[0],'RMSE')]:
  ax.errorbar(r[metric],yy+offset,xerr=np.vstack([r[metric]-r[metric+'_lo'],r[metric+'_hi']-r[metric]]),fmt='o',markersize=4,color=c,capsize=2,label=label)
 ax.set(yticks=yy,yticklabels=r.model,xlabel='Error (execution-score points)',title='Final test errors with athlete-cluster 95% bootstrap intervals');ax.legend(frameon=False,loc='lower right');fig.tight_layout();figsave(fig,'02_model_comparison')
 fig,ax=plt.subplots(1,2,figsize=(9,3.1));winner=AUDIT['selected_learned_model']
 for name,c,marker in [('Historical mean',COLORS[1],'s'),(winner,COLORS[0],'o')]:
  z=sub[(sub.grouping=='Apparatus')&sub.model.eq(name)].set_index('group').loc[APP]
  ax[0].plot(APP,z.rmse,marker=marker,color=c,label=name)
  z=sub[(sub.grouping=='prior_events')&sub.model.eq(name)].set_index('group').reindex(['1','2–3','4–6','7+'])
  ax[1].plot(z.index,z.rmse,marker=marker,color=c,label=name)
 ax[0].set(xlabel='Apparatus',ylabel='RMSE (points)',title='A  Apparatus differences');ax[1].set(xlabel='Prior recorded competitions',ylabel='RMSE (points)',title='B  History availability');ax[0].legend(frameon=False,fontsize=8);fig.tight_layout();figsave(fig,'03_apparatus_and_history')
 fig,ax=plt.subplots(1,2,figsize=(9,3.2));labels=list(FEATURE_SETS)
 for name,c,marker in [('Elastic net',COLORS[0],'o'),('Random forest',COLORS[2],'^'),('Gradient boosting',COLORS[1],'s')]:
  z=abl[abl.model.eq(name)].set_index('feature_set').loc[labels]
  ax[0].plot(range(4),z.rmse,color=c,marker=marker,label=name)
 ax[0].set(xticks=range(4),xticklabels=['Apparatus','Recent','Long-run','All'],ylabel='Test RMSE (points)',xlabel='Feature set',title='A  Feature ablations');ax[0].legend(frameon=False,fontsize=7)
 z=pd.read_csv(ROOT/'tables/elastic_net_coefficients.csv');z=z[~z.feature.str.startswith('apparatus')].head(9).iloc[::-1]
 labels={'hist_mean_e':'Historical mean E','hist_mean_d':'Historical mean D','recent3_e':'Recent 3-event E','last_e':'Last-event E','days_since':'Days since last event','last_d':'Last-event D','hist_sd_e':'Historical SD(E)','n_prior':'Prior routines','n_events':'Prior events'}
 names=z.feature.str.replace('history__','',regex=False).map(labels)
 ax[1].barh(names,z.coefficient,color=[COLORS[1] if b<0 else COLORS[0] for b in z.coefficient]);ax[1].axvline(0,color='#666',lw=.7);ax[1].set(xlabel='Coefficient per training SD (E points)',title='B  Elastic-net history coefficients');fig.tight_layout();figsave(fig,'04_ablation_and_coefficients')
 p=predictions[winner];res=te.E_Score.to_numpy()-p
 fig,ax=plt.subplots(1,2,figsize=(9,3.1));ax[0].scatter(p,res,s=9,alpha=.22,color=COLORS[0]);ax[0].axhline(0,color=COLORS[1],ls='--');ax[0].set(xlabel='Predicted execution score (points)',ylabel='Observed − predicted (points)',title='A  Residuals: lower-score tail remains')
 err=[]
 for event,g in te.groupby('Competition'):
  ix=te.index.get_indexer(g.index);err.append((event,mean_squared_error(g.E_Score,p[ix])**.5,len(g)))
 short=[]
 for event,rmse,n in err:
  short.append('Worlds' if 'World Championships' in event else ('Asian Games' if 'Asian' in event else 'Pan Am Games'))
 ax[1].bar(short,[e[1] for e in err],color=COLORS[0]);ax[1].set(ylabel='RMSE (points)',xlabel='Held-out competition',title='B  Only three test competitions')
 for i,e in enumerate(err):ax[1].text(i,e[1]+.015,f'n = {e[2]}',ha='center',fontsize=8)
 fig.tight_layout();figsave(fig,'05_residuals_and_competitions')
 fig,ax=plt.subplots(1,2,figsize=(9,3.1));z=ints[ints.apparatus.ne('Overall')];ax[0].bar(z.apparatus,z.coverage,color=COLORS[:4]);ax[0].axhline(.8,color=COLORS[1],ls='--',label='Nominal 80%');ax[0].set(ylim=(0,1),xlabel='Apparatus',ylabel='Observed coverage',title='A  Exploratory 80% intervals');ax[0].legend(frameon=False,fontsize=8)
 # Deterministic rank-spaced subset; no favorable outcome selection.
 order=np.argsort(median,kind='stable');ix=order[np.linspace(0,len(order)-1,70).astype(int)];xx=np.arange(len(ix))
 ax[1].vlines(xx,lo[ix],hi[ix],color=COLORS[0],alpha=.4,lw=1);ax[1].scatter(xx,te.E_Score.to_numpy()[ix],s=8,color=COLORS[1],label='Observed');ax[1].set(xlabel='70 routines ordered by predicted median',ylabel='Execution score (points)',title='B  Wide ranges reflect routine variation');ax[1].legend(frameon=False,fontsize=8);fig.tight_layout();figsave(fig,'06_prediction_intervals')

if __name__=='__main__':run()
