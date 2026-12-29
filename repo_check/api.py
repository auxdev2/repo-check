"""A very small GitHub REST client built on the standard library."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

API_ROOT = "https://api.github.com"
USER_AGENT = "repo-check"


class GitHubError(Exception):
    """Raised when the GitHub API answers with something we cannot use."""


class GitHub:
    def __init__(self, token: str | None = None, timeout: float = 15.0) -> None:
        self.token = token or os.environ.get("GITHUB_TOKEN") or None
        self.timeout = timeout

    def get(self, path: str) -> tuple[int, object | None]:
        """Return (status, decoded body). 404 is a normal answer, not an error."""
        request = urllib.request.Request(
            f"{API_ROOT}{path}",
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": USER_AGENT,
                **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.status, json.loads(response.read() or b"null")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return 404, None
            if error.code in (403, 429):
                remaining = error.headers.get("X-RateLimit-Remaining")
                if remaining == "0":
                    raise GitHubError(
                        "GitHub rate limit reached. Wait a few minutes or pass --token."
                    ) from error
            raise GitHubError(f"GitHub answered {error.code} for {path}") from error
        except urllib.error.URLError as error:
            raise GitHubError(f"cannot reach GitHub: {error.reason}") from error
        except json.JSONDecodeError as error:
            raise GitHubError(f"GitHub returned invalid JSON for {path}") from error

    def exists(self, path: str) -> bool:
        status, _ = self.get(path)
        return status == 200
