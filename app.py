"""PropWise AI — transparent property valuation prototype.

The bundled data is synthetic and exists only to demonstrate the software workflow.
It is not a market appraisal and must never be represented as verified transaction data.
"""
from __future__ import annotations

import os
import math
import json
import logging
from datetime import datetime, timezone, timedelta
from uuid import uuid4
os.environ.setdefault("OMP_NUM_THREADS","1")
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "properties_demo.csv"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
LISTINGS = json.loads((BASE_DIR / "listings.json").read_text())
REAL = BASE_DIR / "properties_real.csv"
if REAL.exists():
    DATA_FILE = REAL
GENERATED = DATA_FILE != REAL
logging.basicConfig(level=logging.INFO)


CATEGORICAL = ["locality", "property_type"]
NUMERIC = [
    "land_area_sqft", "building_area_sqft", "bedrooms", "age_years",
    "road_width_ft", "distance_station_km", "distance_hospital_km",
    "distance_school_km", "demand_index",
]
FEATURES = CATEGORICAL + NUMERIC
LOCALITY_COORDS = {
    "Guduvanchery": [12.845, 80.060],
    "Tambaram": [12.924, 80.127],
    "Medavakkam": [12.920, 80.192],
    "Pallavaram": [12.967, 80.149],
    "Porur": [13.035, 80.157],
    "OMR": [12.915, 80.230],
}
PROPERTY_TYPES = ["Apartment", "Independent House", "Villa"]


def build_pipeline(model: Any, scale_numeric: bool = False) -> Pipeline:
    numeric_steps: list[tuple[str, Any]] = [("impute", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scale", StandardScaler()))
    preprocessor = ColumnTransformer([
        ("categorical", Pipeline([
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), CATEGORICAL),
        ("numeric", Pipeline(numeric_steps), NUMERIC),
    ])
    return Pipeline([("prep", preprocessor), ("model", model)])


def load_and_train() -> dict[str, Any]:
    if not DATA_FILE.exists():
        raise FileNotFoundError("Demo dataset not found. Run `python generate_data.py` first.")
    data = pd.read_csv(DATA_FILE)
    missing = set(FEATURES + ["sale_price_inr"]) - set(data.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {', '.join(sorted(missing))}")
    data = data.dropna(subset=["sale_price_inr"]).copy()
    if not GENERATED:
        for key in ["source_name","source_type","transaction_date","verification_status","sale_id"]:
            if data[key].fillna("").astype(str).str.strip().eq("").any():
                raise ValueError(f"Missing {key}")
        if not (data.verification_status.eq("verified") & data.source_type.eq("registered_sale")).all():
            raise ValueError("Only verified registered sales are accepted.")
        data["transaction_date"] = pd.to_datetime(data.transaction_date,format="%Y-%m-%d",utc=True)
        data[NUMERIC+["sale_price_inr"]] = data[NUMERIC+["sale_price_inr"]].astype(float)
        if (data.sale_id.duplicated().any() or data.transaction_date.gt(pd.Timestamp.now(tz="UTC")).any()
            or not np.isfinite(data[NUMERIC+["sale_price_inr"]]).all().all() or data.sale_price_inr.le(0).any()):
            raise ValueError("Invalid sales file")
        for record in data.to_dict("records"):
            parse_property(record)
        data = data.sort_values("transaction_date")
        if len(data)<100:
            raise ValueError("Insufficient records for a four-way split")
    X, y = data[FEATURES], data["sale_price_inr"].astype(float)

    # Separate train, calibration/model-selection, and final test partitions.
    X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.40, random_state=42)
    X_select, X_rest, y_select, y_rest = train_test_split(X_temp, y_temp, test_size=.75, random_state=43)
    X_cal, X_test, y_cal, y_test = train_test_split(X_rest,y_rest,test_size=2/3,random_state=44)
    if not GENERATED:
        i,j,k = [int(len(data)*p) for p in (.6,.7,.8)]
        X_train,X_select,X_cal,X_test = X.iloc[:i],X.iloc[i:j],X.iloc[j:k],X.iloc[k:]
        y_train,y_select,y_cal,y_test = y.iloc[:i],y.iloc[i:j],y.iloc[j:k],y.iloc[k:]

    candidates = {
        "Ridge Regression": build_pipeline(Ridge(alpha=1.0), scale_numeric=True),
        "Random Forest": build_pipeline(RandomForestRegressor(
            n_estimators=260, min_samples_leaf=2, max_features=0.9,
            random_state=42, n_jobs=1
        )),
        "Extra Trees": build_pipeline(ExtraTreesRegressor(
            n_estimators=300, min_samples_leaf=2, max_features=0.95,
            random_state=42, n_jobs=1
        )),
        "Gradient Boosting": build_pipeline(HistGradientBoostingRegressor(
            max_iter=180, learning_rate=0.07, l2_regularization=1.0, random_state=42
        )),
    }

    calibration_scores: dict[str, float] = {}
    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        calibration_scores[name] = float(mean_absolute_error(y_select, pipeline.predict(X_select)))

    selected_name = min(calibration_scores, key=calibration_scores.get)
    selected_model = candidates[selected_name]
    test_pred = selected_model.predict(X_test)
    test_metrics = {
        "mae": float(mean_absolute_error(y_test, test_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_test, test_pred))),
        "r2": float(r2_score(y_test, test_pred)),
        "test_records": int(len(y_test)),
    }
    # Split-conformal-style absolute-residual band calibrated on a separate partition.
    cal_residuals = np.abs(y_cal.to_numpy() - selected_model.predict(X_cal))
    coverage = 0.90
    rank = min(len(cal_residuals), math.ceil((len(cal_residuals) + 1) * coverage))
    interval_radius = float(np.sort(cal_residuals)[rank - 1])

    training = data.loc[X_train.index]
    rates = training.sale_price_inr/training.building_area_sqft
    local = rates.groupby(training.locality).median()
    baseline = X_test.locality.map(local).fillna(rates.median()) * X_test.building_area_sqft
    test_metrics.update(baseline_mae=float(mean_absolute_error(y_test,baseline)),
        coverage=float(np.mean(np.abs(y_test-test_pred)<=interval_radius)*100),
        pe10=float(np.mean(np.abs(y_test-test_pred)/y_test<=.10)*100))
    comparison = {}
    for name, pipeline in candidates.items():
        p = pipeline.predict(X_test)
        comparison[name] = {
            "mae": float(mean_absolute_error(y_test, p)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, p))),
            "r2": float(r2_score(y_test, p)),
            "selection_mae": calibration_scores[name],
            "selected": name == selected_name,
        }

    return {
        "data": data, "training":training, "selection_records":len(y_select), "model": selected_model, "model_name": selected_name,
        "metrics": comparison, "test_metrics": test_metrics,
        "interval_radius": interval_radius, "calibration_records": len(y_cal),
        "train_records": len(y_train), "test_records": len(y_test),
    }





def parse_property(payload: dict[str, Any]) -> pd.DataFrame:
    locality = str(payload.get("locality", "Guduvanchery"))
    property_type = str(payload.get("property_type", "Independent House"))
    if locality not in LOCALITY_COORDS:
        raise ValueError("Choose a supported locality.")
    if property_type not in PROPERTY_TYPES:
        raise ValueError("Choose a supported property type.")

    bounds = {
        "land_area_sqft": (100, 20000), "building_area_sqft": (100, 20000),
        "bedrooms": (1, 10), "age_years": (0, 100), "road_width_ft": (6, 150),
        "distance_station_km": (0, 50), "distance_hospital_km": (0, 50),
        "distance_school_km": (0, 50), "demand_index": (1, 10),
    }
    row: dict[str, Any] = {"locality": locality, "property_type": property_type}
    for feature, (minimum, maximum) in bounds.items():
        try:
            value = float(payload.get(feature))
        except (TypeError, ValueError):
            raise ValueError(f"Enter a valid number for {feature.replace('_', ' ')}.")
        if not math.isfinite(value) or value < minimum or value > maximum:
            raise ValueError(f"{feature.replace('_', ' ').title()} must be between {minimum} and {maximum}.")
        if feature in {"age_years","bedrooms"} and not value.is_integer():
            raise ValueError("Age and bedrooms require whole numbers.")
        row[feature] = int(value) if feature in {"bedrooms", "age_years"} else value
    if row["building_area_sqft"] > row["land_area_sqft"] * 8:
        raise ValueError("Building area looks unusually large relative to land area. Please verify the inputs.")
    return pd.DataFrame([row], columns=FEATURES)


STATE = load_and_train()
GROUPS = {
    "Locality":["locality"], "Home type":["property_type"],
    "Built-up area":["building_area_sqft"], "Plot size":["land_area_sqft"],
    "Age & bedrooms":["age_years","bedrooms"], "Road width":["road_width_ft"],
    "Access to services":["distance_school_km","distance_hospital_km","distance_station_km"],
    "Demand index":["demand_index"]
}

def attribution(row):
    """Exact grouped Shapley values across all coalitions against a fixed reference."""
    train=STATE["training"]
    ref={k:train[k].mode().iloc[0] if k in CATEGORICAL else float(train[k].median()) for k in FEATURES}
    n=len(GROUPS)
    masks=np.arange(1<<n)
    rows={k:np.where(masks & (1<<i),row[k].iloc[0],ref[k]) for i,keys in enumerate(GROUPS.values()) for k in keys}
    preds=STATE["model"].predict(pd.DataFrame(rows)[FEATURES])
    items=[]
    for i,name in enumerate(GROUPS):
        bit=1<<i
        impact=sum((preds[m+bit]-preds[m])/(n*math.comb(n-1,m.bit_count())) for m in range(1<<n) if not m&bit)
        items.append(dict(feature=name,impact=round(impact),direction="positive" if impact>=0 else "negative"))
    items.sort(key=lambda x:abs(x["impact"]),reverse=True)
    items[0]["impact"]+=round(preds[-1])-round(preds[0])-sum(v["impact"] for v in items)
    return round(preds[0]),items,ref

def nearest(lat,lon):
    if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180):
        raise ValueError("Invalid coordinates")
    km,name=min((111.2*math.hypot(lat-a,(lon-b)*math.cos(math.radians(a))),name)
                for name,(a,b) in LOCALITY_COORDS.items())
    if km>3:
        raise ValueError("Outside coverage. Pin within 3 km of a marked centre.")
    return name,round(km,2)

@app.get("/api/location")
def location():
    try:
        name,km=nearest(float(request.args["lat"]),float(request.args["lon"]))
        return jsonify(locality=name,km=km)
    except (KeyError,ValueError,TypeError) as e:
        return jsonify(error=str(e)),400

def guideline(x,now):
    """Only display the most recent effective reference for the exact area and type."""
    path=BASE_DIR/"government_guideline_values.csv"
    if not path.exists():
        return None
    try:
        import csv
        from urllib.parse import urlparse
        matches=[]
        with path.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["verification_status"]!="verified" or r["locality"]!=x["locality"] or r["property_type"]!=x["property_type"]:
                    continue
                day=datetime.strptime(r["effective_from"],"%Y-%m-%d").date()
                source=urlparse(r["source_url"])
                value=float(r["guideline_value_inr_per_sqft"])
                if day<=now.date() and source.scheme=="https" and source.hostname and source.hostname.endswith(".gov.in") and math.isfinite(value) and value>0:
                    matches.append(dict(date=day.isoformat(),name=r["source_name"],url=r["source_url"],rate=value))
        return max(matches,key=lambda m:m["date"],default=None)
    except (KeyError,ValueError,TypeError,OSError,csv.Error):
        app.logger.warning("Invalid reference file")
        return None

def evidence(x,now):
    def score(r):
        return abs(math.log(r["area"]/x["building_area_sqft"]))+.2*abs(r["bed"]-x["bedrooms"])
    asks=[r for r in LISTINGS if r["loc"]==x["locality"] and r["kind"]==x["property_type"]]
    sales=[]
    if not GENERATED:
        data=STATE["data"]
        match=data[(data.locality==x["locality"]) & (data.property_type==x["property_type"]) &
                   (data.transaction_date>=now-timedelta(days=365))]
        for r in match.itertuples():
            sales.append(dict(label=r.source_name,date=r.transaction_date.date().isoformat(),area=r.building_area_sqft,
                              price=r.sale_price_inr,bed=r.bedrooms,kind=r.property_type))
    return dict(guideline=guideline(x,now),sales=sorted(sales,key=score)[:3],listings=sorted(asks,key=score)[:3])

@app.get("/api/model-card")
def card():
    return jsonify(model=STATE["model_name"],metrics=STATE["metrics"],test=STATE["test_metrics"],
                   features=FEATURES,generated=GENERATED,split=[STATE[k+"_records"] for k in ("train","selection","calibration","test")])

@app.get("/")
def home():
    return render_template(
        "index.html", localities=list(LOCALITY_COORDS), property_types=PROPERTY_TYPES,
        coords=LOCALITY_COORDS, generated=GENERATED, selection_records=STATE["selection_records"], model_name=STATE["model_name"],
        metrics=STATE["metrics"], test_metrics=STATE["test_metrics"],
        data_rows=len(STATE["data"]), train_records=STATE["train_records"],
        test_records=STATE["test_records"], calibration_records=STATE["calibration_records"],
    )


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model_loaded": True, "dataset_type": "synthetic_demo" if GENERATED else "registered_sale"})


@app.post("/predict")
def predict():
    try:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise ValueError("Send property details as JSON.")
        if "lat" in payload or "lon" in payload:
            payload["locality"],_=nearest(float(payload["lat"]),float(payload["lon"]))
        row = parse_property(payload)
        now=datetime.now(timezone.utc)
        x=row.iloc[0].to_dict()
        train=STATE["training"]
        pool=train[(train.locality==x["locality"]) & (train.property_type==x["property_type"])]
        if pool.empty:
            raise ValueError("No training coverage for this property type in this locality.")
        similar=pool[pool.building_area_sqft.between(.75*x["building_area_sqft"],1.25*x["building_area_sqft"])]
        outside=[k for k in NUMERIC if not train[k].min()<=x[k]<=train[k].max()]
        base,items,reference=attribution(row)
        estimate = float(STATE["model"].predict(row)[0])
        if estimate<=0:
            raise ValueError("Outside the reliable estimate range.")
        radius = STATE["interval_radius"]
        reasons=[]
        if outside: reasons.append("Outside training range: "+", ".join(k.replace("_"," ") for k in outside))
        if len(similar)<10: reasons.append("Fewer than 10 similar training examples")
        if radius/estimate>.25: reasons.append("Range extends more than 25% either side")
        ident=uuid4().hex[:12]
        app.logger.info("valuation %s %s %s generated=%s estimate=%s",ident,x["locality"],STATE["model_name"],GENERATED,round(estimate))
        return jsonify({
            "predicted_value": round(estimate),
            "low": round(max(0, estimate - radius)),
            "high": round(estimate + radius),
            "interval_level": 90,
            "interval_note": "Calibration band from a separate calibration split; not a real-market confidence guarantee.",
            "model": STATE["model_name"],
            "test_metrics": STATE["test_metrics"],
            "explanations":items,"base":base,"reference":reference,"evidence":evidence(x,now),
            "similar":len(similar),"reasons":reasons,"id":ident,"timestamp":now.isoformat(),
            "pin":[float(payload["lat"]),float(payload["lon"])] if "lat" in payload else None,
            "data_notice": "SYNTHETIC DEMO DATA: this estimate is a software demonstration, not a verified market valuation. No registered sale transactions are included." if GENERATED else "Operator-supplied sale records. Independent verification required.",
            "input_summary": row.iloc[0].to_dict(),
        })
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Prediction failed")
        return jsonify({"error": "The valuation could not be calculated. Check the inputs and try again."}), 500


@app.post("/lender-check")
def lender_check():
    try:
        body = request.get_json(silent=True) or {}
        if not isinstance(body,dict): raise ValueError("Expected a JSON object")
        property_value = float(body.get("property_value", 0))
        loan_amount = float(body.get("loan_amount", -1))
        if not math.isfinite(property_value) or not math.isfinite(loan_amount):
            raise ValueError("Enter valid numeric amounts.")
        if property_value <= 0 or loan_amount <= 0:
            raise ValueError("Property value and proposed loan must both be greater than zero.")
        ltv = loan_amount / property_value * 100
        if ltv <= 60:
            band, action = "Lower leverage", "Proceed to normal credit and collateral checks"
        elif ltv <= 75:
            band, action = "Moderate leverage", "Review borrower profile and collateral evidence"
        elif ltv <= 90:
            band, action = "Elevated leverage", "Escalate for enhanced credit and valuation review"
        else:
            band, action = "High leverage", "Refer for senior review"
        app.logger.info("leverage %.2f %s",ltv,band)
        return jsonify({
            "ltv": round(ltv, 2), "band": band, "suggested_workflow": action,
            "equity_buffer": round(max(0, property_value - loan_amount)),
            "notice": "Illustrative workflow support only. Actual underwriting depends on lender policy, borrower eligibility, property checks and applicable regulation.",
        })
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return "Page not found", 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
