# PropWise AI | Chennai residential valuation

This is an updated copy of the supplied Flask project. The existing hosted service is unchanged. Read CHALLENGE.md before presenting results. The supplied estimation data is simulated. Published market averages and advertised listings are independent context.

## Run locally on Windows

Extract the ZIP first. Open the folder containing app.py in VS Code and run these commands in PowerShell with Python 3.12 installed.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 after the model finishes training. On macOS or Linux use python3 -m venv .venv and .venv/bin/python for both subsequent commands. The ZIP includes the generated CSV and local fonts and Leaflet distribution. No API key is required.

## Update the existing Render web service

Keep a rollback copy. Put the extracted contents at the existing repository's service root, with app.py, requirements.txt, listings.json, static and templates together. Do not include .venv or private datasets. The code is for a Python web service. Keep the existing service and domain.

- Build command — `pip install -r requirements.txt && python generate_data.py`
- Start command — `gunicorn app:app --workers 1 --threads 3 --timeout 120`
- Health endpoint — `/api/health`
- Check the selected model and split at `/api/model-card` after deployment.

The existing dataset remains available without network access. The browser requests map tiles from OpenStreetMap. The explicit amenity lookup sends the selected coordinates to Overpass. If unavailable the coverage grid, pin selection, manual distances, pricing, chart and reports still work. Public map services have usage policies and availability limits. Review terms and provision suitable tile and amenity services before commercial traffic.

## Walkthrough

1. Choose Porur on the map, then Apartment. Click inside a coverage circle to move the pin. A pin assigns the nearest supported centre within 3 km. It does not identify an individual parcel. Outside coverage the API rejects the request.
2. Review all inputs, including default distances and demand. “Find nearby amenities” fills nearest mapped straight-line school, hospital and station distances within 2.5 km when present. A blank means no result. Check these values before estimating.
3. Estimate and switch between price per sq ft and annual change. Inspect the model's reference, positive and negative contributions, coverage, report ID and comparable advertisements.
4. Calculate LTV. Print or save the result to PDF using the browser. Any property input change clears the previous report.
5. Compare the selected model against the locality benchmark in Methodology.

## Operator-supplied sources

- properties_real_template.csv gives the schema for properties_real.csv. Keep outside public repositories. Use only authorized, de-identified, independently checked registered sale records. Each record needs a unique sale_id, non-personal source_name, source_type registered_sale, transaction_date YYYY-MM-DD, verification_status verified, all 11 inputs and a positive INR sale price. At least 100 records are required as a basic software check. This does not establish adequate coverage. Existing files take priority over generated data on restart. Malformed records can stop startup. Training uses the earliest 60%, followed by selection, calibration and evaluation in date order. Only records for the locality and home type within 365 days are eligible for the separate sales panel. Rank by absolute log area ratio plus 0.2 per bedroom difference, up to three.
- guideline_values_template.csv defines government_guideline_values.csv. Only verified rows with an effective date no later than today, a positive INR rate and an HTTPS government source ending in .gov.in can appear. Match by locality and property type. It is a contextual reference, never the sale label. No official file is bundled.
- The operator must check rights, source authenticity, repeat properties, units, time leakage and data quality. A verification flag does not authenticate a record. Never expose private sale data through the public report. Listings and market series are static snapshots. Refresh sources and dates before publication.
- Technical metadata and valuation events go to application logs. The host controls retention. Do not treat these logs as a permanent audit system.

## Tests and evaluation

Run on a clean copy with the included generated data using the same Python environment.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python evaluate.py > evaluation.json
```

The accompanying evaluation is for the bundled dataset. Training can vary with library versions. The measured run used scikit-learn 1.8.0, NumPy 2.3.5 and pandas 2.2.3. The API keeps its original data provenance field for compatibility. Model explanations now have eight grouped effects. Original test cases remain in tests/test_app.py.
