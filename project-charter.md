# Project Charter

## 1. Project Information

- **Project title:** Warehouse Inventory Data Pipeline for Improved Inventory Monitoring
- **Student:** David Jemilohun
- **Course:** AIDA 1145
- **Proposal status:** Approved as submitted
- **Target completion:** December 7, 2026

## 2. Problem Statement

Warehouse data can contain missing product identifiers, duplicate records, inconsistent values, invalid dates, and incomplete information. These data-quality problems can make warehouse reports less reliable and affect inventory monitoring and operational decisions.

This project will develop a small, reproducible Python data pipeline to identify data-quality problems, process valid records, separate questionable records, and prepare a clearly documented output for analysis.

## 3. Intended Users

The intended users are:

- Warehouse supervisors
- Inventory coordinators
- Warehouse data analysts

These users could use the pipeline's outputs and quality reports to understand data problems and make better-informed decisions about warehouse records.

## 4. Practical Research Question

How can a data pipeline identify inventory data errors and prepare reliable records for warehouse monitoring?

## 5. Proposed Solution

Develop a Python-based data pipeline that:

1. Loads permitted warehouse-related CSV data.
2. Checks required columns and data types.
3. Identifies missing and invalid values.
4. Detects duplicate records using documented rules.
5. Separates valid records from invalid or questionable records.
6. Cleans and transforms records where corrections are justified.
7. Exports analysis-ready data.
8. Produces data-quality summaries and validation reports.

## 6. Project Boundary

The project will focus on a small, manageable warehouse-related dataset and demonstrate a repeatable process for improving data quality.

The work will include data ingestion, validation, cleaning, duplicate detection, error handling, documentation, testing, and output generation.

The dataset source, permission or licence, record definitions, and available fields will be documented before the data is approved for the final pipeline.

## 7. Items Outside Scope

This project will not:

- Build a complete Warehouse Management System.
- Connect to a live company's warehouse database.
- Automatically place purchase orders.
- Process live warehouse transactions.
- Claim to calculate actual stock availability without suitable stock data.
- Use confidential employer, customer, employee, or restricted information without explicit approval.

## 8. Data Sources and Permission

A warehouse-related CSV dataset is being evaluated as a candidate input.

The candidate files include customer, employee, order, order details, product, region, and warehouse information.

Before using these files in the final project, their original source, licence or permission, and suitability must be verified.

The dataset currently inspected does not appear to contain stock-on-hand, reorder-level, or inventory-movement fields. This limitation will be documented, and the project will not make unsupported claims about actual stock levels.

## 9. Course Contribution

AIDA 1145 will contribute the practical data-engineering component of the project through:

- Pipeline planning and design.
- Data inventory and source documentation.
- Data ingestion and transformation.
- Data-quality checks and failure handling.
- Analysis-ready output generation.
- Data dictionary and lineage documentation.
- Testing and reproducibility evidence.
- Responsible-use documentation and final presentation.

## 10. Success Criteria

The project will be considered successful when:

- The permitted source data can be loaded successfully.
- Required fields and data types are checked.
- Missing, invalid, and duplicate records are identified using documented rules.
- Invalid or questionable records are handled appropriately.
- Valid records can be exported into a documented analysis-ready output.
- Data-quality results are reported.
- Tests demonstrate how the pipeline handles normal and problematic inputs.
- Another person can follow the instructions and reproduce the results.

## 11. Risks and Limitations

- Dataset permission or licensing may not be confirmed.
- The available data may not contain all information needed for inventory monitoring.
- Some inconsistent values may require investigation rather than automatic correction.
- Results will depend on the quality and completeness of the permitted source data.

These risks will be documented and considered when interpreting the final results.

## 12. Plan Updates

The project will retain the main question and expected result from the approved proposal. Changes to the dataset, implementation details, or project scope will be documented. Any major change to the research question or expected result will be discussed with the instructor before proceeding.