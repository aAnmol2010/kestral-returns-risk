"""Verify deliverable integrity without needing hidden labels."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from kestrel.model import Predictor
from kestrel.data import input_path
ROOT=Path(__file__).resolve().parents[1]

def main():
    required=['README.md','memo.md','memo.pdf','submission_form.md','predictions.csv','demo.webm',
              'evidence/report.md','evidence/verification.md','artifacts/model.joblib']
    for name in required:
        assert (ROOT/name).is_file() and (ROOT/name).stat().st_size>0,name
    manifest=json.loads((ROOT/'evidence/prediction_manifest.json').read_text())
    for name,key in [('predictions.csv','prediction_sha256'),('submission_form.md','forecast_sha256_before_prediction'),('artifacts/model.joblib','model_sha256')]:
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==manifest[key],name
    scores=pd.read_csv(ROOT/'predictions.csv')
    assert list(scores.columns)==['order_id','score']
    assert len(scores)==manifest['rows']==2096 and scores.order_id.is_unique
    assert np.isfinite(scores.score).all() and scores.score.between(0,1).all()
    predictor=Predictor()
    assert not any('shield' in n for n in predictor.model.named_steps['transform'].get_feature_names_out())
    try:
        test=pd.read_csv(input_path(ROOT,'test_unlabelled.csv'),dtype={'delivery_pincode':str})
    except FileNotFoundError:
        test=None
    if test is not None:
        sample=pd.read_csv(input_path(ROOT,'sample_submission.csv'))
        assert scores.order_id.tolist()==sample.order_id.tolist()==test.order_id.tolist()
        np.testing.assert_allclose(scores.score,predictor.score_batch(test),rtol=0,atol=5e-10)
    result={'status':'passed','rows':len(scores),'sample_and_batch_parity':test is not None,
            'forecast_model_prediction_hashes':'match','shield_in_fitted_features':False}
    (ROOT/'evidence/artifact-checks.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
