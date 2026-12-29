"""The checks, each with a weight, a verdict and a hint when it fails."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .api import GitHub

README_PATHS = ("README.md", "README.rst", "README.txt", "README")
TEST_DIRS = ("tests", "test", "__tests__", "spec")
TEST_GLOBS = ("test_", "_test.", ".test.", ".spec.")


@dataclass
class Check:
    key: str
    label: str
    weight: int
    passed: bool
    hint: str = ""

    @property
    def points(self) -> int:
        return self.weight if self.passed else 0


@dataclass
class Report:
    full_name: str
    html_url: str
    stars: int
    checks: list[Check] = field(default_factory=list)

    @property
    def score(self) -> int:
        return sum(check.points for check in self.checks)

    @property
    def max_score(self) -> int:
        return sum(check.weight for check in self.checks)

    @property
    def failing(self) -> list[Check]:
        return [check for check in self.checks if not check.passed]


def parse_repository(value: str) -> str:
    """Accept 'owner/name' or any github.com URL and return 'owner/name'."""
    text = value.strip()
    for prefix in ("https://", "http://"):
        if text.startswith(prefix):
            text = text[len(prefix) :]
    if text.startswith("github.com/"):
        text = text[len("github.com/") :]
    text = text.strip("/")
    if text.endswith(".git"):
        text = text[: -len(".git")]
    parts = [part for part in text.split("/") if part]
    if len(parts) < 2:
        raise ValueError("expected a repository like owner/name or a github.com URL")
    return f"{parts[0]}/{parts[1]}"


def _has_test_files(client: GitHub, full_name: str) -> bool:
    for directory in TEST_DIRS:
        status, body = client.get(f"/repos/{full_name}/contents/{directory}")
        if status != 200 or not isinstance(body, list):
            continue
        for entry in body:
            name = str(entry.get("name", ""))
            if entry.get("type") == "file" and (
                name.startswith("test") or ".test." in name or "_test." in name
            ):
                return True
    status, body = client.get(f"/repos/{full_name}/contents")
    if status == 200 and isinstance(body, list):
        for entry in body:
            name = str(entry.get("name", ""))
            if any(marker in name for marker in TEST_GLOBS):
                return True
    return False


def analyse(client: GitHub, full_name: str) -> Report:
    status, repo = client.get(f"/repos/{full_name}")
    if status != 200 or not isinstance(repo, dict):
        raise ValueError(f"{full_name} was not found on GitHub")

    checks: list[Check] = []

    description = (repo.get("description") or "").strip()
    checks.append(
        Check(
            "description",
            "has a description",
            10,
            bool(description),
            "Add a one-line description: it is the first thing people read.",
        )
    )

    has_readme = any(
        client.exists(f"/repos/{full_name}/contents/{path}") for path in README_PATHS
    )
    checks.append(
        Check(
            "readme",
            "has a README",
            20,
            has_readme,
            "Write a README: what it does, how to install it, how to use it.",
        )
    )

    license_info = repo.get("license") or {}
    checks.append(
        Check(
            "license",
            "has a license",
            10,
            bool(license_info.get("spdx_id")),
            "Add a license so others know what they may do with the code.",
        )
    )

    topics = repo.get("topics") or []
    checks.append(
        Check(
            "topics",
            "has topics",
            10,
            len(topics) >= 3,
            "Add at least three topics so the project can be found.",
        )
    )

    has_tests = _has_test_files(client, full_name)
    checks.append(
        Check(
            "tests",
            "has tests",
            15,
            has_tests,
            "Add a few tests: they show the code is meant to work.",
        )
    )

    has_ci = client.exists(f"/repos/{full_name}/contents/.github/workflows")
    checks.append(
        Check(
            "ci",
            "runs CI",
            15,
            has_ci,
            "Add a GitHub Actions workflow so every push is checked.",
        )
    )

    status, releases = client.get(f"/repos/{full_name}/releases?per_page=1")
    has_release = status == 200 and isinstance(releases, list) and len(releases) > 0
    checks.append(
        Check(
            "releases",
            "has a release",
            10,
            has_release,
            "Tag a version and publish a release when something works.",
        )
    )

    pushed_at = repo.get("pushed_at") or ""
    maintained = False
    if pushed_at:
        try:
            pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
            maintained = datetime.now(timezone.utc) - pushed < timedelta(days=365)
        except ValueError:
            maintained = False
    checks.append(
        Check(
            "maintained",
            "pushed in the last year",
            10,
            maintained,
            "Push your latest work: an untouched repository looks abandoned.",
        )
    )

    return Report(
        full_name=repo.get("full_name", full_name),
        html_url=repo.get("html_url", f"https://github.com/{full_name}"),
        stars=int(repo.get("stargazers_count") or 0),
        checks=checks,
    )
