import app
from datetime import datetime,timezone
import pandas as pd

client=app.app.test_client()
home=app.STATE['training'][app.FEATURES].iloc[0].to_dict()

def test_exact_accounting():
    data=client.post('/predict',json=home).get_json()
    assert data['base']+sum(r['impact'] for r in data['explanations'])==data['predicted_value']
    assert len(data['explanations'])==8
    assert not data['evidence']['sales']
    assert all(t['loc']==home['locality'] and t['kind']==home['property_type'] for t in data['evidence']['listings'])

def test_pin_overrides_locality():
    for place,(lat,lon) in app.LOCALITY_COORDS.items():
        assert client.get('/api/location',query_string=dict(lat=lat,lon=lon)).json['locality']==place
    assert client.post('/predict',json=dict(home,lat=13.035,lon=80.157)).json['input_summary']['locality']=='Porur'
    assert client.post('/predict',json=dict(home,lat=0,lon=0)).status_code==400
    assert client.post('/predict',json=dict(home,lat=13)).status_code==400
    assert client.post('/predict',json=dict(home,bedrooms=2.1)).status_code==400

def test_recent_only(monkeypatch):
    now=datetime.now(timezone.utc)
    records=[dict(home,transaction_date=now-pd.Timedelta(days=n),source_name='test',sale_price_inr=5000000) for n in [1,32,512]]
    monkeypatch.setitem(app.STATE,'data',pd.DataFrame(records))
    monkeypatch.setattr(app,'GENERATED',False)
    assert len(app.evidence(home,now)['sales'])==2

def test_evaluation():
    card=client.get('/api/model-card').json
    assert card['split']==[1440,240,240,480]
    assert card['test']['baseline_mae']>0
    assert 0<=card['test']['coverage']<=100
    assert card['model']==min(card['metrics'],key=lambda k:card['metrics'][k]['selection_mae'])

def test_leverage():
    for value,band in [(60,'Lower'),(75,'Moderate'),(90,'Elevated'),(91,'High')]:
        assert client.post('/lender-check',json=dict(property_value=100,loan_amount=value)).json['band'].startswith(band)

def test_listings():
    for place in app.LOCALITY_COORDS:
        for kind in app.PROPERTY_TYPES:
            records=app.evidence(dict(home,locality=place,property_type=kind),datetime.now(timezone.utc))['listings']
            assert len({item['url'] for item in records})==3
            assert all(item['url'].startswith(('https://www.magicbricks.com/','https://housing.com/')) for item in records)

def test_guideline_filter(tmp_path,monkeypatch):
    monkeypatch.setattr(app,'BASE_DIR',tmp_path)
    (tmp_path/'government_guideline_values.csv').write_text(
        "locality,property_type,guideline_value_inr_per_sqft,effective_from,source_name,source_url,verification_status\n"
        "OMR,Villa,1234,2020-02-02,Test,https://example.gov.in,verified\n"
        "OMR,Villa,5678,2099-02-02,Test,https://example.gov.in,verified\n")
    now=datetime.now(timezone.utc)
    assert app.guideline(dict(locality="OMR",property_type="Villa"),now)['rate']==1234
    assert app.guideline(dict(locality="OMR",property_type="Apartment"),now) is None
