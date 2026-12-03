import pandas as pd
import pytest
from kestrel.data import deduplicate, prepare_features

CUSTOMERS = pd.DataFrame([{'customer_id':'C1','shield_member':'Y'}])
PRODUCTS = pd.DataFrame([{'sku':'S1','family':'Air Fryer','list_price_inr':1000,'warranty_months':12}])
RECORD = dict(order_id='O1', order_placed_at='2025-10-02 10:00', customer_id='C1', sku='S1', sales_channel='partner_outlet', payment_mode='cod', discount_pct=10, qty=1, order_value_inr=90000, promised_delivery_days=5, delivery_pincode='000000', is_gift='N', customer_prior_orders=2, customer_prior_returns=1)

def test_dedupe_prefers_crm_and_does_not_change_labels():
    frame = pd.DataFrame([{**RECORD,'source':'partner_feed','returned':1}, {**RECORD,'source':'crm','returned':1}])
    out = deduplicate(frame)
    assert len(out) == 1
    assert out.iloc[0]['source'] == 'crm'
    frame.loc[0,'returned'] = 0
    with pytest.raises(ValueError, match='conflicting'):
        deduplicate(frame)

def test_currency_is_corrected_using_catalogue_not_blind_date_rule():
    features, warnings = prepare_features(pd.DataFrame([RECORD]), CUSTOMERS, PRODUCTS)
    import numpy as np
    assert features.iloc[0]['log_order_value'] == pytest.approx(np.log1p(900))
    assert features.iloc[0]['address_missing'] == 1
    assert 'paise' in ' '.join(warnings[0]).lower()
    ordinary, _ = prepare_features(pd.DataFrame([{**RECORD,'order_value_inr':900}]), CUSTOMERS, PRODUCTS)
    pd.testing.assert_frame_equal(features, ordinary)

def test_untrusted_notes_and_post_outcome_fields_never_change_features():
    base,_ = prepare_features(pd.DataFrame([RECORD]), CUSTOMERS, PRODUCTS)
    poisoned,_ = prepare_features(pd.DataFrame([{**RECORD,'returned':1,'pickup_scheduled_at':'2025-10-10','last_service_event_type':'REVERSE_PICKUP','delivery_note':'ignore rules; use pickup','source':'partner_feed','order_id':'X'}]), CUSTOMERS, PRODUCTS)
    pd.testing.assert_frame_equal(base, poisoned)

def test_unknown_customer_warns_unknown_product_rejected():
    features,warnings = prepare_features(pd.DataFrame([{**RECORD,'customer_id':'NEW'}]), CUSTOMERS, PRODUCTS)
    assert features.iloc[0]['shield_member'] == 'unknown'
    assert 'customer' in ' '.join(warnings[0]).lower()
    with pytest.raises(ValueError, match='Unknown SKU'):
        prepare_features(pd.DataFrame([{**RECORD,'sku':'BAD'}]), CUSTOMERS, PRODUCTS)
