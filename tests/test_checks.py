import unittest
from unittest import mock

from repo_check.api import GitHub
from repo_check.checks import Check, Report, analyse, parse_repository


class ParseRepositoryTest(unittest.TestCase):
    def test_owner_and_name(self):
        self.assertEqual(parse_repository("auxdev2/renpy-desktop"), "auxdev2/renpy-desktop")

    def test_full_url(self):
        self.assertEqual(
            parse_repository("https://github.com/auxdev2/renpy-desktop"),
            "auxdev2/renpy-desktop",
        )

    def test_trailing_slash_and_git_suffix(self):
        self.assertEqual(
            parse_repository("https://github.com/auxdev2/renpy-desktop.git/"),
            "auxdev2/renpy-desktop",
        )

    def test_extra_path_is_ignored(self):
        self.assertEqual(
            parse_repository("github.com/auxdev2/renpy-desktop/tree/main/src"),
            "auxdev2/renpy-desktop",
        )

    def test_rejects_bare_name(self):
        with self.assertRaises(ValueError):
            parse_repository("renpy-desktop")


class ScoringTest(unittest.TestCase):
    def test_points_follow_the_verdict(self):
        self.assertEqual(Check("a", "a", 10, True).points, 10)
        self.assertEqual(Check("b", "b", 10, False).points, 0)

    def test_report_sums_checks(self):
        report = Report(
            full_name="x/y",
            html_url="https://github.com/x/y",
            stars=0,
            checks=[Check("a", "a", 20, True), Check("b", "b", 10, False)],
        )
        self.assertEqual(report.score, 20)
        self.assertEqual(report.max_score, 30)
        self.assertEqual([check.key for check in report.failing], ["b"])


def fake_client(repo, existing=(), contents=None, releases=()):
    client = mock.Mock(spec=GitHub)
    contents = contents or {}

    def get(path):
        if path.endswith("/contents"):
            return 200, contents.get("root", [])
        for prefix, body in contents.items():
            if prefix != "root" and path.endswith(prefix):
                return 200, body
        if path.endswith("/releases?per_page=1"):
            return 200, list(releases)
        if path.endswith("/readme"):
            return (200, {}) if "readme" in existing else (404, None)
        return (200, repo)

    client.get.side_effect = get
    client.exists.side_effect = lambda path: path.rsplit("/", 1)[-1] in existing
    return client


class AnalyseTest(unittest.TestCase):
    def test_a_complete_repository_scores_full_marks(self):
        repo = {
            "full_name": "x/y",
            "html_url": "https://github.com/x/y",
            "description": "does a thing",
            "license": {"spdx_id": "MIT"},
            "topics": ["cli", "python", "tools"],
            "stargazers_count": 3,
            "pushed_at": "2999-01-01T00:00:00Z",
        }
        client = fake_client(
            repo,
            existing={"README.md", "workflows"},
            contents={"tests": [{"name": "test_one.py", "type": "file"}]},
            releases=[{"tag_name": "v1"}],
        )
        report = analyse(client, "x/y")
        self.assertEqual(report.score, report.max_score)
        self.assertEqual(report.failing, [])

    def test_an_empty_repository_loses_points_and_keeps_hints(self):
        repo = {
            "full_name": "x/y",
            "html_url": "https://github.com/x/y",
            "description": "",
            "license": None,
            "topics": [],
            "stargazers_count": 0,
            "pushed_at": "2001-01-01T00:00:00Z",
        }
        report = analyse(fake_client(repo), "x/y")
        self.assertLess(report.score, report.max_score)
        self.assertTrue(all(check.hint for check in report.failing))

    def test_missing_repository_is_an_error(self):
        client = mock.Mock(spec=GitHub)
        client.get.return_value = (404, None)
        with self.assertRaises(ValueError):
            analyse(client, "x/nope")


if __name__ == "__main__":
    unittest.main()
