# Project Scope Matrix — David Jemilohun

## AIDA 1145 — Warehouse Inventory Data Pipeline for Improved Inventory Monitoring

| Course | Course outcome or project component | User and decision | Bounded question | Data and permission/source | Method or tool | Evidence/output | How success or quality will be checked | Main limits/risks | Course folder and D2L submission |
|---|---|---|---|---|---|---|---|---|---|
| AIDA 1145 | Design and implement a reproducible data pipeline that identifies warehouse data-quality problems and prepares reliable records for analysis. | Warehouse supervisors, inventory coordinators and warehouse data analysts. The output can help users assess the quality and reliability of warehouse records. | How can a data pipeline identify inventory data errors and prepare reliable records for warehouse monitoring? | Candidate CSV files containing customer, employee, order, order details, product, region and warehouse information. Original source and licence/permission must be verified before final use. | Python, CSV processing, data validation, cleaning, duplicate detection, automated testing and documented reporting. | Pipeline code, source inventory, clean dataset, rejected-record output, quality report, data dictionary, lineage notes, test evidence and run instructions. | Verify required fields, data types, missing values, duplicate rules, valid ranges, output structure, error handling and repeatable execution. | Dataset permission is unconfirmed. Candidate data does not appear to include stock-on-hand, reorder levels or inventory movements. Some inconsistent values require investigation before correction. | `courses/AIDA-1145/`; submit the required final package through the current AIDA 1145 D2L assignment. |

## Shared Project Context

- **Working project title:** Warehouse Inventory Data Pipeline for Improved Inventory Monitoring.
- **Shared practical problem:** Warehouse data-quality issues can reduce the reliability of reports and make operational decisions more difficult.
- **Project boundary:** A small, permitted warehouse-related dataset processed through a reproducible Python pipeline.
- **What is outside scope:** A complete warehouse management system, live warehouse integration, automatic purchasing and unsupported claims about actual stock availability.
- **Shared inputs:** Candidate warehouse-related CSV files. Their original source and permission must be confirmed before final use.
- **Integration point:** The pipeline will connect data ingestion, validation, cleaning, duplicate detection, error handling and analysis-ready output generation.
- **Completion by December 7, 2026:** A documented and tested Python pipeline, analysis-ready output, data-quality evidence, reproducibility instructions and presentation materials.

## Feedback and Changes

| Date | Course | Feedback received | What I will do next |
|---|---|---|---|
| December 1, 2026 | AIDA 1145 | Initial project planning identified the need to verify dataset permission and confirm whether the available data supports inventory monitoring. | Document the data source, inspect available fields, confirm permission and select suitable validation rules before final pipeline implementation. |

## Scope Management

The approved proposal remains the foundation of this project. Any major change to the research question or expected result will be discussed with the instructor before proceeding.

Changes to the dataset, method, project boundary or expected evidence will be documented and saved in Git.