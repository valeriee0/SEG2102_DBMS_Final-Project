# Dataset Validation Report

## 1. Validation Overview

The synthetic e-commerce orders dataset was validated to confirm its document count, field values, data ranges, and initial indexing configuration.

## 2. Document Count

| Property | Result |
|---|---|
| Database | `indexlab` |
| Collection | `orders` |
| Total Documents | 100,000 |

## 3. Categorical Field Validation

| Field | Observed Values | Count |
|---|---|---:|
| `status` | cancelled, paid, pending, shipped | 4 |
| `category` | beauty, books, clothing, electronics, home, sports | 6 |
| `country` | Indonesia, Malaysia, Singapore, Thailand, Vietnam | 5 |
| `payment_method` | bank_transfer, card, cash, e_wallet | 4 |

## 4. Price Range Validation

| Metric | Observed Value |
|---|---:|
| Minimum Price | 5.00 |
| Maximum Price | 4,999.99 |

## 5. Initial Index Configuration

The collection initially contains only MongoDB's default `_id_` index.

No additional indexes were present during validation.

This configuration establishes the initial baseline for the no-additional-indexes experimental scenario (S1).

## 6. Conclusion

The validation confirmed that the collection contains 100,000 documents and that the observed categorical values and price range are consistent with the expected synthetic dataset configuration.

The dataset is ready for subsequent experimental preparation.