# Job Discovery Workflow

## Overview

The Job Discovery Workflow is responsible for automatically discovering Dataproc jobs across Google Cloud projects and analyzing them for potential Spark version upgrades. This workflow is implemented primarily in the `DataprocService` class.

## Workflow Steps

### 1. Project and Region Scanning

**Implementation**: `DataprocService.discover_jobs()`

The system scans specified GCP projects and regions to find Dataproc jobs:

```python
# Scan multiple projects and regions
projects = ["analytics-prod", "ml-platform", "data-warehouse"]
regions = ["us-central1", "us-east1", "europe-west1"]

for project_id in projects:
    for region in regions:
        jobs = await dataproc_service.discover_jobs(project_id, region)
