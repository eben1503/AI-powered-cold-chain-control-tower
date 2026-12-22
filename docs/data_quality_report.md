# Data Quality Report

Run: 2026-12-22 14:00

| Check | Result | Bad rows |
|---|---|---|
| Shipments point to a valid product, carrier and lane | PASS | 0 |
| Every child table points to an existing shipment | PASS | 0 |
| Pallets, quantity and value are positive | PASS | 0 |
| Delivery date exists only for delivered shipments | PASS | 0 |
| Delivery is never before ship date | PASS | 0 |
| No duplicate temperature readings | PASS | 0 |
| Temperature and humidity are physically plausible | PASS | 0 |
| Excursions have a valid time window and duration | PASS | 0 |
| Excursion severity uses allowed values | PASS | 0 |
| Recovered amount never exceeds claimed amount | PASS | 0 |
| Settled or rejected claims have a closed date | PASS | 0 |
| Claims exist only for shipments with a major or critical excursion | PASS | 0 |
| Reconciliation: out-of-range readings always have an excursion record | PASS | 0 |
