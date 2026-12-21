# PropWise AI

### AI-Powered Residential Property Valuation Platform

PropWise AI is a machine learning-based property valuation platform designed for the Chennai residential real estate market. It combines predictive analytics, explainable AI, geospatial intelligence and financial assessment to provide transparent property price estimates.

## Overview

Property valuation depends on multiple factors, including location, property characteristics, infrastructure accessibility and market demand.

PropWise AI integrates these factors into a unified platform to generate property valuations, explain price influencing factors and support preliminary collateral assessment.

## Key Features

- Machine learning-based property price prediction
- Interactive geographical property selection
- Explainable AI with feature contribution analysis
- Nearby infrastructure and amenity detection
- Locality-based market trend analysis
- Comparable property listings
- Loan-to-Value (LTV) assessment
- Property valuation reports with PDF export
- Model performance evaluation
- Prediction interval estimation

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Explainable AI | SHAP with fallback explanations |
| Geospatial Services | OpenStreetMap, Leaflet, Overpass API |
| Deployment | Render, Gunicorn |

## Machine Learning Methodology

The valuation engine evaluates multiple machine learning models to identify the best-performing model based on validation performance.

The machine learning pipeline includes:

- Data preprocessing
- Feature engineering
- Model training
- Model selection
- Prediction interval calibration
- Independent test evaluation
- Feature contribution analysis

Separate datasets are maintained for training, model selection, calibration and evaluation.

## Property Valuation Factors

The valuation engine considers multiple property characteristics, including:

- Property location
- Property type
- Built-up area
- Number of bedrooms
- Property age
- Infrastructure accessibility
- Proximity to schools and hospitals
- Proximity to transport facilities
- Local market demand

## Explainable AI

PropWise AI provides a breakdown of individual feature contributions to property valuations.

The explanation system highlights factors that positively or negatively influence the estimated property price, improving transparency and interpretability.

## Geospatial Intelligence

The platform integrates OpenStreetMap and Overpass API to identify nearby infrastructure and estimate distances to essential amenities.

Property locations are mapped to supported locality centres within a defined geographical coverage area.

## Financial Assessment

The Loan-to-Value (LTV) module calculates the relationship between the requested loan amount and the estimated property value, supporting preliminary collateral assessment.

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| /api/health | Application health status |
| /api/model-card | Model information and evaluation details |

## Dataset and Evaluation

The current prototype uses simulated residential property transaction data for model development and evaluation.

Published market averages and advertised property listings provide additional market context.

The platform supports integration with verified registered property transactions and government guideline values.

Model performance metrics are available in evaluation.json.

## Limitations

- Current model evaluation is based on simulated data.
- Geographical coverage is limited to supported Chennai localities.
- Amenity information depends on external mapping services.
- Real-world valuation accuracy requires validation against verified property transactions.

## Future Scope

- Integration with verified property registration databases
- Expansion to additional Indian cities
- Real-time market data integration
- Advanced geographical valuation models
- Automated property price trend forecasting
- Integration with financial institution workflows

## Project Status

Functional Prototype

## Project Name

PropWise AI
