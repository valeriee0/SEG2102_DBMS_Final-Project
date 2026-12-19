# Dataset Data Dictionary

## 1. Dataset Overview

The project uses a synthetic e-commerce orders dataset generated using Python and stored in MongoDB.

The dataset represents customer orders from a fictional e-commerce platform. It is designed to simulate realistic order records for evaluating MongoDB indexing strategies and query performance.

**Dataset details:**
- Database name: `indexlab`
- Collection name: `orders`
- Initial dataset size: 100,000 documents
- Data source: Synthetically generated using Python
- Storage: MongoDB

## 2. Field Descriptions

| Field Name | Data Type | Example Value | Description |
|---|---|---|---|
| `order_id` | String | `ORD00000001` | Unique identifier assigned to each order. |
| `customer_id` | String | `CUST000001` | Identifier of the customer who placed the order. |
| `status` | String | `paid` | Current status of the order. |
| `category` | String | `electronics` | Product category associated with the order. |
| `country` | String | `Malaysia` | Country associated with the order. |
| `payment_method` | String | `e_wallet` | Payment method used for the order. |
| `price` | Float | `259.90` | Price of the order. |
| `quantity` | Integer | `2` | Quantity of items in the order. |
| `created_at` | Date | `2025-06-15T10:30:00` | Date and time when the order was created. |

## 3. Possible Field Values

| Field Name | Possible Values |
|---|---|
| `status` | `paid`, `pending`, `cancelled`, `shipped` |
| `category` | `electronics`, `clothing`, `home`, `beauty`, `sports`, `books` |
| `country` | `Malaysia`, `Indonesia`, `Singapore`, `Thailand`, `Vietnam` |
| `payment_method` | `card`, `bank_transfer`, `e_wallet`, `cash` |

## 4. Dataset Generation

The dataset is generated programmatically using the Python script `data/generate_data.py`.

The generator uses a fixed random seed to support reproducibility. Each generated document represents an individual e-commerce order.

The dataset contains a mixture of categorical, numerical, and date-related fields to support different query patterns and indexing experiments.

## 5. Purpose in the Experiment

The dataset is used to evaluate how different MongoDB indexing strategies affect query performance.

The fields provide different opportunities for filtering, sorting, and indexing. The dataset will be used across the project's indexing scenarios to maintain consistency during performance comparisons.