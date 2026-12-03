"""One inference path for CSV, API, and faithful additive explanations."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from .data import CATEGORICAL, NUMERIC, prepare_features
from .policy import recommend

ROOT = Path(__file__).resolve().parents[1]

def make_model(kind='logistic', without_shield=False):
    categorical = [c for c in CATEGORICAL if not (without_shield and c == 'shield_member')]
    transform = ColumnTransformer([
        ('category', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical),
        ('number', StandardScaler(), NUMERIC),
    ])
    estimator = (LogisticRegression(C=.1 if kind == 'logistic_strong' else 1., max_iter=2000, random_state=42)
                 if kind.startswith('logistic') else
                 HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=7, min_samples_leaf=80,
                                                l2_regularization=10, learning_rate=.05, random_state=42))
    return Pipeline([('transform',transform),('estimator',estimator)])

LABELS = {
    'sales_channel': 'Sales channel', 'payment_mode': 'Payment method', 'family': 'Product family',
    'shield_member':'Shield membership', 'is_gift':'Gift order', 'discount_pct':'Checkout discount',
    'qty':'Number of units', 'promised_delivery_days':'Promised delivery time',
    'customer_prior_orders':'Previous order count', 'customer_prior_returns':'Previous return count',
    'prior_return_rate':'Previous return rate (smoothed)', 'log_order_value':'Order value',
    'address_missing':'Address availability', 'warranty_months':'Product warranty',
}

class Predictor:
    def __init__(self, artifact_dir=ROOT/'artifacts'):
        artifact_dir = Path(artifact_dir)
        # Only load the trusted artifact shipped with this repository, never user uploads.
        bundle = joblib.load(artifact_dir/'model.joblib')
        self.model, self.metadata = bundle['model'], bundle['metadata']
        refs = json.loads((artifact_dir/'references.json').read_text())
        self.customers = pd.DataFrame(refs['customers'])
        self.products = pd.DataFrame(refs['products'])

    def score_batch(self, records):
        features, _ = prepare_features(records, self.customers, self.products)
        return self.model.predict_proba(features)[:,1]

    def predict(self, record):
        features, warnings = prepare_features(pd.DataFrame([record]), self.customers, self.products)
        score = float(self.model.predict_proba(features)[0,1])
        # For a linear model the grouped contributions sum exactly to log-odds minus intercept.
        transform = self.model.named_steps['transform']
        est = self.model.named_steps['estimator']
        vector = transform.transform(features)[0]
        weights = est.coef_[0] * vector
        names = transform.get_feature_names_out()
        groups = {}
        for name, weight in zip(names, weights):
            raw = name.split('__',1)[1]
            field = next((c for c in CATEGORICAL if raw.startswith(c+'_')), raw)
            groups[field] = groups.get(field, 0) + float(weight)
        reasons = []
        for field, weight in sorted(groups.items(), key=lambda kv:abs(kv[1]), reverse=True)[:4]:
            val = features.iloc[0][field]
            if isinstance(val, np.generic): val=val.item()
            direction = 'raises' if weight > 0 else 'lowers'
            display = val
            if field == 'log_order_value': display = f'₹{np.expm1(val):,.2f}'
            elif field == 'prior_return_rate': display = f'{val:.1%}'
            elif field == 'discount_pct': display = f'{val:g}%'
            elif field == 'promised_delivery_days': display = f'{val:g} days'
            elif field == 'payment_mode': display = {'cod':'cash on delivery','prepaid_upi':'prepaid UPI','prepaid_card':'prepaid card','emi':'EMI'}.get(val,val)
            elif field in ['is_gift','shield_member']: display = {'Y':'yes','N':'no'}.get(val,val)
            message = f'{LABELS[field]} ({display}): {direction} the model estimate.' 
            if field == 'shield_member':
                message += ' Association only; preserve free-return and service benefits.'
            reasons.append({'feature':field, 'value':val, 'direction':direction,
                            'log_odds_contribution':round(weight,6), 'text':message})
        result = {'order_id':record['order_id'], 'score':score, 'model_version':self.metadata['version'],
                  'reasons':reasons, 'recommendation':recommend(score), 'warnings':warnings[0],
                  'explanation_note':'Grouped logistic-model contributions, relative to its encoded baseline; associations are not causes.',
                  'limitations':['Returns remain uncertain; this score is not a guarantee.',
                                 'Shield is excluded: historical membership dates are unavailable. Supplied prior counters have inconsistent histories; verify warehouse lineage before rollout.']}
        return result
