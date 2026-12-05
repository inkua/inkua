"""Content loader for the InkuA website.

The website is a *view* over this repository's own files — there is no CMS and
no database. It reads:

- ``areas/**/PROJECT.md``  -> the project/spaces index
- ``areas/**/README.md``   -> a space's description
- ``about/*.md``           -> institutional pages (fallback: the root README)
- ``news/**/*.md``         -> the news room

Because the source is plain markdown with no YAML frontmatter, the parser
extracts what it can from headings and task lists and degrades gracefully.
"""

from __future__ import annotations

import glob
import os
import re

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GITHUB_REPO_URL = "https://github.com/inkua/inkua"

_IGNORED = {"readme.md", "ai.md"}
_MD_LINK_RE = re.compile(r'(?<!!)\[([^\]]+)\]\(([^)\s]+)(\s+"[^"]*")?\)')


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _space_slug_map() -> dict[str, str]:
    """Map normalized Space directories under areas/<area>/<space> to website slugs."""
    areas_dir = os.path.join(REPO_ROOT, "areas")
    mapping: dict[str, str] = {}
    for project_file in sorted(glob.glob(os.path.join(areas_dir, "**", "PROJECT.md"), recursive=True)):
        space_dir = os.path.dirname(project_file)
        rel = os.path.relpath(space_dir, areas_dir)
        parts = rel.split(os.sep)
        if len(parts) < 2:
            continue
        mapping[os.path.normpath(space_dir)] = rel.replace(os.sep, "-").lower()
    return mapping


def rewrite_markdown_links(
    text: str,
    source_path: str,
    space_slugs: dict[str, str] | None = None,
) -> str:
    """Rewrite repo-relative markdown links so they resolve on inkua.eu."""
    if not text:
        return text
    slug_map = space_slugs if space_slugs is not None else _space_slug_map()
    source_dir = os.path.dirname(os.path.abspath(source_path))

    def _replace(match: re.Match[str]) -> str:
        label, target, title = match.group(1), match.group(2), match.group(3) or ""
        if target.startswith(("http://", "https://", "mailto:", "tel:", "#", "/")):
            return match.group(0)

        path_part, sep, fragment = target.partition("#")
        if not path_part:
            return match.group(0)

        resolved = os.path.normpath(os.path.join(source_dir, path_part))
        try:
            repo_rel = os.path.relpath(resolved, REPO_ROOT)
        except ValueError:
            return match.group(0)
        if repo_rel.startswith(".."):
            return match.group(0)

        frag_suffix = f"#{fragment}" if sep else ""
        if resolved in slug_map:
            new_target = f"/projects/{slug_map[resolved]}{frag_suffix}"
        elif os.path.isdir(resolved):
            rel_posix = "" if repo_rel == "." else repo_rel.replace(os.sep, "/")
            new_target = f"{GITHUB_REPO_URL}/tree/main/{rel_posix}{frag_suffix}" if rel_posix else f"{GITHUB_REPO_URL}{frag_suffix}"
        elif os.path.isfile(resolved):
            rel_posix = repo_rel.replace(os.sep, "/")
            new_target = f"{GITHUB_REPO_URL}/blob/main/{rel_posix}{frag_suffix}"
        else:
            return match.group(0)

        return f"[{label}]({new_target}{title})"

    return _MD_LINK_RE.sub(_replace, text)


def _first_heading(text: str, level: int = 1) -> str:
    match = re.search(rf"^{'#' * level}\s+(.*)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def parse_project(project_md: str, readme: str = "") -> dict:
    """Extract a project record from a Space's PROJECT.md (+ README)."""
    name = ""
    match = re.search(r"^##\s*🚀\s*(.+)$", project_md, re.MULTILINE)
    if match:
        name = match.group(1).strip()
    if not name or name.lower() in {"project name", "[describe the project]"}:
        name = _first_heading(readme, 1) or name

    done = len(re.findall(r"^\s*-\s*\[x\]", project_md, re.MULTILINE | re.IGNORECASE))
    total = len(re.findall(r"^\s*-\s*\[[ x]\]", project_md, re.MULTILINE | re.IGNORECASE))

    deliverables: list[str] = []
    block = re.search(
        r"^##\s*📦\s*Deliverables\s*$(.*?)(?=^##\s|\Z)",
        project_md,
        re.MULTILINE | re.DOTALL,
    )
    if block:
        for line in block.group(1).splitlines():
            line = line.strip()
            if line.startswith("- "):
                deliverables.append(line[2:].strip())

    return {"name": name or "Untitled project", "done": done, "total": total, "deliverables": deliverables}


def load_projects() -> list[dict]:
    """One record per Space (areas/<area>/<space>/PROJECT.md)."""
    projects: list[dict] = []
    areas_dir = os.path.join(REPO_ROOT, "areas")
    space_slugs = _space_slug_map()
    pattern = os.path.join(areas_dir, "**", "PROJECT.md")
    for project_file in sorted(glob.glob(pattern, recursive=True)):
        space_dir = os.path.dirname(project_file)
        rel = os.path.relpath(space_dir, areas_dir)
        parts = rel.split(os.sep)
        if len(parts) < 2:
            continue
        raw_project_md = _read(project_file)
        readme_path = os.path.join(space_dir, "README.md")
        raw_readme = _read(readme_path) if os.path.exists(readme_path) else ""
        meta = parse_project(raw_project_md, raw_readme)
        projects.append(
            {
                "slug": rel.replace(os.sep, "-").lower(),
                "area": parts[0],
                "space": parts[-1],
                "name": meta["name"],
                "readme": rewrite_markdown_links(raw_readme, readme_path, space_slugs) if raw_readme else "",
                "project_md": rewrite_markdown_links(raw_project_md, project_file, space_slugs),
                "done": meta["done"],
                "total": meta["total"],
                "deliverables": meta["deliverables"],
            }
        )
    return projects


def load_news() -> list[dict]:
    """Published news posts from news/published/**/*.md."""
    news: list[dict] = []
    published_dir = os.path.join(REPO_ROOT, "news", "published")
    if not os.path.isdir(published_dir):
        return news
    space_slugs = _space_slug_map()
    for path in sorted(glob.glob(os.path.join(published_dir, "**", "*.md"), recursive=True)):
        base = os.path.basename(path)
        if base.lower() in _IGNORED:
            continue
        body = rewrite_markdown_links(_read(path), path, space_slugs)
        title = _first_heading(body, 1) or os.path.splitext(base)[0]
        news.append(
            {
                "slug": os.path.splitext(base)[0].lower().replace(" ", "-"),
                "title": title,
                "body": body,
            }
        )
    return news


def load_about() -> list[dict]:
    about_dir = os.path.join(REPO_ROOT, "about")
    pages: list[dict] = []
    space_slugs = _space_slug_map()
    if os.path.isdir(about_dir):
        for path in sorted(glob.glob(os.path.join(about_dir, "*.md"))):
            if os.path.basename(path).lower() in _IGNORED:
                continue
            body = rewrite_markdown_links(_read(path), path, space_slugs)
            title = _first_heading(body, 1) or os.path.splitext(os.path.basename(path))[0]
            pages.append({"title": title, "body": body})
    if not pages:
        readme_path = os.path.join(REPO_ROOT, "README.md")
        pages = [{"title": "About InkuA", "body": rewrite_markdown_links(_read(readme_path), readme_path, space_slugs)}]
    return pages
