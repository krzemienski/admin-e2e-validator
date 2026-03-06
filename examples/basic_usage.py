"""Basic usage of the Admin E2E Validator."""

import json
from admin_e2e_validator.core import (
    run_validation_suite,
    format_report,
    build_login_flow,
    build_crud_flow,
    execute_flow,
    SimulatedBrowser,
)

# Run a full admin panel validation suite
report = run_validation_suite(
    base_url="http://localhost:3000",
    username="admin",
    password="secretpass",
    resources=("users", "posts"),
    evidence_dir="./evidence",
)

# Print human-readable report
print(format_report(report))

# Or get structured data
print(f"\nSummary: {report.passed_flows}/{report.total_flows} flows passed")
print(f"All passed: {report.all_passed}")

# Run individual flows
print("\n--- Custom Flow ---")
browser = SimulatedBrowser("http://localhost:3000")
login_flow = build_login_flow("http://localhost:3000", "admin", "admin")
result = execute_flow(login_flow, browser)
print(f"Login flow: {'PASS' if result.passed else 'FAIL'}")
for ev in result.evidence:
    print(f"  [{ev.result.value}] {ev.step.description}")
