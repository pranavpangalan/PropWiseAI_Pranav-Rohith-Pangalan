"""Produce a reproducible JSON evaluation without writing any individual records."""
import os
os.environ["OMP_NUM_THREADS"]="1"
os.environ["OPENBLAS_NUM_THREADS"]="1"
import json
import numpy as np
from sklearn.base import clone
from app import STATE, FEATURES, GENERATED, LOCALITY_COORDS, card, app

with app.app_context():
    report=card().get_json()
data=STATE['data']
report['scope']='Generated records only' if GENERATED else 'Operator-supplied registered sales'
report['split_method']='Fixed random split' if GENERATED else 'Ordered by sale date'
report['geographic_stress_test']={}
for name in LOCALITY_COORDS:
    # Fix the estimator family selected on the main split. Fit each pipeline from scratch.
    train=data[data.locality!=name]
    test=data[data.locality==name]
    if train.empty or test.empty:
        continue
    model=clone(STATE['model']).fit(train[FEATURES],train.sale_price_inr)
    error=np.abs(model.predict(test[FEATURES])-test.sale_price_inr)
    report['geographic_stress_test'][name]=dict(n=len(test),mae=float(error.mean()),
        mape_pct=float(100*(error/test.sale_price_inr).mean()))
report['geographic_note']='Exploratory leave-one-locality-out stress test. Model family was selected globally. Not independent market validation.'
print(json.dumps(report,indent=2))
