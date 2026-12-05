"""Unit tests for website content loading and link rewriting."""

from __future__ import annotations

import os
import re
import sys
import unittest

WEBSITE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if WEBSITE_DIR not in sys.path:
    sys.path.insert(0, WEBSITE_DIR)

from inkua_site import content  # noqa: E402

_MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")


class ContentTests(unittest.TestCase):
    def test_load_projects_excludes_area_level_placeholders(self) -> None:
        projects = content.load_projects()
        slugs = {p["slug"] for p in projects}
        self.assertIn("human-resources-hr-lab", slugs)
        self.assertIn("management-inkua", slugs)
        self.assertNotIn("human-resources", slugs)
        self.assertNotIn("management", slugs)

    def test_load_about_excludes_lowercase_readme(self) -> None:
        pages = content.load_about()
        titles = [p["title"] for p in pages]
        self.assertGreaterEqual(len(pages), 3)
        self.assertNotIn("About InkuA", titles)

    def test_load_news_ignores_readme_and_ai_stubs(self) -> None:
        news = content.load_news()
        for item in news:
            self.assertNotIn(item["slug"], {"readme", "ai"})

    def test_no_unresolved_relative_links_in_rendered_markdown(self) -> None:
        bodies: list[tuple[str, str]] = []
        for project in content.load_projects():
            bodies.append((f"project:{project['slug']}:readme", project["readme"]))
            bodies.append((f"project:{project['slug']}:project_md", project["project_md"]))
        for page in content.load_about():
            bodies.append((f"about:{page['title']}", page["body"]))
        for item in content.load_news():
            bodies.append((f"news:{item['slug']}", item["body"]))

        unresolved: list[tuple[str, str, str]] = []
        for source, body in bodies:
            for label, target in _MD_LINK_RE.findall(body):
                if not target.startswith(("http://", "https://", "mailto:", "tel:", "/", "#")):
                    unresolved.append((source, label, target))

        self.assertEqual(unresolved, [], f"Unresolved relative links found: {unresolved}")

    def test_rewrite_markdown_links_targets(self) -> None:
        source = os.path.join(content.REPO_ROOT, "areas", "human-resources", "README.md")
        sample = (
            "See [HR-Lab](./hr-lab/), [Log](./LOG.md), "
            "[Root](../../README.md), and [GitHub](https://github.com/inkua/inkua)."
        )
        rewritten = content.rewrite_markdown_links(sample, source)
        self.assertIn("[HR-Lab](/projects/human-resources-hr-lab)", rewritten)
        self.assertIn(
            "[Log](https://github.com/inkua/inkua/blob/main/areas/human-resources/LOG.md)",
            rewritten,
        )
        self.assertIn("[Root](https://github.com/inkua/inkua/blob/main/README.md)", rewritten)
        self.assertIn("[GitHub](https://github.com/inkua/inkua)", rewritten)


if __name__ == "__main__":
    unittest.main()
