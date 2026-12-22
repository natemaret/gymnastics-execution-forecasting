#!/usr/bin/env python3
"""Build the eight-slide visual research presentation from verified saved outputs.

Canonical text and speaker script: presentation/slides_source.json.
Layout/figures: this script. PDF charts retain vector text and marks; PowerPoint
keeps slide text, diagrams, and notes editable, with high-resolution chart images.
No models are refitted, and no audio/video is generated.
"""
from __future__ import annotations
from pathlib import Path
import os,sys,json,math,re,html,argparse
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'.deps').exists():sys.path.append(str(ROOT/'.deps'))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.cache/matplotlib'))
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import pymupdf
from PIL import Image as PILImage,ImageDraw
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT,TA_CENTER,TA_RIGHT
OUT=ROOT/'presentation';FIG=OUT/'figures';W,H=960,540
INK='#1e3037';TEAL='#246b6b';GOLD='#bd8936';TEST='#5263a6';GREY='#849398';LIGHT='#e9eeef';MUTED='#5a6b71';RUST='#b56346';WHITE='#ffffff'
APP=['BB','FX','UB','VT'];APP_NAMES={'BB':'Beam','FX':'Floor','UB':'Uneven bars','VT':'First vault'}
APP_COLORS={'BB':TEAL,'FX':'#8d7459','UB':'#667aa2','VT':'#889c8c'}
FIG_META={};PLOT_TEXT=[]

def read(name):return pd.read_csv(ROOT/'tables'/f'{name}.csv')
def dump(p,obj):Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str)+'\n')
def load_data():
 d={n:read(n) for n in ['test_model_comparison','feature_ablations','subgroup_performance','cold_start_performance','prediction_interval_evaluation','apparatus_data_summary','cv_design','paired_model_differences']}
 d['clean']=pd.read_csv(ROOT/'data/processed/clean_routines.csv',parse_dates=['start','end'])
 d['test']=pd.read_csv(ROOT/'artifacts/test_predictions.csv',parse_dates=['start','end'])
 d['intervals']=pd.read_csv(ROOT/'artifacts/test_prediction_intervals.csv')
 d['audit']=json.loads((ROOT/'artifacts/data_audit.json').read_text());d['selection']=json.loads((ROOT/'artifacts/frozen_selection.json').read_text())
 r=d['test_model_comparison'].set_index('model');t=d['test'];q=d['intervals']
 for model in r.index:
  rmse=np.sqrt(np.mean((t[model]-t.E_Score)**2))
  assert np.isclose(rmse,r.loc[model,'rmse'],atol=1e-9),model
 assert d['selection']['selected_learned_model']=='Elastic net'
 assert len(t)==1094 and d['clean'].shape[0]==8392
 assert np.isclose(((q.E_Score>=q.lower_10)&(q.E_Score<=q.upper_90)).mean(),d['prediction_interval_evaluation'].iloc[0].coverage)
 d['gain']=100*(r.loc['Historical mean','rmse']-r.loc['Elastic net','rmse'])/r.loc['Historical mean','rmse']
 # Select the illustration using history length and forecasts, never forecast error.
 c=t[(t.Apparatus=='BB')&(t.Round=='qual')&(t.n_events>=4)]
 c=c[c.start.eq(c.start.min())]
 c=c.assign(distance=(c['Elastic net']-c['Elastic net'].median()).abs()).sort_values(['distance','row_id'])
 d['opening']=c.iloc[0]
 examples=[]
 for a in APP:
  g=q[q.Apparatus.eq(a)]
  rr=g.assign(distance=(g['median']-g['median'].median()).abs()).sort_values(['distance','row_id']).iloc[0]
  examples.append(rr.drop(labels=['distance']).to_dict())
 d['examples']=pd.DataFrame(examples)
 d['examples'].to_csv(FIG/'heldout_interval_examples.csv',index=False)
 dump(FIG/'data_provenance.json',{
  'inputs':['tables/test_model_comparison.csv','tables/feature_ablations.csv','tables/subgroup_performance.csv','tables/cold_start_performance.csv','artifacts/test_predictions.csv','artifacts/test_prediction_intervals.csv','data/processed/clean_routines.csv'],
  'opening_row_id':int(d['opening'].row_id),'opening_selection':'Earliest held-out event with beam qualification and >=4 prior events; forecast closest to the candidate-set median, then row ID. No outcome/error criterion.',
  'interval_example_selection':'Within each apparatus, forecast median closest to the apparatus median forecast, then row ID. No outcome/error criterion. Illustrations are not used to estimate coverage.',
  'metric_units':'execution-score points','bootstrap':'Existing 2,000 athlete-cluster percentile draws, conditional on fitted models and three test competitions',
  'model_selection':'Full-feature elastic net chosen on forward validation, not realized test ranking',
  'raw_source_sha256':d['audit']['source_sha256']})
 return d

def specs(d):
 return [
 {'layout':'opening','title':'Can past routines predict\nfuture execution scores?','duration':30,
  'narration':"I ask whether a gymnast's next execution score can be forecast from earlier competition results alone. Execution reflects how well a routine is performed, separately from its difficulty. My motivation comes from my experience as a Level Ten gymnast. This opening uses an actual held-out beam routine: earlier meet averages are observed, while the next meet receives a predictive range. The illustration introduces the task; the conclusions come from the full test set.",
  'method_notes':"The opening uses row 11757, a beam qualification routine at the Asian Games beginning September 24, 2023. Selection depends on recorded history and model forecasts, not the target outcome or forecast error. The plot displays the last four prior event means and the saved 10th, 50th, and 90th quantile-boosting forecasts. This is an illustrative conditional forecast, not an estimate of sample-wide predictive accuracy. Participation and qualification are not predicted; the target is the score of a routine that is observed."},
 {'layout':'audit','title':'An audited archive yields 8,392 routines','duration':36,
  'narration':"The UCSAS archive starts with nine thousand three hundred two women's records. Auditing removes seven hundred sixty second vaults, one hundred thirty-five duplicate performances, and fifteen conflicting or arithmetically inconsistent records. The result is eight thousand three hundred ninety-two routines, eight hundred seventy-two athlete identifiers, thirty-eight competitions, and four apparatuses. The chart shows the actual apparatus counts. I also correct Varna twenty twenty-two from March to May using the FIG schedule, because an incorrect date can put future scores into the past.",
  'method_notes':"The source CSV contains 24,434 routines across women and men; 9,302 is the women's subset, not the entire source archive. VT and VT1 identify the first vault; VT2 is excluded. Deduplication ignores rank but preserves rounds. Conflicting natural keys contribute ten exclusions, and score arithmetic contributes five. Identity normalization removes accents, punctuation, and case differences but does not use fuzzy matching. Missing or unrecorded history remains a limitation."},
 {'layout':'validation','title':'Only completed meets can inform a forecast','duration':45,
  'narration':"Three expanding chronological folds separate training from validation. The first validates early twenty twenty-three, the second April and May, and the third June through August. Hyperparameters minimize pooled validation root mean squared error. Imputation and scaling are fitted only within each training fold. Final fitting uses three thousand six hundred twenty-eight eligible routines; three later competitions provide one thousand ninety-four test routines. The bottom diagram shows the essential rule: an earlier meet must end before the target meet starts. Same-meet rounds are unavailable. Model weights stay fixed during testing, although histories can update after a completed test meet.",
  'method_notes':"Training is purged using event end dates. The validation windows are January–March, April–May, and June–August 2023. Their actual first routine dates differ from calendar-window starts. The September 1 boundary freezes fitted parameters, not all future history updates. Each target has its own information cutoff at its event start. Current execution, total, difficulty, rank, penalty, round, competition identity, country, and athlete identity are excluded as fitted predictors. Only historical difficulty is allowed. The primary cohort requires prior apparatus history; this differs from the complete 8,392-routine archive."},
 {'layout':'models','title':'History helps; model complexity adds less','duration':48,
  'narration':"The dot plot compares all seven methods on identical test routines. Lower error is better. Elastic net is highlighted because it was selected by chronological validation, before test scores were examined. Its test root mean squared error is zero point five five eight, compared with zero point six one eight for the athlete's historical apparatus mean: a nine point seven percent reduction. Pooled history is competitive. Random forest has slightly lower realized test error, but its paired difference from elastic net includes zero. The plotted intervals resample complete athlete clusters and condition on these three test competitions.",
  'method_notes':"The seven methods are apparatus mean, athlete historical mean, last-event mean, tuned pooled history, elastic net, random forest, and gradient boosting. Elastic-net alpha=0.01 and l1_ratio=0.9 were selected on validation. RF uses 250 depth-4 trees, leaf size 20, and all features. Boosting uses 100 depth-1 trees, learning rate 0.08, and leaf size 15. Pooled history uses k=3. The paired elastic-net minus historical-mean RMSE difference is -0.060 points, with conditional 95% athlete-cluster interval [-0.093,-0.031]. RF minus elastic net has interval [-0.016,0.003]. Marginal intervals on the plot are not a substitute for those paired comparisons."},
 {'layout':'features','title':'Long-run history carries most of the signal','duration':43,
  'narration':"The left panel compares separately tuned elastic-net feature sets on the same test routines. Long-run history alone reaches zero point five five seven root mean squared error, essentially the all-history model's zero point five five eight. Recent history alone reaches zero point five six three. Their visual closeness is intentional: the common scale avoids exaggerating tiny differences. The right panel uses the same error scale and shows larger descriptive differences by apparatus, with beam and bars harder to predict than first vault. These comparisons do not identify causal apparatus effects.",
  'method_notes':"Apparatus indicators are included in every ablation. Recent history comprises last-event E, last-three-event E, last-event D, and time since the previous event. Long-run history comprises prior mean/SD execution, mean difficulty, and prior routine/event counts. Feature groups share information because recent routines contribute to the long-run average. Each feature set has fresh forward-validation tuning. Ablations explain the existing models and do not change the prespecified primary model after test inspection. Apparatus differences also reflect athlete and event composition."},
 {'layout':'uncertainty','title':'Individual routines remain hard to pin down','duration':43,
  'narration':"These four ranges use actual saved held-out predictions, one illustrative routine per apparatus, chosen by forecast values rather than outcomes. A nominal eighty percent predictive interval describes a range for an individual future execution score. Across the full test, mean width is one point four three points and empirical coverage is eighty-four point two percent. The four examples do not estimate that coverage. Without recorded history, elastic-net root mean squared error rises to zero point nine zero four, worse than the population apparatus baseline. Only three test competitions are available, with Worlds contributing about two thirds of routines.",
  'method_notes':"Prediction ranges are the 10th and 90th quantile-boosting forecasts; the central mark is its predicted median, not the elastic-net conditional mean. Quantile models use 150 trees, depth 2, learning rate 0.03, and leaf size 20, fixed without test-guided calibration. Their overall mean width is 1.43155 and coverage 0.841865. The four plotted row IDs are recorded in figures/heldout_interval_examples.csv. A bars observation lies beyond its displayed upper endpoint; it was not selected because it missed. Cold-start results use 280 no-history routines, distinct from the 1,094 primary test routines. Coverage is empirical, not a guarantee under new competitions or seasons."},
 {'layout':'conclusions','title':'Useful signal comes with substantial uncertainty','duration':30,
  'narration':"Three findings carry forward. Athlete history contains predictive information. Regularization and simple pooling provide competitive forecasts, with only modest differences among model classes here. Individual outcomes remain uncertain, especially when earlier scores are unavailable. These are associations with published scores, not causal effects or a measure of judging correctness. The next step is to lock this forecasting procedure and test it on an independent future season with more meets and a dedicated cold-start rule.",
  'method_notes':"The nine point seven percent figure compares full-feature elastic net with the raw athlete historical mean, not every possible baseline. Pooled history is within 0.014 RMSE points of elastic net. The 1.43-point width is the average 80% prediction-interval width across all primary test routines. Event-level uncertainty is not captured by the athlete bootstrap; the final test contains only three meets and Worlds contributes 725 of 1,094 routines. Independent-season evaluation should preserve the information rules and avoid changing the procedure based on future outcomes."},
 {'layout':'references','title':'References and contributions','duration':25,
  'narration':"I developed the research question from my gymnastics background, selected the dataset, outlined the modeling comparisons, and directed the project. OpenAI Codex supported implementation, debugging, model execution, source checking, visualization, and drafting and revision of the report and presentation. These references place the work alongside existing biomechanics, forecasting, and statistical methods. Full citations, source code, predictions, and checks accompany the report.",
  'method_notes':"The complete report credits the author's project conception, proposed modeling plan, dataset choice, and overall direction, and accurately identifies AI assistance. Prior UCSAS mixed-effects and time-series projects establish that gymnastics forecasting itself is not new. The contribution is the combined event-separated evaluation, data audit, feature ablations, and cold-start assessment. Complete references, including DOI links and event-date sources, appear in the final report."},
 ]

def setup_plots():
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':18,'axes.labelsize':18,'axes.titlesize':20,'xtick.labelsize':17,'ytick.labelsize':18,'legend.fontsize':16,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'text.color':INK,'xtick.color':MUTED,'ytick.color':MUTED,'axes.edgecolor':'#bec9cc','figure.facecolor':WHITE,'axes.facecolor':WHITE,'pdf.fonttype':42,'ps.fonttype':42,'savefig.dpi':300})

def savefig(fig,name,sources):
 fig.savefig(FIG/f'{name}.png',dpi=300,facecolor=WHITE)
 fig.savefig(FIG/f'{name}.pdf',facecolor=WHITE)
 # Check actual rendered text boxes, including labels, rather than figure size alone.
 fig.canvas.draw();ren=fig.canvas.get_renderer();issues=[]
 for a in fig.findobj(match=matplotlib.text.Text):
  if not a.get_visible() or not a.get_text():continue
  bb=a.get_window_extent(ren)
  if bb.width and bb.height and (bb.x0 < -1 or bb.y0 < -1 or bb.x1>fig.bbox.width+1 or bb.y1>fig.bbox.height+1):issues.append(a.get_text())
  PLOT_TEXT.append({'figure':name,'text':a.get_text(),'font_points':a.get_fontsize(),'bounds_pixels':[round(x,2) for x in bb.bounds]})
 FIG_META[name]={'source_files':sources,'figure_inches':list(fig.get_size_inches()),'text_outside_canvas':issues}
 plt.close(fig)
 if issues:raise ValueError(f'Clipped text in {name}: {issues}')

def opening_figure(d):
 r=d['opening'];g=d['clean'];g=g[(g.athlete==r.athlete)&(g.Apparatus==r.Apparatus)&(g.end<r.start)]
 ev=g.groupby(['Competition','start','end'],as_index=False).E_Score.mean().sort_values(['end','start','Competition']).tail(4)
 ev.to_csv(FIG/'opening_history.csv',index=False);q=d['intervals'].set_index('row_id').loc[r.row_id]
 fig,ax=plt.subplots(figsize=(12,4.15));fig.subplots_adjust(left=.09,right=.97,bottom=.18,top=.88)
 x=np.arange(4);ax.plot(x,ev.E_Score,color=TEAL,lw=2.6,marker='o',markersize=10)
 ax.axvspan(3.55,4.55,color='#f0f2f8',zorder=0);ax.axvline(3.55,color=TEST,ls=(0,(3,4)),lw=1.5)
 ax.plot([3,4.1],[ev.E_Score.iloc[-1],q['median']],color=TEAL,lw=1.6,ls=(0,(3,4)))
 ax.vlines(4.1,q.lower_10,q.upper_90,color=TEST,lw=5,alpha=.85);ax.hlines([q.lower_10,q.upper_90],4.03,4.17,color=TEST,lw=2)
 ax.scatter([4.1],[q['median']],s=105,color=TEST,marker='D',zorder=4)
 labels=[pd.Timestamp(v).strftime('%d %b %y') for v in ev.end]+['Next meet']
 ax.set_xticks([0,1,2,3,4.1],labels);ax.set_xlim(-.25,4.6);ax.set_ylim(5.4,8.3);ax.set_yticks([6,7,8]);ax.set_ylabel('Execution score (points)')
 ax.spines['left'].set_visible(False);ax.grid(axis='y',alpha=.18);ax.tick_params(axis='both',length=0,pad=11)
 ax.text(.01,1.055,'Observed meet means',transform=ax.transAxes,color=TEAL,fontsize=19)
 ax.text(.75,1.055,'Pre-meet forecast',transform=ax.transAxes,color=TEST,fontsize=19)
 savefig(fig,'01_history_to_forecast',['data/processed/clean_routines.csv','artifacts/test_prediction_intervals.csv'])

def apparatus_counts_figure(d):
 z=d['apparatus_data_summary'].set_index('Apparatus').loc[APP]
 fig,ax=plt.subplots(figsize=(7.2,2.6));fig.subplots_adjust(left=.26,right=.96,bottom=.29,top=.98)
 yy=np.arange(4)[::-1];ax.barh(yy,z.routines,color=[APP_COLORS[a] for a in APP],height=.47)
 ax.set_yticks(yy,[APP_NAMES[a] for a in APP]);ax.set_xlim(0,2650);ax.set_xticks([0,1000,2000]);ax.set_xlabel('Audited routines',labelpad=3)
 for y,n in zip(yy,z.routines):ax.text(n+50,y,f'{int(n):,}',va='center',fontsize=18)
 ax.tick_params(length=0,pad=7);ax.spines[['left','bottom']].set_visible(False)
 savefig(fig,'02_apparatus_counts',['tables/apparatus_data_summary.csv'])

def model_figure(d):
 z=d['test_model_comparison'].set_index('model').loc[['Apparatus mean','Historical mean','Last event','Pooled history','Elastic net','Random forest','Gradient boosting']]
 fig,ax=plt.subplots(figsize=(12,5.25));fig.subplots_adjust(left=.27,right=.94,bottom=.16,top=.79)
 yy=np.arange(len(z))[::-1]
 for y,(name,r) in zip(yy,z.iterrows()):
  c=TEAL if name=='Elastic net' else GOLD if name=='Historical mean' else '#9ba7ad'
  if name=='Elastic net':ax.axhspan(y-.4,y+.4,color='#eef5f4',zorder=0)
  ax.errorbar(r.rmse,y,xerr=[[r.rmse-r.rmse_lo],[r.rmse_hi-r.rmse]],fmt='o',color=c,lw=2.2 if name=='Elastic net' else 1.5,markersize=10 if name=='Elastic net' else 7,capsize=3,zorder=3)
  ax.text(.843,y,f'{r.rmse:.3f}',va='center',ha='right',fontsize=19,fontweight='bold' if name=='Elastic net' else 'normal',color=c if name=='Elastic net' else INK)
 labels=[n+'  ← selected' if n=='Elastic net' else n for n in z.index]
 ax.set_yticks(yy,labels);ax.set_xlim(.46,.85);ax.set_ylim(-.65,6.65);ax.set_xticks([.5,.6,.7,.8]);ax.set_xlabel('Test RMSE (execution-score points)',labelpad=10)
 ax.grid(axis='x',alpha=.15);ax.tick_params(axis='y',length=0,pad=12);ax.spines[['left','bottom']].set_visible(False)
 fig.text(.27,.92,f'−{d["gain"]:.1f}%',fontsize=37,color=TEAL,fontweight='bold',va='center')
 fig.text(.46,.92,'RMSE vs historical mean',fontsize=19,va='center')
 savefig(fig,'04_all_model_rmse',['tables/test_model_comparison.csv'])

def feature_figure(d):
 z=d['feature_ablations'];z=z[z.model.eq('Elastic net')].set_index('feature_set').loc[['Long-run only','All history','Recent only']]
 s=d['subgroup_performance'];s=s[s.grouping.eq('Apparatus')&s.model.eq('Elastic net')].set_index('group').loc[APP]
 fig,(a,b)=plt.subplots(1,2,figsize=(12,5.25));fig.subplots_adjust(left=.20,right=.97,bottom=.19,top=.78,wspace=1.05)
 for ax,labels,values,ys in [(a,['Long-run only','All history','Recent only'],z.rmse,np.array([2.5,1.5,.5])),(b,[APP_NAMES[x] for x in APP],s.rmse,np.array([3,2,1,0]))]:
  ax.scatter(values,ys,s=100,color=TEAL,zorder=3)
  for y,v in zip(ys,values):ax.text(v+.045,y,f'{v:.3f}',va='center',fontsize=19)
  ax.set_yticks(ys,labels);ax.set(xlim=(0,.88),ylim=(-.5,3.5));ax.set_xticks([0,.4,.8]);ax.grid(axis='x',alpha=.18);ax.tick_params(length=0,pad=10);ax.spines[['left','bottom']].set_visible(False)
 fig.text(.02,.92,'A  Feature set',fontsize=22,fontweight='bold');fig.text(.55,.92,'B  Apparatus',fontsize=22,fontweight='bold')
 fig.text(.58,.025,'Test RMSE (execution-score points)',ha='center',fontsize=19)
 savefig(fig,'05_ablation_and_apparatus',['tables/feature_ablations.csv','tables/subgroup_performance.csv'])

def uncertainty_figure(d):
 fig=plt.figure(figsize=(12,5.25));a=fig.add_axes([.17,.34,.42,.43]);b=fig.add_axes([.76,.27,.21,.49]);z=d['examples'].set_index('Apparatus').loc[APP]
 yy=np.arange(4)[::-1]
 for y,(_,r) in zip(yy,z.iterrows()):
  a.hlines(y,r.lower_10,r.upper_90,color=TEAL,lw=7,alpha=.35)
  a.vlines([r.lower_10,r.upper_90],y-.10,y+.10,color=TEAL,lw=1.8)
  a.plot(r['median'],y,marker='|',markersize=19,color=TEAL,mew=2)
  a.scatter(r.E_Score,y,s=65,color=INK,zorder=4)
 a.set_yticks(yy,[APP_NAMES[x] for x in APP]);a.set(xlim=(5.2,9.7),ylim=(-.55,3.55));a.set_xticks([6,7,8,9]);a.set_xlabel('Execution score (points)',labelpad=9)
 a.tick_params(length=0,pad=10);a.spines[['left','bottom']].set_visible(False);a.grid(axis='x',alpha=.16)
 a.legend(handles=[Line2D([0],[0],color=TEAL,lw=5,alpha=.5,label='80% range'),Line2D([0],[0],color=TEAL,marker='|',markersize=15,mew=2,lw=0,label='Median'),Line2D([0],[0],color=INK,marker='o',lw=0,label='Observed')],loc='upper left',bbox_to_anchor=(-.27,1.36),ncol=3,frameon=False,handlelength=1.2,columnspacing=1.2,fontsize=15.5)
 c=d['cold_start_performance'].set_index('model');v=[c.loc['Apparatus mean','rmse'],c.loc['Elastic net','rmse']]
 b.bar([0,1],v,width=.58,color=['#b8c3c7',RUST]);b.set(ylim=(0,1.05),xticks=[0,1],xticklabels=['Population\nmean','Elastic\nnet'],yticks=[0,.5,1.]);b.set_ylabel('RMSE (points)',fontsize=17,labelpad=4);b.tick_params(length=0,pad=8,labelsize=16);b.grid(axis='y',alpha=.15);b.spines[['left','bottom']].set_visible(False)
 for i,val in enumerate(v):b.text(i,val+.035,f'{val:.3f}',ha='center',fontsize=19)
 fig.text(.015,.96,'Actual held-out ranges',fontsize=22,fontweight='bold',va='top');fig.text(.72,.96,'No prior history',fontsize=22,fontweight='bold',va='top')
 overall=d['prediction_interval_evaluation'].iloc[0]
 fig.text(.13,.10,f'{overall.mean_width:.2f}',fontsize=32,fontweight='bold',color=TEAL);fig.text(.13,.025,'points mean width',fontsize=17)
 fig.text(.44,.10,f'{100*overall.coverage:.1f}%',fontsize=30,fontweight='bold',color=TEAL);fig.text(.44,.025,'coverage; nominal 80%',fontsize=16)
 fig.text(.775,.05,'280 cold-start routines',fontsize=16,ha='center')
 savefig(fig,'06_intervals_and_cold_starts',['artifacts/test_prediction_intervals.csv','tables/prediction_interval_evaluation.csv','tables/cold_start_performance.csv'])

class Scene:
 def __init__(self,title,index):
  self.elements=[];self.index=index;self.visual_region=[48,103,864,390] if index!=0 else [48,172,864,305]
  self.text(title,48,31,864,98 if index==0 else 55,35 if index==0 else 30,bold=True,role='title')
  self.line(48,505,912,505,color='#d5dfe1',width=.6)
  self.text('Nathaniel Maretzki · STAT GU 4241',48,515,700,16,10.5,color=MUTED,role='footer')
  self.text(f'{index+1:02d} / 08',844,514,68,20,12,align='right',color=MUTED,role='footer')
 def text(self,value,x,y,w,h,size=18,color=INK,bold=False,align='left',role='label',href=None):
  self.elements.append(dict(type='text',text=str(value),x=x,y=y,w=w,h=h,size=size,color=color,bold=bold,align=align,role=role,href=href))
 def line(self,x1,y1,x2,y2,color=INK,width=1.4,dash=False):self.elements.append(dict(type='line',x1=x1,y1=y1,x2=x2,y2=y2,color=color,width=width,dash=dash))
 def rect(self,x,y,w,h,color):self.elements.append(dict(type='rect',x=x,y=y,w=w,h=h,color=color))
 def circle(self,x,y,r,color):self.elements.append(dict(type='circle',x=x,y=y,r=r,color=color))
 def arrow(self,x1,y1,x2,y2,color=INK,width=1.8):
  self.line(x1,y1,x2,y2,color,width)
  a=math.atan2(y2-y1,x2-x1);length=8;half=3.8
  pts=[[x2,y2],[x2-length*math.cos(a)+half*math.sin(a),y2-length*math.sin(a)-half*math.cos(a)],[x2-length*math.cos(a)-half*math.sin(a),y2-length*math.sin(a)+half*math.cos(a)]]
  self.elements.append(dict(type='polygon',points=pts,color=color))
 def figure(self,name,x=48,y=103,w=864,h=378):self.elements.append(dict(type='figure',name=name,x=x,y=y,w=w,h=h))


def build_scene(spec,index,d):
 s=Scene(spec['title'],index);kind=spec['layout']
 if kind=='opening':
  s.text("Elite women's artistic gymnastics · 2022–2023",49,131,850,25,17,color=MUTED,role='prose')
  s.figure('01_history_to_forecast',48,174,864,299)
  s.text('Illustration: beam · last four recorded meet means',48,481,864,21,13,color=MUTED,role='caption')
 elif kind=='audit':
  audit=d['audit']
  s.text("Women's records",48,115,210,26,18,role='label');s.text(f'{audit["women_raw_rows"]:,}',48,147,210,58,44,bold=True)
  s.arrow(244,178,316,178,TEAL,2)
  s.text('Audit',344,112,250,30,22,bold=True)
  for y,t in [(153,f'{audit["second_vault_rows_removed"]:,} second vaults'),(178,f'{audit["duplicate_performances_removed"]:,} duplicates'),(203,f'{audit["conflicting_rows_removed"]+audit["arithmetic_rows_removed"]:,} flagged records')]:s.text(t,344,y,260,23,16,color=MUTED)
  s.arrow(594,178,674,178,TEAL,2)
  s.text('Audited routines',711,115,200,26,18);s.text(f'{audit["women_clean_rows"]:,}',710,147,202,58,44,color=TEAL,bold=True)
  s.text('Varna 2022: Mar → May',344,242,390,24,15,color=RUST,role='caption')
  s.figure('02_apparatus_counts',48,285,518,187)
  for y,n,label in [(287,f'{audit["women_clean_athletes"]:,}','athlete identifiers'),(354,str(audit['women_events']),'competitions'),(421,str(d['clean'].Apparatus.nunique()),'apparatuses')]:
   s.text(n,640,y,85,50,34,bold=True,color=TEAL);s.text(label,735,y+11,180,30,17)
 elif kind=='validation':
  for x,color,label in [(48,TEAL,'Train'),(176,GOLD,'Validate'),(335,TEST,'Test')]:
   s.rect(x,107,17,12,color);s.text(label,x+25,103,120,24,15)
  start=pd.Timestamp('2022-02-01');stop=pd.Timestamp('2023-11-01')
  def x(dt):return 174+(pd.Timestamp(dt)-start).days/(stop-start).days*728
  for dt,label in [('2022-02-01','Feb 2022'),('2023-01-01','Jan 2023'),('2023-04-01','Apr'),('2023-06-01','Jun'),('2023-09-01','Sep'),('2023-11-01','Nov')]:
   xx=x(dt);s.line(xx,158,xx,379,color='#e9eded',width=.7);s.text(label,xx-38,139,76,21,14,align='center')
  events=d['clean'].groupby('Competition').start.first()
  for event,dt in events.items():s.circle(x(dt),171,2.4,TEST if dt>=pd.Timestamp('2023-09-01') else GREY)
  folds=[('Fold 1','2023-01-01','2023-04-01',211),('Fold 2','2023-04-01','2023-06-01',253),('Fold 3','2023-06-01','2023-09-01',295)]
  for label,bound,end,y in folds:
   s.text(label,48,y-4,110,27,18);s.rect(x(start),y,x(bound)-x(start),18,TEAL);s.rect(x(bound)+1,y,x(end)-x(bound)-1,18,GOLD)
  y=353;s.text('Final fit',48,y-4,115,28,18,bold=True);s.rect(x(start),y,x('2023-09-01')-x(start),21,TEAL);s.rect(x('2023-09-01')+1,y,x(stop)-x('2023-09-01')-1,21,TEST)
  s.text(f'{d["audit"]["train_n"]:,} training routines',350,350,330,28,17,color=WHITE,bold=True,align='center')
  s.line(x('2023-09-01'),190,x('2023-09-01'),378,color=TEST,width=1.5,dash=True)
  s.text('Model frozen',665,184,150,24,14,color=TEST,align='right')
  s.text(f'{d["audit"]["test_n"]:,} routines · {d["audit"]["test_events"]} test meets',635,381,274,24,15,color=TEST,align='right')
  s.text('For each target',48,426,160,24,15,bold=True)
  s.line(218,460,895,460,color='#c7d1d4',width=1.4)
  for xx,ww in [(225,125),(413,130)]:s.rect(xx,450,ww,18,TEAL)
  s.text('Completed earlier meets',234,426,320,23,16,color=TEAL)
  s.arrow(558,459,602,459,color=TEAL,width=2)
  s.line(616,423,616,492,color=TEST,width=1.4,dash=True)
  s.rect(655,450,225,18,LIGHT);s.text('Target meet',677,426,210,24,16,color=MUTED)
  s.text('Earlier end < target start',230,476,340,22,15,color=TEAL)
  s.text('Same-meet rounds excluded',652,477,247,21,13.8,color=MUTED)
 elif kind=='models':
  s.figure('04_all_model_rmse')
  s.text('95% athlete-cluster intervals · conditional on three test meets',48,481,865,23,14,color=MUTED,role='caption')
 elif kind=='features':
  s.figure('05_ablation_and_apparatus')
  s.text('Same test routines · separately tuned ablations · descriptive apparatus comparisons',48,482,864,21,13.8,color=MUTED,role='caption')
 elif kind=='uncertainty':
  s.figure('06_intervals_and_cold_starts')
  s.text('Illustrative routines; overall coverage uses all 1,094 test outcomes.',48,482,864,21,14,color=MUTED,role='caption')
 elif kind=='conclusions':
  rmse=d['test_model_comparison'].set_index('model').rmse
  width=d['prediction_interval_evaluation'].iloc[0].mean_width
  cold_rmse=d['cold_start_performance'].set_index('model').loc['Elastic net','rmse']
  s.text('History helps',48,130,266,32,20,bold=True)
  s.text(f'{d["gain"]:.1f}%',48,183,260,68,48,color=TEAL,bold=True)
  s.text('lower RMSE',49,248,245,29,19)
  s.text(f'{rmse["Historical mean"]:.3f} → {rmse["Elastic net"]:.3f}',49,305,255,42,28,color=TEAL)
  s.text('Historical mean → elastic net',49,353,270,24,15,color=MUTED)
  s.text('Simple models compete',353,130,280,32,20,bold=True)
  s.text(f'{rmse["Elastic net"]:.3f} / {rmse["Pooled history"]:.3f}',353,192,275,55,34,color=TEAL,bold=True)
  s.text('Elastic net / pooled',354,251,265,28,18)
  s.text(f'{rmse["Pooled history"]-rmse["Elastic net"]:.3f}-point gap',354,309,264,34,24,color=TEAL)
  s.text('Test RMSE (E-score points)',354,353,275,24,15,color=MUTED)
  s.text('Forecasts remain uncertain',659,130,257,52,20,bold=True)
  s.text(f'{width:.2f}',659,191,255,60,45,color=TEAL,bold=True)
  s.text('points mean interval width',659,251,253,46,17)
  s.text(f'{cold_rmse:.3f}',659,309,123,37,27,color=RUST,bold=True)
  s.text('cold-start RMSE',659,353,252,26,16,color=MUTED)
  s.text('Next external test',48,408,310,25,15,color=MUTED)
  s.text('Lock procedure',48,446,250,36,23,bold=True,role='prose');s.arrow(287,461,395,461,color=INK,width=2)
  s.text('Independent future season',430,446,482,38,23,bold=True,role='prose')
 elif kind=='references':
  s.text('Data and gymnastics',48,108,418,27,18,bold=True,color=TEAL)
  refs_left=[
   ('UCSAS (2024). USOPC gymnastics dataset.','github.com/ucsas/gym2024data','https://github.com/ucsas/gym2024data'),
   ('Mack et al. (2019). Modeling judges’ scores.','Open Sports Sciences Journal 12: 1–9.','https://doi.org/10.2174/1875399X01912010001'),
   ('Hu et al. (2026). Markerless score prediction.','Applied Sciences 16: 8523.','https://doi.org/10.3390/app16178523'),
   ('Nagib et al.; Ravichandran & Thomas (2024).','UCSAS forecasting and team-selection abstracts.','https://statds.org/events/ucsas2024/sessions.html')]
  s.text('Statistical methods',505,108,407,27,18,bold=True,color=TEAL)
  refs_right=[
   ('Zou & Hastie (2005). Elastic net.','JRSS B 67: 301–320.','https://doi.org/10.1111/j.1467-9868.2005.00503.x'),
   ('Breiman (2001). Random forests.','Machine Learning 45: 5–32.','https://doi.org/10.1023/A:1010933404324'),
   ('Friedman (2001). Gradient boosting.','Annals of Statistics 29: 1189–1232.','https://doi.org/10.1214/aos/1013203451'),
   ('Koenker & Bassett (1978). Regression quantiles.','Econometrica 46: 33–50.','https://doi.org/10.2307/1913643')]
  for x,refs in [(48,refs_left),(505,refs_right)]:
   for j,(title,journal,url) in enumerate(refs):
    s.text(title,x,149+j*52,414 if x==48 else 407,26,14.5,href=url)
    s.text(journal,x,172+j*52,414 if x==48 else 407,23,13.5,color=MUTED,href=url)
  s.line(48,373,912,373,color='#c9d5d8',width=.7)
  s.text('Author',48,389,118,25,16,bold=True,color=TEAL)
  s.text('Research question, gymnastics motivation, dataset choice, initial modeling plan, and overall project direction.',179,389,733,44,15.2,role='prose')
  s.text('AI assistance',48,442,128,28,16,bold=True,color=TEAL)
  s.text('OpenAI Codex: implementation, debugging, model execution, source checks, visualization, drafting, and revision.',179,442,733,44,15.2,role='prose')
 else:raise ValueError(kind)
 return s


def register_fonts():
 system=Path('/System/Library/Fonts/Supplemental')
 paths=[system/'Arial.ttf',system/'Arial Bold.ttf']
 if not all(p.exists() for p in paths):
  base=Path(matplotlib.get_data_path())/'fonts/ttf';paths=[base/'DejaVuSans.ttf',base/'DejaVuSans-Bold.ttf']
 pdfmetrics.registerFont(TTFont('Deck',str(paths[0])));pdfmetrics.registerFont(TTFont('Deck-Bold',str(paths[1])))
 pdfmetrics.registerFontFamily('Deck',normal='Deck',bold='Deck-Bold',italic='Deck',boldItalic='Deck-Bold')

def text_paragraph(e):
 style=ParagraphStyle('t',fontName='Deck-Bold' if e['bold'] else 'Deck',fontSize=e['size'],leading=e['size']*1.15,textColor=colors.HexColor(e['color']),alignment={'left':TA_LEFT,'center':TA_CENTER,'right':TA_RIGHT}[e['align']],splitLongWords=False)
 p=Paragraph(html.escape(e['text']).replace('\n','<br/>'),style);_,hh=p.wrap(e['w'],1000)
 if hh>e['h']+.7:raise ValueError(f'Text height {hh:.1f} > {e["h"]} in: {e["text"]}')
 return p,hh

def make_pdf(scenes,slides):
 register_fonts();draft=OUT/'_native_slide_text.pdf';c=canvas.Canvas(str(draft),pagesize=(W,H));c.setTitle('Forecasting execution scores in elite gymnastics');c.setAuthor('Nathaniel Maretzki');bounds=[]
 for i,scene in enumerate(scenes):
  for e in scene.elements:
   kind=e['type'];c.setFillColor(colors.HexColor(e.get('color',INK)))
   if kind=='text':
    p,hh=text_paragraph(e);p.drawOn(c,e['x'],H-e['y']-hh)
    font='Deck-Bold' if e['bold'] else 'Deck'
    actual_width=min(e['w'],max(pdfmetrics.stringWidth(line,font,e['size']) for line in e['text'].split('\n')))
    actual_x=e['x']+({'left':0,'center':(e['w']-actual_width)/2,'right':e['w']-actual_width}[e['align']])
    bounds.append({'slide':i+1,'text':e['text'],'bounds':[actual_x,e['y'],actual_x+actual_width,e['y']+hh],'role':e['role'],'font_points':e['size']})
    if e.get('href'):c.linkURL(e['href'],(e['x'],H-e['y']-hh,e['x']+e['w'],H-e['y']),relative=0,thickness=0)
   elif kind=='line':
    c.setStrokeColor(colors.HexColor(e['color']));c.setLineWidth(e['width']);c.setDash([4,4] if e['dash'] else []);c.line(e['x1'],H-e['y1'],e['x2'],H-e['y2']);c.setDash([])
   elif kind=='rect':c.rect(e['x'],H-e['y']-e['h'],e['w'],e['h'],fill=1,stroke=0)
   elif kind=='circle':c.circle(e['x'],H-e['y'],e['r'],fill=1,stroke=0)
   elif kind=='polygon':
    path=c.beginPath();path.moveTo(e['points'][0][0],H-e['points'][0][1])
    for x,y in e['points'][1:]:path.lineTo(x,H-y)
    path.close();c.drawPath(path,fill=1,stroke=0)
  c.showPage()
 c.save();doc=pymupdf.open(draft)
 for i,scene in enumerate(scenes):
  for e in scene.elements:
   if e['type']=='figure':
    with pymupdf.open(FIG/f'{e["name"]}.pdf') as src:doc[i].show_pdf_page(pymupdf.Rect(e['x'],e['y'],e['x']+e['w'],e['y']+e['h']),src,0,keep_proportion=True)
 doc.save(OUT/'presentation_slides.pdf',garbage=4,deflate=True);doc.close();draft.unlink()
 return bounds

def speaker_notes(s):return s['narration']+'\n\nMethodological detail (for questions):\n'+s['method_notes']

def make_powerpoint(scenes,slides):
 from pptx import Presentation
 from pptx.util import Inches,Pt
 from pptx.dml.color import RGBColor
 from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE,MSO_CONNECTOR
 from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
 prs=Presentation();prs.slide_width=Inches(W/72);prs.slide_height=Inches(H/72);prs.core_properties.title='Execution-score forecasting: visual research presentation';prs.core_properties.author='Nathaniel Maretzki'
 def color(s):return RGBColor.from_string(s.lstrip('#'))
 def pt(x):return Pt(x)
 for scene,spec in zip(scenes,slides):
  sl=prs.slides.add_slide(prs.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=color(WHITE)
  for e in scene.elements:
   kind=e['type']
   if kind=='text':
    box=sl.shapes.add_textbox(pt(e['x']),pt(e['y']),pt(e['w']),pt(e['h']));tf=box.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0;tf.vertical_anchor=MSO_ANCHOR.TOP
    for j,line in enumerate(e['text'].split('\n')):
     p=tf.paragraphs[0] if j==0 else tf.add_paragraph();p.text=line;p.font.name='Arial';p.font.size=pt(e['size']);p.font.bold=e['bold'];p.font.color.rgb=color(e['color']);p.space_before=p.space_after=pt(0);p.line_spacing=1.15;p.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[e['align']]
     if e.get('href'):
      for run in p.runs:run.hyperlink.address=e['href']
   elif kind=='line':
    sh=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,pt(e['x1']),pt(e['y1']),pt(e['x2']),pt(e['y2']));sh.line.color.rgb=color(e['color']);sh.line.width=pt(e['width'])
    if e['dash']:
     from pptx.enum.dml import MSO_LINE_DASH_STYLE
     sh.line.dash_style=MSO_LINE_DASH_STYLE.DASH
   elif kind in ['rect','circle']:
    if kind=='rect':x,y,w,h=e['x'],e['y'],e['w'],e['h'];typ=MSO_AUTO_SHAPE_TYPE.RECTANGLE
    else:x,y,w,h=e['x']-e['r'],e['y']-e['r'],2*e['r'],2*e['r'];typ=MSO_AUTO_SHAPE_TYPE.OVAL
    sh=sl.shapes.add_shape(typ,pt(x),pt(y),pt(w),pt(h));sh.fill.solid();sh.fill.fore_color.rgb=color(e['color']);sh.line.fill.background()
   elif kind=='polygon':
    points=e['points'];fb=sl.shapes.build_freeform(points[0][0],points[0][1],scale=12700);fb.add_line_segments(points[1:],close=True);sh=fb.convert_to_shape();sh.fill.solid();sh.fill.fore_color.rgb=color(e['color']);sh.line.fill.background()
   elif kind=='figure':
    sl.shapes.add_picture(str(FIG/f'{e["name"]}.png'),pt(e['x']),pt(e['y']),width=pt(e['w']),height=pt(e['h']))
  sl.notes_slide.notes_text_frame.text=speaker_notes(spec)
 prs.save(OUT/'presentation_slides.pptx')


def write_script(slides):
 parts=['# Presentation script by slide','Author: Nathaniel Maretzki. Suggested spoken duration: five minutes.','The main script is the timed talk; methodological details are supporting notes for questions. Timings are a rehearsal guide.'];start=0;timing=[]
 for i,s in enumerate(slides,1):
  end=start+s['duration'];parts += [f'## Slide {i}: {s["title"].replace(chr(10)," ")} ({start//60:02d}:{start%60:02d}–{end//60:02d}:{end%60:02d})','### Spoken script',s['narration'],'### Methodological detail',s['method_notes']]
  timing.append({'slide':i,'title':s['title'].replace('\n',' '),'suggested_start_seconds':start,'suggested_duration_seconds':s['duration'],'script_words':len(s['narration'].split()),'supporting_note_words':len(s['method_notes'].split())});start=end
 (OUT/'narration_script.md').write_text('\n\n'.join(parts)+'\n');dump(OUT/'timing_manifest.json',{'suggested_total_seconds':start,'slide_resolution':'1920 × 1080','timing_note':'Spoken script only; supporting details are not included in the five-minute rehearsal guide','slides':timing})


def render_review(scenes):
 doc=pymupdf.open(OUT/'presentation_slides.pdf');sheet=PILImage.new('RGB',(1280,4*388),'#e4e9eb');issues=[]
 for i,page in enumerate(doc):
  file=OUT/f'slide_{i+1:02d}.png';page.get_pixmap(matrix=pymupdf.Matrix(2,2)).save(file)
  im=PILImage.open(file).convert('RGB');im.thumbnail((630,355));x=i%2*640+5;y=i//2*388+24;sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x+4,y-18),f'{i+1:02d} / 08',fill=INK)
  for block in page.get_text('dict')['blocks']:
   if block['type']!=0:continue
   x0,y0,x1,y1=block['bbox']
   if x0<-1 or y0<0 or x1>W+1 or y1>H:issues.append({'slide':i+1,'bbox':block['bbox']})
  if i in [1,2,6]:
   name={1:'02_audit_pipeline',2:'03_chronological_design',6:'07_findings_synthesis'}[i];rect=pymupdf.Rect(48,103,912,493);cropped=pymupdf.open();p=cropped.new_page(width=rect.width,height=rect.height);p.show_pdf_page(p.rect,doc,i,clip=rect);cropped.save(FIG/f'{name}.pdf');p.get_pixmap(matrix=pymupdf.Matrix(300/72,300/72)).save(FIG/f'{name}.png');cropped.close()
 sheet.save(OUT/'slides_contact_sheet.png');layout=ROOT/'documentation/layout';layout.mkdir(exist_ok=True);sheet.save(layout/'slides_contact_sheet.png')
 if issues:raise ValueError(f'Slide text outside page: {issues}')
 return issues


def audit_design(scenes,slides,bounds):
 old=json.loads((OUT/'archive/pre_visual_redesign/baseline_text_counts.json').read_text())
 # Narrative = titles and prose/caption text, excluding the unchanged course footer,
 # data values, diagram labels, chart axes, and the references/contribution slide.
 new_counts=[]
 for s in scenes[:7]:new_counts.append(sum(len(e['text'].split()) for e in s.elements if e['type']=='text' and e['role'] in ['title','prose','caption']))
 reduction=1-sum(new_counts)/old['slides_1_to_7_words']
 # Look for overlap between native prose boxes. Chart labels are checked separately
 # against figure bounds in savefig(), then inspected on rendered slides.
 overlap=[]
 for i in range(8):
  b=[x for x in bounds if x['slide']==i+1 and x['role']!='footer']
  for j,a in enumerate(b):
   for z in b[j+1:]:
    r=pymupdf.Rect(a['bounds'])&pymupdf.Rect(z['bounds'])
    if not r.is_empty and r.width>2 and r.height>2:overlap.append({'slide':i+1,'first':a['text'],'second':z['text'],'intersection':list(r)})
 if overlap:raise ValueError(f'Native text overlap: {overlap}')
 result={'slides':8,'spoken_seconds':sum(s['duration'] for s in slides),'narrative_word_definition':'Titles plus prose/captions, excluding data labels, axes, diagram labels, repeated footer, and slide 8. Baseline uses the previous title/subtitle/bullets.',
 'previous_narrative_words_slides_1_to_7':old['slides_1_to_7_words'],'new_narrative_words_slides_1_to_7':sum(new_counts),'narrative_reduction_fraction':reduction,'new_narrative_words_by_slide':new_counts,
 'primary_visual_region_fraction_substantive_slides_2_to_7':round(864*390/(W*H),3),'native_text_overlap':overlap,'figure_text_clipping':{name:meta['text_outside_canvas'] for name,meta in FIG_META.items()},
 'figures':FIG_META,'minimum_chart_font_points':min(x['font_points'] for x in PLOT_TEXT if x['text'].strip()),
 'integrity':['Seven methods shown, including all three learned models with full history features','Elastic net highlighted by recorded forward-validation selection','Ablation and apparatus axes share 0–0.88 RMSE limits','Prediction intervals and examples read from saved held-out predictions','Illustrations selected without using outcomes or errors','1.43 is mean predictive-interval width, not a confidence interval','All contributions and AI assistance retained','No video or audio created']}
 dump(OUT/'design_audit.json',result);dump(OUT/'figure_text_audit.json',PLOT_TEXT)
 print(f'Narrative text reduction: {100*reduction:.1f}% ({old["slides_1_to_7_words"]} → {sum(new_counts)} words); eight slides, 300-second script.',flush=True)
 return result


def main():
 ap=argparse.ArgumentParser();ap.add_argument('--refresh',action='store_true',help='Restore default slide titles and speaker script');a=ap.parse_args();OUT.mkdir(exist_ok=True);FIG.mkdir(exist_ok=True)
 d=load_data();source=OUT/'slides_source.json'
 existing=json.loads(source.read_text()) if source.exists() else []
 # Upgrade the prior text-deck schema once; later edits to JSON text are retained.
 slides=specs(d) if a.refresh or not existing or 'layout' not in existing[0] else existing
 assert len(slides)==8 and sum(s['duration'] for s in slides)==300
 for s in slides:s['speaker_notes']=speaker_notes(s)
 dump(source,slides);setup_plots();opening_figure(d);apparatus_counts_figure(d);model_figure(d);feature_figure(d);uncertainty_figure(d)
 scenes=[build_scene(s,i,d) for i,s in enumerate(slides)]
 dump(OUT/'layout_source.json',[{'slide':i+1,'elements':sc.elements} for i,sc in enumerate(scenes)])
 bounds=make_pdf(scenes,slides);make_powerpoint(scenes,slides);write_script(slides);render_review(scenes);audit_design(scenes,slides,bounds)
 for name in ['results.png','apparatus.png']:
  if (OUT/name).exists():(OUT/name).unlink()
 print('Built visual PDF, editable PowerPoint, per-slide script, vector figures, and 1080p slide renders.',flush=True)

if __name__=='__main__':main()
