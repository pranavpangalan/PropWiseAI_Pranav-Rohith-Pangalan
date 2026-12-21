# Hero Housing Fintech Challenge · Problem Statement 1

## What a judge can verify

The six requirements below follow Hero Housing Finance's “AI-Powered Digital Property Valuation Engine for India”, What you need to do, supplied with the competition brief. Scope and evidence refer to this ZIP only.

| Requirement | Working evidence | Remaining work |
| --- | --- | --- |
| 1. Scope the market | Six Chennai centres cover apartments, independent houses and villas. The map and API reject unsupported pins. | Validate each new city on independent local sales. Commercial offices, shops and warehouses need separate rental, yield, vacancy, lease and condition inputs and separate tests. Nationwide and commercial valuation are outside the current model. |
| 2. Combine data | The model uses 11 inputs. Optional OpenStreetMap distances enter the form after lookup. The site displays Knight Frank trends and 54 listing snapshots separately. CSV support exists for registered sales and government reference values. | No registered transactions or official guideline values ship with this version. Satellite imagery and infrastructure feeds remain planned. Source consent, area definitions and commercial reuse rights require verification. |
| 3. Build and measure the model | Four regressors compete by selection MAE. A separate calibration set sets the interval. A held-out test compares against a locality median rate times built-up area. See evaluation.json. | No evidence yet of superior accuracy over an existing commercial AVM. Compare both systems on the same licensed, unseen, later sales. |
| 4. Explain each estimate | The price, interval, eight signed effects, reference inputs, local example count, review reasons, input record, timestamp and report ID appear together. Check that reference plus effects equals the estimate. | Range coverage is aggregate. No individual confidence guarantee. Retain immutable, versioned reports and review decisions for operational audit. |
| 5. Automate and scale | Flask validates, predicts, explains and computes an interval. The map can fill distances. Deployment configuration, health and model metadata endpoints are included. | Benchmark latency under load. Version trained artifacts per market, cache approved data, isolate batch jobs and monitor error, drift and service uptime. Authentication, access controls, rate limits and retention controls need production review. |
| 6. Enable lending decisions | Property value flows to LTV. Review flags identify unusual inputs, sparse examples and wide intervals. The PDF records the calculation when run. | Keep qualified review. Measure inspection referrals, review time, cost per case and missed material errors in a parallel pilot before changing policy. No credit approval, waived inspection, savings or compliance certification is claimed. |

## Measured results

Generated records only. In this run 1,440 records trained the models, 240 selected the model, 240 calibrated the interval and 480 tested the result. The selected histogram gradient boosting model achieved ₹9.64 lakh MAE versus ₹17.22 lakh for the median-rate benchmark. That is about 44% lower mean absolute error on this generated test set. R² was 0.930. About 66% of estimates were within 10% of their generated target and 91% of outcomes fell inside the nominal 90% range.

When one neighbourhood was removed entirely from training, mean absolute percentage error reached 72.8% for Guduvanchery. This stress test explains why the site restricts geographic coverage. It uses the globally selected model family and is exploratory. Do not extrapolate those figures to the Chennai market.

For a real evaluation, group repeat properties before splitting and prevent same-date leakage. Freeze the training cut-off, hold out new localities, then compare paired absolute errors against both the baseline and a named AVM with confidence intervals. Publish error and interval coverage by city, property type, age and price band. Investigate systematic under- or overvaluation before expansion.

## How to trace an estimate

1. The pin assigns the nearest configured locality centre within 3 km. The map supplies context and optional distances. The coordinates are not themselves a price adjustment.
2. Membership in the training distribution uses the same property type and locality with built-up area within 25%. Fewer than ten examples, any numeric feature outside training bounds, or an interval half-width above 25% of the estimate triggers closer review. These are screening rules, not estimated probabilities.
3. The explanation computes exact grouped Shapley contributions over all 256 subsets of eight groups, using a single reference profile of numeric medians and categorical modes. This is not TreeExplainer. The largest contribution absorbs small rounding differences. These are associations within the model. They do not establish causation.
4. LTV is loan divided by value. The 60%, 75% and 90% boundaries are workflow examples. A low ratio cannot override a property review flag.
5. Generated prices come from generate_data.py. Listings are sorted by area and bedroom similarity within the same type and locality. They are neither verified transactions nor training labels. Source links are stored per record in listings.json. The area is the listing headline figure and may differ from carpet, plot or saleable area. Listings can expire or change. Check permission before redistributing commercial listing material.

## Sources

- Hero Housing Finance, [competition brief](https://docs.google.com/presentation/d/1TRd67oaFJUE5jlbIFhi199VV2B7_E3q5/edit), PS1.
- Knight Frank Research, India Real Estate, Chennai residential prices. [H2 2023](https://content.knightfrank.com/research/2802/documents/en/india-real-estate-residential-and-office-market-h2-2023-10856.pdf#page=32) supplies the 2019–2023 H2 values in INR per square metre. Divide by 10.764 for square feet. [H2 2024](https://content.knightfrank.com/research/2952/documents/en/india-real-estate-office-and-residential-market-h2-2024-11800.pdf#page=30) and [H2 2025](https://www.knightfrank.co.in/research/reports/india-real-estate--office-and-residential-market-h2-3070/contentassets/india-real-estate-office-and-residential-market-h2-2025-12597.pdf#page=30) supply published square-foot figures. Changes use original square-metre values. No interpolation, property-specific history or 2026 forecast.
- Magicbricks and Housing.com listing headlines compiled 20 December 2026. This is the snapshot date, not a listing or transfer date. See listings.json.
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [tile usage policy](https://operations.osmfoundation.org/policies/tiles/) and [Overpass](https://overpass-api.de/). Approximate locality centres come from the submitted project.
- Leaflet 1.9.4 and locally bundled DM Sans and Instrument Serif include their licences under static.
