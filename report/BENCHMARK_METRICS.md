# Benchmark Metrics

## 1. Overview

This document describes the performance metrics used to evaluate MongoDB indexing strategies in the project.

The metrics focus on query execution efficiency, database resource usage, write performance, and index storage overhead.

## 2. Query Performance Metrics

### 2.1 Query Execution Time

Measures the time required to execute a database query.

It is used to compare query response performance across different indexing scenarios.

### 2.2 Documents Examined

MongoDB's `totalDocsExamined` statistic indicates the total number of documents examined during query execution.

A lower number may indicate more efficient document retrieval.

### 2.3 Index Keys Examined

MongoDB's `totalKeysExamined` statistic indicates the number of index keys examined during query execution.

This metric helps evaluate how effectively an index supports a query.

### 2.4 Documents Returned

MongoDB's `nReturned` statistic indicates the number of documents returned by a query.

It provides context when comparing query execution statistics across different scenarios.

## 3. Write Performance Metrics

Write performance evaluates the overhead introduced by maintaining indexes during database write operations.

Possible measurements include:

- Write execution time.
- Write throughput.

These measurements help identify the trade-off between improving read performance and maintaining indexes during write operations.

## 4. Index Storage Metrics

Index size measures the storage space occupied by indexes in MongoDB.

This metric helps evaluate the storage overhead associated with different indexing configurations.

## 5. Comparison Across Experimental Scenarios

The metrics will be collected and compared across the four experimental scenarios:

- S1: No additional indexes.
- S2: Single-field indexes.
- S3: Manual ESR indexes.
- S4: Recommender-generated indexes.

The results will be used to analyse query efficiency, write overhead, and index storage requirements.

## 6. Measurement Considerations

To support fair comparisons, the experiment uses a shared configuration for repetitions, warm-up operations, dataset sizes, and workload settings.

The benchmark implementation will determine the exact measurement procedures and aggregation methods used for the final results.