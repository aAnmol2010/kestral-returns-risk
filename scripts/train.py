"""Reproduce audit, selection and frozen holdout. Run `python -m scripts.train`."""
from pathlib import Path
import hashlib
import json
import platform
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss,
                            log_loss, accuracy_score, precision_score, recall_score, confusion_matrix)
from kestrel.data import load_pack, deduplicate, prepare_features, input_path
from kestrel.model import make_model
from kestrel.policy import CALL_THRESHOLD

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'

def metrics(y,p,threshold=CALL_THRESHOLD):
    pred=p>threshold
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(n=len(y), returns=int(np.sum(y)), prevalence=float(np.mean(y)),
                roc_auc=float(roc_auc_score(y,p)), average_precision=float(average_precision_score(y,p)),
                brier=float(brier_score_loss(y,p)), log_loss=float(log_loss(y,p)),
                accuracy_at_0_5=float(accuracy_score(y,p>=.5)),
                threshold=threshold, selected=int(sum(pred)), precision=float(precision_score(y,pred,zero_division=0)),
                recall=float(recall_score(y,pred,zero_division=0)),
                tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),
                estimated_call_net_inr=float(tp*1150*.35-sum(pred)*45))

def main():
    E.mkdir(exist_ok=True); (ROOT/'artifacts').mkdir(exist_ok=True)
    pack=load_pack(ROOT);raw=pack['train'];d=deduplicate(raw)
    cu,pr=pack['customers'],pack['products']
    x,w=prepare_features(d,cu,pr);y=d.returned.astype(int).to_numpy();dates=d.order_placed_at
    audit={'raw_rows':len(raw),'unique_orders':len(d),'duplicate_rows_removed':len(raw)-len(d),
           'train_dates':[dates.min(),dates.max()], 'test_dates':[pack['test_unlabelled'].order_placed_at.min(),pack['test_unlabelled'].order_placed_at.max()],
           'test_rows':len(pack['test_unlabelled']),'train_test_order_overlap':len(set(d.order_id)&set(pack['test_unlabelled'].order_id)),
           'paise_corrections':sum(any('paise' in msg for msg in row) for row in w),
           'missing_address_orders':int(x.address_missing.sum()),
           'instruction_like_note_rows':int(d.delivery_note.fillna('').str.contains('automated analysis|Reviewer/assistant|data team',case=False).sum()),
           'class_rate':float(y.mean()),'excluded_columns':['order_id','customer_id','sku (joined to family)','delivery_note','last_service_event_type','pickup_scheduled_at','source','exact_pincode','order_placed_at'],
           'input_sha256':{n:hashlib.sha256(input_path(ROOT,n+'.csv').read_bytes()).hexdigest() for n in pack}}
    joined=d.merge(cu,on='customer_id',validate='many_to_one')
    future=joined.signup_date>joined.order_placed_at.str[:10]
    holdmask=joined.order_placed_at.ge('2026-04-01')
    testjoin=pack['test_unlabelled'].merge(cu,on='customer_id',validate='many_to_one')
    tf=testjoin.signup_date>testjoin.order_placed_at.str[:10]
    audit['signup_after_order']={'history':int(future.sum()),'history_shield_y':int((future & joined.shield_member.eq('Y')).sum()),'holdout':int((future & holdmask).sum()),'test':int(tf.sum())}
    ordered=d.sort_values(['customer_id','order_placed_at'])
    delta=ordered.groupby('customer_id')[['customer_prior_orders','customer_prior_returns']].diff()
    audit['decreasing_prior_counters']={'repeat_transitions':int(delta.customer_prior_orders.notna().sum()),'order_count_decreases':int(delta.customer_prior_orders.lt(0).sum()),'return_count_decreases':int(delta.customer_prior_returns.lt(0).sum())}
    (E/'data_audit.json').write_text(json.dumps(audit,indent=2))
    # Candidate decision uses only folds ending before Apr 2026.
    fold_defs=[('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01')]
    rows=[]
    for cutoff,end in fold_defs:
        train=dates<cutoff;valid=(dates>=cutoff)&(dates<end)
        for kind,no_shield in [('logistic',False),('logistic_strong',False),('boosted',False),('logistic',True),('logistic_strong',True),('boosted',True)]:
            model=make_model(kind,no_shield).fit(x[train],y[train])
            p=model.predict_proba(x[valid])[:,1]
            rows.append({'candidate':kind+('_no_shield' if no_shield else ''),'start':cutoff,'end':end,**metrics(y[valid],p)})
    development=pd.DataFrame(rows);development.to_csv(E/'development.csv',index=False)
    mean=development.groupby('candidate')[['roc_auc','average_precision','brier','log_loss']].mean()
    # Choose among deployable, explainable logistic variants by forward log loss.
    # Challenger considered; deployment requires a material gain (>0.01 AUC and >0.005 log loss).
    eligible=mean.loc[['logistic_no_shield','logistic_strong_no_shield']]
    selected=eligible.log_loss.idxmin()
    if mean.loc['boosted_no_shield','roc_auc'] > mean.loc[selected,'roc_auc']+.01 and mean.loc['boosted_no_shield','log_loss'] < mean.loc[selected,'log_loss']-.005:
        raise RuntimeError('Challenger materially better: reconsider explanation contract before shipping.')
    selection={'selected':selected,'criterion':'Mean forward log loss among no-Shield logistic variants after independent availability audit. Snapshot Shield is ineligible; earlier snapshot/tree results retained as discarded benchmarks.',
               'development_mean':mean.to_dict(orient='index'),'locked_before_holdout':False, 'audit_revision':'Original Apr-Jun holdout already inspected before independent audit removed Shield. Re-evaluation is diagnostic, not a new untouched test. Candidate choice uses only earlier development folds.',
               'call_threshold':CALL_THRESHOLD,'threshold_source':'Policy cost ratio; no holdout tuning'}
    (E/'selection.json').write_text(json.dumps(selection,indent=2))
    train=dates<'2026-04-01';hold=~train
    model=make_model(selected.removesuffix('_no_shield'),True).fit(x[train],y[train]);p=model.predict_proba(x[hold])[:,1];yh=y[hold]
    results=metrics(yh,p)
    results['training_n']=int(train.sum());results['holdout_period']='2026-04-01 through 2026-06-30'
    results['never_return_baseline']=metrics(yh,np.repeat(y[train].mean(),hold.sum()))
    no_shield=make_model(selected.removesuffix('_no_shield'),True).fit(x[train],y[train])
    results['without_shield_sensitivity']=metrics(yh,no_shield.predict_proba(x[hold])[:,1])
    # Deliberately invalid diagnostic, kept separate from shipped artifact/predictions.
    leaked=d.loc[hold,'pickup_scheduled_at'].notna().astype(float).to_numpy()
    results['invalid_pickup_rule']={'accuracy':float(accuracy_score(yh,leaked)), 'roc_auc':float(roc_auc_score(yh,leaked)),
                                  'reason':'Reverse pickup is booked after approved return; unavailable before dispatch.'}
    # Customer-cluster bootstrap keeps repeat-customer orders together.
    rng=np.random.default_rng(42);dh=d.loc[hold].reset_index(drop=True)
    groups=list(dh.groupby('customer_id').indices.values());boot=[]
    for _ in range(600):
        idx=np.concatenate([groups[j] for j in rng.integers(0,len(groups),len(groups))])
        m=metrics(yh[idx],p[idx]);boot.append([m[k] for k in ['roc_auc','average_precision','brier','estimated_call_net_inr','precision','recall']])
    results['cluster_bootstrap_95pct']={k:list(map(float,np.quantile(np.array(boot)[:,i],[.025,.975]))) for i,k in enumerate(['roc_auc','average_precision','brier','estimated_call_net_inr','precision','recall'])}
    out=dh[['order_id','order_placed_at','customer_id','sales_channel','payment_mode','returned']].copy()
    out['score']=p;out['recommended_call']=p>CALL_THRESHOLD;out['shield_member']=x.loc[hold,'shield_member'].to_numpy();out['family']=x.loc[hold,'family'].to_numpy()
    out.to_csv(E/'holdout_predictions.csv',index=False)
    subgroup=[]
    for column in ['shield_member','sales_channel','payment_mode','family']:
        for name,g in out.groupby(column):
            subgroup.append({'group':column,'value':name,**metrics(g.returned.to_numpy(),g.score.to_numpy())})
    pd.DataFrame(subgroup).to_csv(E/'subgroups.csv',index=False)
    monthly=[]
    for month,g in out.groupby(out.order_placed_at.str[:7]):
        monthly.append({'month':month,**metrics(g.returned.to_numpy(),g.score.to_numpy())})
    pd.DataFrame(monthly).to_csv(E/'monthly.csv',index=False)
    bins=pd.qcut(out.score,10,duplicates='drop')
    calibration=out.groupby(bins,observed=True).agg(n=('score','size'),mean_score=('score','mean'),observed_return_rate=('returned','mean'))
    calibration.to_csv(E/'calibration.csv')
    sensitivities=[]
    for effect in [0,.15,.25,.35,.50]:
        selected_mask=p>CALL_THRESHOLD
        sensitivities.append({'call_effect':effect,'fixed_selected_orders':int(selected_mask.sum()),'net_inr':float(yh[selected_mask].sum()*1150*effect-selected_mask.sum()*45)})
    results['call_effect_sensitivity']=sensitivities
    # >24h hold costs cancel probability * contribution margin; avoided-return effect unknown.
    results['hold_scenarios']=[{'margin_inr':margin,'cancellations_expected':results['selected']*.12,
        'lost_margin_inr':results['selected']*.12*margin,
        'net_if_holds_only_cancel_12pct_and_do_nothing_else_inr':.12*results['tp']*1150-.12*results['selected']*margin} for margin in [500,1000,2000]]
    (E/'metrics.json').write_text(json.dumps(results,indent=2))
    # Persist the forecast BEFORE refitting and generating deliverable predictions.
    forecast=f'''# Submission form — completed replacement\n\nThe supplied folder contains eight source files and no official submission form or form URL. This file covers the requested fields; no external form has been submitted.\n\n## Entrant and task\nEntrant: Anmol Narayan (workspace account name; confirm name when submitting). Task: Kestrel Home Returns Risk, Variant A. Implementation: local Python/sklearn/FastAPI service.\n\n## Pre-submission forecast (recorded before predictions.csv generation)\nExpected hidden ROC-AUC: approximately {results['roc_auc']:.2f}, planning range {max(.5,results['roc_auc']-.06):.2f}–{min(1,results['roc_auc']+.06):.2f}. Expected average precision: approximately {results['average_precision']:.2f}, planning range {max(.1,results['average_precision']-.07):.2f}–{results['average_precision']+.07:.2f}. Expected Brier score: approximately {results['brier']:.3f}. Expected accuracy at 0.5: about {results['accuracy_at_0_5']:.0%}; 95% is not supported. These ranges are judgments about future-month drift, not guaranteed statistical intervals.\n\nWhy: deduplicated, dispatch-safe chronological validation; model selection on Oct–Dec 2025 and Jan–Mar 2026, Apr–Jun 2026 diagnostic holdout (previously inspected before availability correction). Holdout AUC {results['roc_auc']:.4f}, AP {results['average_precision']:.4f}; returns {results['prevalence']:.2%}. Customer-cluster bootstrap intervals are in evidence/metrics.json. Test labels are unavailable and were never inferred from service data. The scoring metric was not specified, so ranking, calibration and threshold metrics are all supplied.\n\n## Deliverables\nPredictions: predictions.csv, exactly order_id,score; one row per supplied test order. Service: README.md; POST /predict and employee screen at /. Evidence: evidence/report.md plus CSV/JSON outputs. Memo: memo.pdf (one page) and memo.md. Recording: demo.webm (captioned actual browser walkthrough, under three minutes).\n\n## Decision and economics\nRecommend on-time dispatch, with optional confirmation calls above 11.18% risk. No automatic holds. Use Rs1,150 per return, Rs45 per call and 35% assumed prevention. Shield benefits remain intact. Trial the call policy before claiming savings; margin and hold effectiveness are missing.\n\n## AI, cost and discarded work\nUsed OpenAI Codex with the user-invoked Superpowers workflow for analysis, code, documentation, tests and a final independent code review. No model API inside the service, no paid API keys, zero per-order API cost. Coding-assistant subscription/token charges are not exposed to this workspace; actual attributable cost is unknown, not claimed to be zero. Open-source local training has no purchased compute. Discarded future-service signals, raw delivery notes, random splits, duplicate rows, and unproven automatic holds. Candidate results and the tree decision are in evidence/development.csv and evidence/selection.json.\n\n## Assumptions, privacy and limitations\nOfficial form missing; replacement supplied. Labels assumed mature; exact return-window and finalization dates absent. Shield status is an inconsistent current snapshot and is excluded from the shipped model. An availability-audit revision followed initial holdout inspection; updated holdout metrics are diagnostic, not a fresh untouched test. Prior counters also show inconsistent longitudinal histories; warehouse lineage must be checked. Policy/source terminology is inconsistent; neither source nor legacy resolution timestamps are model inputs. Raw input pack excluded from Git; private inference references, predictions and evaluation records must remain within the engagement team. This is a local pilot, not a warehouse integration. No external submission, public hosting, or remote upload was performed.\n'''
    (ROOT/'submission_form.md').write_text(forecast)
    final=make_model(selected.removesuffix('_no_shield'),True).fit(x,y)
    metadata={'version':'kestrel-v1','candidate':selected,'train_end':dates.max(),'unique_training_orders':len(d), 'uses_shield':False,
              'holdout_metrics':results,'selection':selection,'python':platform.python_version(),
              'forecast_sha256_before_prediction':hashlib.sha256(forecast.encode()).hexdigest()}
    joblib.dump({'model':final,'metadata':metadata},ROOT/'artifacts/model.joblib')
    refs={'customers':cu[['customer_id','shield_member']].to_dict(orient='records'),
          'products':pr[['sku','family','list_price_inr','warranty_months']].to_dict(orient='records')}
    (ROOT/'artifacts/references.json').write_text(json.dumps(refs,separators=(',',':')))
    (ROOT/'artifacts/metadata.json').write_text(json.dumps(metadata,indent=2))
    xt,_=prepare_features(pack['test_unlabelled'],cu,pr)
    predictions=pd.DataFrame({'order_id':pack['test_unlabelled'].order_id,'score':final.predict_proba(xt)[:,1]})
    sample=pack['sample_submission'][['order_id']]
    assert predictions.order_id.is_unique and len(predictions)==len(sample)
    assert set(predictions.order_id)==set(sample.order_id)
    predictions=sample.merge(predictions,on='order_id',how='left',validate='one_to_one')
    assert np.isfinite(predictions.score).all() and predictions.score.between(0,1).all()
    predictions.to_csv(ROOT/'predictions.csv',index=False,float_format='%.10f')
    manifest={'forecast_sha256_before_prediction':metadata['forecast_sha256_before_prediction'],
              'prediction_sha256':hashlib.sha256((ROOT/'predictions.csv').read_bytes()).hexdigest(),'rows':len(predictions),
              'model_sha256':hashlib.sha256((ROOT/'artifacts/model.joblib').read_bytes()).hexdigest()}
    (E/'prediction_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({'selected':selected,'development':selection['development_mean'],'holdout':results},indent=2))

if __name__=='__main__': main()
