# SPECTAR Data Directory Organization

This directory manages the storage, staging, and caching of data for Project SPECTAR.

## Directory Structure
- `raw/`: Symlinks or staging for pristine, immutable raw source datasets (NGAFID, LiU-ICE, EngineFaultDB, Marine Diesel, ALFA).
- `interim/`: Intermediate transformed or resampled data during preprocessing pipelines.
- `processed/`: Production-ready, cleaned, normalized Parquet feature stores for model training and evaluation.
- `synthetic/`: Physically generated, traceable synthetic datasets labeled with provenance tags (`SYNTHETIC_AERO_DIESEL_V1`).
- `manifests/`: JSON metadata catalogs, dataset split definitions, and cryptographic checksums ensuring data integrity.

## Strict Governance
1. No raw dataset file shall be edited in place.
2. Every processed artifact must record its generating script and parameter configuration in a companion manifest.
3. Synthetic datasets must be strictly separated from real flight recordings.
