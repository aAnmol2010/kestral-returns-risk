"""Explicit allowlist: nothing from notes or post-dispatch systems reaches a model."""
from pathlib import Path
import numpy as np
import pandas as pd

CATEGORICAL = ['sales_channel', 'payment_mode', 'family', 'shield_member', 'is_gift']
NUMERIC = ['discount_pct', 'qty', 'promised_delivery_days', 'customer_prior_orders',
           'customer_prior_returns', 'prior_return_rate', 'log_order_value', 'address_missing', 'warranty_months']
FEATURES = CATEGORICAL + NUMERIC

def input_path(root, name):
    paths = sorted(Path(root).glob(f'*-{name}'))
    if (Path(root) / name).exists():
        return Path(root) / name
    if len(paths) != 1:
        raise FileNotFoundError(f'Expected one {name} in {root}; supply the original private pack.')
    return paths[0]

def load_pack(root):
    return {name: pd.read_csv(input_path(root, name + '.csv'), dtype={'delivery_pincode':str})
            for name in ['train', 'test_unlabelled', 'customers', 'products', 'sample_submission']}

def deduplicate(frame):
    if frame.groupby('order_id')['returned'].nunique().gt(1).any():
        raise ValueError('Duplicate orders have conflicting outcomes')
    # Duplicates must also agree on dispatch-time fields; source alone may differ.
    cols = [c for c in frame.columns if c not in ['source','delivery_note','last_service_event_type','pickup_scheduled_at']]
    if frame.groupby('order_id')[cols].nunique(dropna=False).gt(1).any().any():
        raise ValueError('Duplicate orders have conflicting dispatch fields')
    return (frame.assign(_priority=frame.source.ne('crm').astype(int))
            .sort_values(['order_placed_at','order_id','_priority'])
            .drop_duplicates('order_id').drop(columns='_priority').reset_index(drop=True))

def prepare_features(records, customers, products):
    d = records.copy().reset_index(drop=True)
    d = d.merge(customers[['customer_id','shield_member']], on='customer_id', how='left', validate='many_to_one')
    d = d.merge(products[['sku','family','list_price_inr','warranty_months']], on='sku', how='left', validate='many_to_one')
    if d.family.isna().any():
        raise ValueError('Unknown SKU; verify catalogue before scoring')
    warnings = [[] for _ in range(len(d))]
    for i in d.index[d.shield_member.isna()]:
        warnings[i].append('Unknown customer in reference; Shield is excluded from scoring, so this does not change the estimate.')
    d['shield_member'] = d.shield_member.fillna('unknown')
    expected = d.list_price_inr * d.qty * (1 - d.discount_pct / 100)
    ratio = d.order_value_inr / expected.replace(0, np.nan)
    in_paise = np.isclose(ratio, 100, rtol=.001, atol=.001)
    normalized = d.order_value_inr.where(~in_paise, d.order_value_inr / 100)
    for i in d.index[in_paise]:
        warnings[i].append('Payment amount matched paise units; divided by 100 against catalogue price.')
    for i in d.index[~np.isclose(normalized, expected, rtol=.02, atol=1)]:
        warnings[i].append('Amount differs from catalogue, quantity and discount; verify payment value.')
    d['log_order_value'] = np.log1p(normalized)
    d['prior_return_rate'] = d.customer_prior_returns / (d.customer_prior_orders + 2)
    d['address_missing'] = d.delivery_pincode.astype(str).str.zfill(6).eq('000000').astype(int)
    for i in d.index[d.address_missing.eq(1)]:
        warnings[i].append('No delivery address captured (000000); confirm walk-in or collection arrangement.')
    return d[FEATURES], warnings
