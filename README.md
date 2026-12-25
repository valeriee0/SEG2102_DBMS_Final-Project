# Workload-Aware Automatic Index Recommendation for MongoDB

## 1. Project Overview

This project develops and evaluates a workload-aware automatic index recommendation system for MongoDB.

The system analyses a predefined query workload, identifies potential index candidates, evaluates their relevance, and recommends indexes within a specified index budget.

The project compares four indexing scenarios to evaluate query performance, index storage, and write performance across different dataset sizes.

## 2. Project Objectives

The main objectives are to:

1. Analyse MongoDB query workloads to identify frequently accessed fields and query patterns.
2. Generate and evaluate candidate indexes based on query characteristics.
3. Recommend indexes within a configurable index budget.
4. Compare automatic index recommendations against alternative indexing strategies.
5. Evaluate performance using query latency, documents examined, index storage, and write throughput.

## 3. Repository Structure

```text
SEG2102_DBMS_Final-Project/
│
├── benchmarks/
│   ├── benchmark_runner.py
│   ├── queries.py
│   └── validate_dataset.py
│
├── data/
│   ├── DATA_DICTIONARY.md
│   ├── DATA_VALIDATION.md
│   └── generate_data.py
│
├── figures/
│   └── fig1_methodology_pipeline.png
│
├── report/
│   ├── BENCHMARK_METRICS.md
│   └── METHODOLOGY_OUTLINE.md
│
├── results/
│   ├── 500k/
│   ├── analysis/
│   ├── figures_100k/
│   ├── figures_500k/
│   ├── figures_comparison/
│   ├── benchmark_details.csv
│   ├── benchmark_details_100k.csv
│   ├── benchmark_summary.csv
│   ├── benchmark_summary_100k.csv
│   ├── recommended_k5.json
│   ├── recommended_k5_100k.json
│   ├── scoring_log_k5.csv
│   └── scoring_log_k5_100k.csv
│
├── screenshots/
│   └── Prototype and development screenshots
│
├── scripts/
│   ├── analyse_benchmark_details.py
│   ├── plot_comparison.py
│   ├── plot_results.py
│   └── practice_setup.py
│
├── src/
│   ├── candidate_generator.py
│   ├── profiler_reader.py
│   ├── query_analyser.py
│   ├── recommender.py
│   ├── run_recommender.py
│   ├── scorer.py
│   └── selector.py
│
├── config.py
├── requirements.txt
├── MongoDB.ipynb
└── README.md
```

## 4. Technologies and Environment

- Python 3.13.17
- MongoDB Server 8.3.18
- PyMongo 4.20.3
- Pandas 3.1.2
- NumPy 2.5.5
- Matplotlib 3.11.2
- Faker 40.83.0

The experiments were conducted on:

- Operating System: Windows 11
- Processor: Intel Core i7-13620H
- CPU: 10 cores / 16 logical processors
- Installed RAM: 31.6 GB

## 5. Experimental Configuration

The experiments use two dataset sizes:

| Parameter | Configuration |
|---|---:|
| Dataset sizes | 100,000 and 500,000 documents |
| Random seed | 42 |
| Index budget (K) | 5 |
| Benchmark repetitions | 5 |
| Warm-up reads | 50 |
| Query patterns | 8 |
| Query executions per scenario | 80 |

The benchmark workload contains eight query patterns involving equality filters, range conditions, compound filters, and sorting operations.

### Experimental Scenarios

| Scenario | Description |
|---|---|
| S1_no_index | Baseline without additional indexes |
| S2_single_field | Single-field indexing strategy |
| S3_manual_ESR | Manually designed compound indexes following the ESR guideline |
| S4_recommender | Indexes automatically selected by the proposed recommender |

The `_id_` index is retained by MongoDB. Reported index counts exclude this default index, while index storage measurements include it.

## 6. Installation and Setup

### Prerequisites

1. Install Python 3.13 or a compatible version.
2. Install MongoDB Community Server.
3. Ensure the MongoDB service is running.
4. Clone or download this repository.

### Create a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install -r requirements.txt
```

Verify the installation:

```powershell
python -m pip check
```

## 7. Running the Experiments

**Important:** The experiment and benchmark scripts should use isolated practice databases and collections. Do not reset or benchmark the main experiment dataset.

### Experiment A: 100,000 Documents

Create the practice dataset:

```powershell
python -m scripts.practice_setup --doc-count 100000
```

Run the index recommender:

```powershell
python -m src.run_recommender --db indexlab_practice --coll practice_orders
```

Run the benchmark:

```powershell
python -m benchmarks.benchmark_runner
```

The benchmark generates summary and detailed result files in the `results/` directory.

The preserved 100K outputs are:

- `benchmark_summary_100k.csv`
- `benchmark_details_100k.csv`
- `recommended_k5_100k.json`
- `scoring_log_k5_100k.csv`

### Experiment B: 500,000 Documents

Create a separate practice dataset:

```powershell
python -m scripts.practice_setup --practice-db indexlab_practice_500k --practice-coll practice_orders_500k --orders-test-coll orders_test_500k --doc-count 500000
```

Run the recommender:

```powershell
python -m src.run_recommender --db indexlab_practice_500k --coll practice_orders_500k --out-dir results/500k
```

Run the benchmark:

```powershell
python -m benchmarks.benchmark_runner --db indexlab_practice_500k --coll practice_orders_500k --recommender-json results/500k/recommended_k5.json --allow-non-practice
```

The benchmark runner writes its summary and detail files to the configured output locations in the project. Preserve the 500K outputs separately under `results/500k/` after the run.

**Note:** The `--allow-non-practice` flag is required for the separately named 500K practice database. Only use it with the intended isolated practice database.

### Safety Notes

- `practice_setup.py` uses a non-destructive setup by default.
- The `--reset` option explicitly drops and recreates the targeted practice collections and profiler log.
- Never use `--reset` against the main experiment database or collection.
- The benchmark runner includes a database safety check. Do not bypass it for the main dataset.

## 8. Benchmark Metrics

The system evaluates performance using the following metrics:

| Metric | Description |
|---|---|
| Mean latency | Average query execution latency |
| Median latency | Median query execution latency |
| Documents examined | Average number of documents examined |
| Index count | Number of additional indexes |
| Index size | Total index storage size |
| Write throughput | Number of documents inserted per second during the write benchmark |

Query latency is measured from the client side and includes result fetching.

The write benchmark measures insert throughput using a separate temporary collection. It does not measure update or delete performance.

## 9. Experimental Results

### 100K Dataset

| Scenario | Index Count | Mean Latency (ms) | Docs Examined | Index Size (MB) |
|---|---:|---:|---:|---:|
| S1_no_index | 0 | 242.42 | 100,000 | 0.97 |
| S2_single_field | 6 | 153.99 | 18,382.40 | 6.31 |
| S3_manual_ESR | 8 | 19.12 | 2,121.09 | 11.32 |
| S4_recommender | 5 | 89.35 | 7,232.64 | 8.52 |

### 500K Dataset

| Scenario | Index Count | Mean Latency (ms) | Docs Examined | Index Size (MB) |
|---|---:|---:|---:|---:|
| S1_no_index | 0 | 1,309.48 | 500,000 | 5.01 |
| S2_single_field | 6 | 995.66 | 91,862.45 | 30.34 |
| S3_manual_ESR | 8 | 92.56 | 10,624.35 | 56.24 |
| S4_recommender | 5 | 463.86 | 33,538.26 | 34.61 |

### Key Observations

- The manual ESR strategy achieved the lowest mean query latency and documents examined in both dataset sizes.
- The automatic recommender improved query performance compared with the no-index baseline.
- The recommender selected five indexes, compared with eight indexes in the manual ESR scenario.
- The recommender used less index storage than the manual ESR strategy in both experiments.
- Performance varied across individual query patterns, indicating that automatic recommendations did not outperform the manual strategy for every query.

These results demonstrate a trade-off between query performance and index resource usage.

## 10. Result Analysis and Visualisation

The following scripts are used for additional analysis and visualisation.

### Analyse benchmark details

```powershell
python -m scripts.analyse_benchmark_details
```

### Generate benchmark plots

```powershell
python -m scripts.plot_results
```

### Generate cross-dataset comparison plots

```powershell
python -m scripts.plot_comparison
```

Generated outputs are organised under:

- `results/analysis/`
- `results/figures_100k/`
- `results/figures_500k/`
- `results/figures_comparison/`

The methodology pipeline diagram is stored separately under `figures/`.

## 11. Supplementary Development Notebook

`MongoDB.ipynb` contains the initial Google Colab-based development workflow, prototype implementation, environment checks, and supporting visualisations.

It is retained as supplementary development documentation. It is not the primary execution workflow for the finalized implementation.

Some notebook cells are specific to Google Colab and may install MongoDB, overwrite files, or use Colab-specific commands. Therefore, users should not run the entire notebook as a substitute for the reproducible Python workflow.

The finalized implementation is maintained in:

- `src/`
- `benchmarks/`
- `scripts/`

## 12. Documentation and Final Report

Additional project documentation is available in the `data/` and `report/` directories.

- `DATA_DICTIONARY.md` describes the dataset fields.
- `DATA_VALIDATION.md` documents dataset validation.
- `METHODOLOGY_OUTLINE.md` contains the experimental methodology outline.
- `BENCHMARK_METRICS.md` documents benchmark metrics and related measurements.

The final academic report is submitted separately through the university submission portal and is not maintained as part of this GitHub repository.

## 13. Project Scope and Limitations

- The experiments evaluate two dataset sizes: 100K and 500K documents.
- The query workload consists of eight predefined query patterns.
- The index recommendation budget is fixed at five for the reported experiments.
- The write benchmark focuses on insert throughput.
- Results are based on five benchmark repetitions.
- No statistical significance testing was performed.

The findings should therefore be interpreted within the scope of the experimental configuration and workload used in this project.
