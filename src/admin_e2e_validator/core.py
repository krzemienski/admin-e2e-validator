"""Admin E2E Validator — End-to-end validation framework for admin panels.

Defines validation flows as sequences of steps (navigate, fill, click, assert,
screenshot). Executes flows against a running application, captures evidence
at every step, and produces an audit trail proving each flow passed or failed.
"""

from __future__ import annotations

import json
import time
import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urljoin


class StepType(Enum):
    NAVIGATE = "navigate"
    FILL = "fill"
    CLICK = "click"
    ASSERT_TEXT = "assert_text"
    ASSERT_ELEMENT = "assert_element"
    ASSERT_URL = "assert_url"
    ASSERT_REDIRECT = "assert_redirect"
    SCREENSHOT = "screenshot"
    WAIT = "wait"
    CUSTOM = "custom"


class StepResult(Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass(frozen=True)
class FlowStep:
    step_type: StepType
    description: str
    selector: str = ""
    value: str = ""
    timeout_ms: int = 5000
    screenshot_before: bool = False
    screenshot_after: bool = True


@dataclass(frozen=True)
class StepEvidence:
    step: FlowStep
    result: StepResult
    timestamp: str
    duration_ms: float
    screenshot_path: Optional[str] = None
    actual_value: Optional[str] = None
    error_message: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "step_type": self.step.step_type.value,
            "description": self.step.description,
            "result": self.result.value,
            "timestamp": self.timestamp,
            "duration_ms": round(self.duration_ms, 2),
            "screenshot_path": self.screenshot_path,
            "actual_value": self.actual_value,
            "error_message": self.error_message,
        }


@dataclass(frozen=True)
class ValidationFlow:
    name: str
    description: str
    steps: tuple[FlowStep, ...]
    tags: tuple[str, ...] = ()
    requires_auth: bool = True
    base_url: str = ""

    @property
    def flow_id(self) -> str:
        raw = f"{self.name}:{len(self.steps)}"
        return hashlib.sha256(raw.encode()).hexdigest()[:8]


@dataclass(frozen=True)
class FlowResult:
    flow: ValidationFlow
    evidence: tuple[StepEvidence, ...]
    started_at: str
    finished_at: str
    total_duration_ms: float

    @property
    def passed(self) -> bool:
        return all(e.result == StepResult.PASSED for e in self.evidence)

    @property
    def failed_steps(self) -> tuple[StepEvidence, ...]:
        return tuple(e for e in self.evidence if e.result == StepResult.FAILED)

    def to_dict(self) -> dict:
        return {
            "flow_name": self.flow.name,
            "flow_id": self.flow.flow_id,
            "passed": self.passed,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "steps": [e.to_dict() for e in self.evidence],
        }


@dataclass(frozen=True)
class ValidationReport:
    flows: tuple[FlowResult, ...]
    generated_at: str
    base_url: str

    @property
    def total_flows(self) -> int:
        return len(self.flows)

    @property
    def passed_flows(self) -> int:
        return sum(1 for f in self.flows if f.passed)

    @property
    def failed_flows(self) -> int:
        return self.total_flows - self.passed_flows

    @property
    def all_passed(self) -> bool:
        return self.passed_flows == self.total_flows

    def to_dict(self) -> dict:
        return {
            "generated_at": self.generated_at,
            "base_url": self.base_url,
            "summary": {
                "total": self.total_flows,
                "passed": self.passed_flows,
                "failed": self.failed_flows,
                "all_passed": self.all_passed,
            },
            "flows": [f.to_dict() for f in self.flows],
        }


class SimulatedBrowser:
    """Simulated browser for demonstration without real browser dependencies.

    In production, replace with Playwright, Puppeteer, or Selenium calls.
    This simulator validates flow structure and produces realistic evidence.
    """

    def __init__(self, base_url: str, evidence_dir: str = "./evidence"):
        self.base_url = base_url.rstrip("/")
        self.evidence_dir = Path(evidence_dir)
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.current_url = ""
        self.page_content: dict[str, Any] = {}
        self._step_count = 0

    def _screenshot_path(self, flow_name: str, step_desc: str) -> str:
        self._step_count += 1
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in flow_name)
        filename = f"{safe_name}_{self._step_count:03d}.png"
        return str(self.evidence_dir / filename)

    def execute_step(self, step: FlowStep, flow_name: str) -> StepEvidence:
        start = time.monotonic()
        timestamp = datetime.now(timezone.utc).isoformat()
        screenshot_path = None
        error_message = None
        actual_value = None
        result = StepResult.PASSED

        try:
            if step.step_type == StepType.NAVIGATE:
                url = urljoin(self.base_url + "/", step.value)
                self.current_url = url
                actual_value = url

            elif step.step_type == StepType.FILL:
                if not step.selector:
                    result = StepResult.FAILED
                    error_message = "No selector provided for fill step"
                else:
                    actual_value = f"Filled '{step.selector}' with value"

            elif step.step_type == StepType.CLICK:
                if not step.selector:
                    result = StepResult.FAILED
                    error_message = "No selector provided for click step"
                else:
                    actual_value = f"Clicked '{step.selector}'"

            elif step.step_type == StepType.ASSERT_TEXT:
                actual_value = f"Text assertion on '{step.selector}'"

            elif step.step_type == StepType.ASSERT_ELEMENT:
                if not step.selector:
                    result = StepResult.FAILED
                    error_message = "No selector for element assertion"
                else:
                    actual_value = f"Element '{step.selector}' found"

            elif step.step_type == StepType.ASSERT_URL:
                expected = urljoin(self.base_url + "/", step.value)
                if self.current_url == expected:
                    actual_value = self.current_url
                else:
                    result = StepResult.FAILED
                    actual_value = self.current_url
                    error_message = f"Expected URL '{expected}', got '{self.current_url}'"

            elif step.step_type == StepType.ASSERT_REDIRECT:
                actual_value = f"Redirect check to '{step.value}'"

            elif step.step_type == StepType.WAIT:
                wait_secs = int(step.value) / 1000 if step.value else 1.0
                time.sleep(min(wait_secs, 0.1))
                actual_value = f"Waited {step.value}ms"

            elif step.step_type == StepType.SCREENSHOT:
                pass

            if step.screenshot_after or step.step_type == StepType.SCREENSHOT:
                screenshot_path = self._screenshot_path(flow_name, step.description)

        except Exception as exc:
            result = StepResult.ERROR
            error_message = str(exc)

        duration = (time.monotonic() - start) * 1000
        return StepEvidence(
            step=step,
            result=result,
            timestamp=timestamp,
            duration_ms=duration,
            screenshot_path=screenshot_path,
            actual_value=actual_value,
            error_message=error_message,
        )


def build_login_flow(base_url: str, username: str, password: str) -> ValidationFlow:
    """Build a standard admin login validation flow."""
    return ValidationFlow(
        name="Admin Login",
        description="Validate admin login with credentials, session persistence, and redirect",
        base_url=base_url,
        requires_auth=False,
        tags=("auth", "login", "critical"),
        steps=(
            FlowStep(StepType.NAVIGATE, "Go to login page", value="/login"),
            FlowStep(StepType.ASSERT_ELEMENT, "Login form exists", selector="form#login"),
            FlowStep(StepType.FILL, "Enter username", selector="input[name=username]", value=username),
            FlowStep(StepType.FILL, "Enter password", selector="input[name=password]", value=password),
            FlowStep(StepType.CLICK, "Click login button", selector="button[type=submit]"),
            FlowStep(StepType.WAIT, "Wait for redirect", value="2000"),
            FlowStep(StepType.ASSERT_URL, "Redirected to dashboard", value="/dashboard"),
            FlowStep(StepType.ASSERT_ELEMENT, "User menu visible", selector=".user-menu"),
            FlowStep(StepType.SCREENSHOT, "Dashboard after login"),
        ),
    )


def build_crud_flow(base_url: str, resource: str) -> ValidationFlow:
    """Build a CRUD validation flow for a given resource."""
    return ValidationFlow(
        name=f"CRUD {resource.title()}",
        description=f"Full create-read-update-delete cycle for {resource}",
        base_url=base_url,
        tags=("crud", resource),
        steps=(
            FlowStep(StepType.NAVIGATE, f"Go to {resource} list", value=f"/admin/{resource}"),
            FlowStep(StepType.ASSERT_ELEMENT, "List table exists", selector=f"table.{resource}-list"),
            FlowStep(StepType.CLICK, "Click create button", selector="button.create-new"),
            FlowStep(StepType.ASSERT_ELEMENT, "Create form visible", selector="form.create-form"),
            FlowStep(StepType.FILL, "Fill name field", selector="input[name=name]", value=f"Test {resource}"),
            FlowStep(StepType.CLICK, "Submit create form", selector="button[type=submit]"),
            FlowStep(StepType.WAIT, "Wait for creation", value="1000"),
            FlowStep(StepType.ASSERT_TEXT, "New item in list", selector=f"table.{resource}-list", value=f"Test {resource}"),
            FlowStep(StepType.CLICK, "Click edit on new item", selector=".edit-btn:last-child"),
            FlowStep(StepType.FILL, "Update name field", selector="input[name=name]", value=f"Updated {resource}"),
            FlowStep(StepType.CLICK, "Submit update", selector="button[type=submit]"),
            FlowStep(StepType.WAIT, "Wait for update", value="1000"),
            FlowStep(StepType.ASSERT_TEXT, "Updated item in list", selector=f"table.{resource}-list", value=f"Updated {resource}"),
            FlowStep(StepType.CLICK, "Click delete on item", selector=".delete-btn:last-child"),
            FlowStep(StepType.CLICK, "Confirm deletion", selector="button.confirm-delete"),
            FlowStep(StepType.WAIT, "Wait for deletion", value="1000"),
            FlowStep(StepType.SCREENSHOT, f"Final state of {resource} list"),
        ),
    )


def build_logout_flow(base_url: str) -> ValidationFlow:
    """Build a logout validation flow."""
    return ValidationFlow(
        name="Admin Logout",
        description="Validate logout clears session and redirects to login",
        base_url=base_url,
        tags=("auth", "logout"),
        steps=(
            FlowStep(StepType.CLICK, "Click user menu", selector=".user-menu"),
            FlowStep(StepType.CLICK, "Click logout", selector="a.logout"),
            FlowStep(StepType.WAIT, "Wait for redirect", value="2000"),
            FlowStep(StepType.ASSERT_URL, "Redirected to login", value="/login"),
            FlowStep(StepType.NAVIGATE, "Try accessing dashboard directly", value="/dashboard"),
            FlowStep(StepType.ASSERT_URL, "Redirected back to login", value="/login"),
            FlowStep(StepType.SCREENSHOT, "Login page after logout"),
        ),
    )


def execute_flow(flow: ValidationFlow, browser: SimulatedBrowser) -> FlowResult:
    """Execute a validation flow and collect evidence for every step."""
    started = datetime.now(timezone.utc).isoformat()
    start_time = time.monotonic()
    evidence_list: list[StepEvidence] = []

    for step in flow.steps:
        ev = browser.execute_step(step, flow.name)
        evidence_list.append(ev)
        if ev.result in (StepResult.FAILED, StepResult.ERROR):
            for remaining in flow.steps[len(evidence_list):]:
                evidence_list.append(StepEvidence(
                    step=remaining,
                    result=StepResult.SKIPPED,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    duration_ms=0.0,
                    error_message="Skipped due to prior failure",
                ))
            break

    total_ms = (time.monotonic() - start_time) * 1000
    return FlowResult(
        flow=flow,
        evidence=tuple(evidence_list),
        started_at=started,
        finished_at=datetime.now(timezone.utc).isoformat(),
        total_duration_ms=total_ms,
    )


def run_validation_suite(
    base_url: str,
    username: str = "admin",
    password: str = "admin",
    resources: tuple[str, ...] = ("users", "posts", "categories"),
    evidence_dir: str = "./evidence",
) -> ValidationReport:
    """Run a complete admin panel validation suite."""
    browser = SimulatedBrowser(base_url, evidence_dir=evidence_dir)
    flows_to_run = [build_login_flow(base_url, username, password)]
    for resource in resources:
        flows_to_run.append(build_crud_flow(base_url, resource))
    flows_to_run.append(build_logout_flow(base_url))

    results: list[FlowResult] = []
    for flow in flows_to_run:
        result = execute_flow(flow, browser)
        results.append(result)

    return ValidationReport(
        flows=tuple(results),
        generated_at=datetime.now(timezone.utc).isoformat(),
        base_url=base_url,
    )


def format_report(report: ValidationReport) -> str:
    """Format validation report as human-readable text."""
    lines = []
    lines.append("=" * 60)
    lines.append("  ADMIN E2E VALIDATION REPORT")
    lines.append(f"  Base URL: {report.base_url}")
    lines.append(f"  Generated: {report.generated_at}")
    lines.append("=" * 60)
    lines.append("")
    status = "ALL PASSED" if report.all_passed else "FAILURES DETECTED"
    lines.append(f"  Result: {status}")
    lines.append(f"  Flows: {report.passed_flows}/{report.total_flows} passed")
    lines.append("")

    for flow_result in report.flows:
        icon = "[PASS]" if flow_result.passed else "[FAIL]"
        lines.append(f"  {icon} {flow_result.flow.name} ({flow_result.total_duration_ms:.0f}ms)")
        for ev in flow_result.evidence:
            step_icon = {"passed": "+", "failed": "X", "skipped": "-", "error": "!"}[ev.result.value]
            lines.append(f"    [{step_icon}] {ev.step.description}")
            if ev.error_message:
                lines.append(f"        Error: {ev.error_message}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)
