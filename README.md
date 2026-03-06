# Admin E2E Validator

End-to-end validation framework for admin panels with evidence capture at every step. Defines flows as step sequences (navigate, fill, click, assert, screenshot) and produces audit trails proving each flow passed or failed.

## Quick Start

```bash
pip install -e .
admin-validator http://localhost:3000 --resources users posts categories
admin-validator http://localhost:3000 --format json --evidence-dir ./evidence
```

## Architecture

```mermaid
graph TD
    A[Flow Definition] --> B[Flow Executor]
    B --> C[Step 1: Navigate]
    C --> D[Step 2: Assert]
    D --> E[Step 3: Fill/Click]
    E --> F[Step N: Screenshot]
    F --> G{All Steps Pass?}
    G -->|Yes| H[Flow PASS]
    G -->|No| I[Flow FAIL + Skip Remaining]
    H & I --> J[ValidationReport]
    J --> K[Evidence Directory]
    J --> L[Text/JSON Report]
```

## Usage

```python
from admin_e2e_validator.core import run_validation_suite, format_report

report = run_validation_suite(
    base_url="http://localhost:3000",
    resources=("users", "posts"),
)
print(format_report(report))
```

## Built-in Flows

- **Login**: Navigate to login, fill credentials, assert redirect to dashboard
- **CRUD**: Create, read, update, delete cycle for each resource
- **Logout**: Logout, verify redirect, verify session cleared

## Part of Agentic Development Series

Post 53 of "Agentic Development: 21 Lessons from 8,481 AI Coding Sessions" by Nick Krzemienski.
