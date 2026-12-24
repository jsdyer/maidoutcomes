#!/usr/bin/env python3
"""Build a browser tool using Python's standard library; no network required."""
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from navigation import finish_navigation
from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def metadata(root=ROOT):
    tool = json.loads((root / "tool.json").read_text(encoding="utf-8"))
    required = {"id", "title", "description", "category", "tags", "icon", "url", "source", "hosting", "access", "data_info"}
    if not isinstance(tool, dict) or set(tool) != required:
        raise ValueError("tool.json has missing or unknown fields")
    for key in required - {"tags", "data_info"}:
        if not isinstance(tool[key], str) or not tool[key].strip():
            raise ValueError(f"tool.json: {key} must be a nonempty string")
    if not SLUG.fullmatch(tool["id"]) or tool["url"] != f'/{tool["id"]}/' or tool["hosting"] != "project":
        raise ValueError("Use a lowercase tool ID, matching /id/ URL and project hosting")
    if not isinstance(tool["tags"], list) or not all(isinstance(t, str) and t.strip() for t in tool["tags"]):
        raise ValueError("tags must be an array of nonempty strings")
    if tool["access"] != "browser":
        raise ValueError("This starter produces an immediately usable browser tool; use access: browser")
    info = tool["data_info"]
    if (not isinstance(info, dict) or info.get("mode") not in ("snapshot", "live", "local", "reference", "mixed")
            or not isinstance(info.get("detail"), str) or not info["detail"].strip()):
        raise ValueError("Describe the tool's inputs for its homepage card in data_info")
    guide = (root / "README.md").read_text(encoding="utf-8")
    begin, end = "<!-- coolcode:guide -->", "<!-- /coolcode:guide -->"
    if guide.count(begin) != 1 or guide.count(end) != 1 or not guide.partition(begin)[2].partition(end)[0].strip() or guide.index(begin) > guide.index(end):
        raise ValueError("Include a practical README note between the coolcode:guide markers")
    source = urlsplit(tool["source"])
    if source.scheme != "https" or not source.hostname or source.username is not None or any(c.isspace() for c in tool["source"]) or "\\" in tool["source"]:
        raise ValueError("source must be an HTTPS URL without credentials or whitespace")
    return tool


def read_common_pages(root):
    directory = root / "common-pages"
    path = directory / "manifest.json"
    if not path.exists():
        return []
    if directory.is_symlink() or path.is_symlink():
        raise ValueError("Common-use definitions must not be symlinks")
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("Expected a list of common-use pages")
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"slug", "title", "description"}:
            raise ValueError("Each common-use page needs a slug, title and description")
        if not all(isinstance(v, str) and v.strip() for v in entry.values()):
            raise ValueError("Empty or invalid common-use page field")
        slug = entry["slug"]
        if not SLUG.fullmatch(slug) or slug in seen:
            raise ValueError("Common-use slugs must be safe, unique directory names")
        seen.add(slug)
    return entries


def is_coolcode(tool):
    slug = tool["id"]
    return (slug != "coolcode-tool-template"
            and tool["source"].rstrip("/") == f"https://github.com/jsdyer/{slug}")


def render_page(page,tool,asset_prefix):
    slug=tool['id']
    if '<main' not in page or '<h1' not in page or page.count('</body>')!=1:
        raise ValueError('Missing task heading or page structure')
    if 'name="description"' not in page:
        page=page.replace('</head>', '<meta name="description" content="'+escape(tool['description'],quote=True)+'">\n</head>')
    page=page.replace('</head>', '<link rel="icon" type="image/svg+xml" href="./mark.svg">\n</head>')
    text='No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a>'
    page=page.replace('No account · No tracking · Official sources',text)
    if 'How CoolCode works' not in page:
        page=page.replace('</h1>','</h1><p data-coolcode-commitments><small>'+text+'</small></p>',1)
    if 'By Jeffrey Dyer' not in page:raise ValueError('Check author credit')
    report=escape(json.loads((ROOT/'web/status.json').read_text())['checked_at'][:10])
    bottom=f'''<div class="cc-record" style="padding:1rem 5%;background:#13273c;color:#f7fbff;font:normal 15px/1.8 system-ui;overflow-wrap:anywhere">
    <a style="color:#a9f1f1" href="/topics/canadian-news-in-numbers/">Canadian news in numbers</a> ·
    <a style="color:#a9f1f1" href="data.json" download>Download JSON</a> ·
    <a style="color:#a9f1f1" href="status.json">Source check {report} UTC</a> ·
    <a style="color:#a9f1f1" href="{escape(tool['source'])}">Methods &amp; archive</a> ·
    <a style="color:#a9f1f1" href="/report/?tool={slug}" referrerpolicy="no-referrer">Report an issue</a></div>
    <script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>'''
    page=page.replace('</body>',bottom+'\n</body>')
    url='https://coolcode.ca/'+slug+'/'
    dataset={'@type':'Dataset','@id':url+'#data','name':tool['title']+' — published figures','description':tool['data_info']['detail'],'url':url,
             'isBasedOn':json.loads((ROOT/'collection.json').read_text())['source'],
             'distribution':{'@type':'DataDownload','encodingFormat':'application/json','contentUrl':url+'data.json'}}
    return add_search_metadata(page,tool,category='EducationalApplication',datasets=[dataset])


def read_data(web):
    import hashlib
    content=(web/'data.js').read_text().split('=',1)[1].strip().removesuffix(';')
    receipt=json.loads((web/'status.json').read_text())
    if not json.loads(content) or hashlib.sha256(content.encode()).hexdigest()!=receipt['sha256']:
        raise ValueError('Public data differs from validated source receipt')
    return content


def build(root=ROOT):
    tool = metadata(root)
    output = root / "dist"
    if output.is_symlink():
        raise ValueError("dist must not be a symlink")
    web = root / "web"
    if web.is_symlink() or any(p.is_symlink() for p in web.rglob("*")):
        raise ValueError("web/ must not contain symlinks")
    with tempfile.TemporaryDirectory(prefix="coolcode-tool-") as temporary:
        stage = Path(temporary) / "site"
        shutil.copytree(web, stage)
        (stage/'data.json').write_text(read_data(stage)+'\n')
        index = stage / "index.html"
        page = index.read_text(encoding="utf-8")
        common = read_common_pages(root)
        links = ' · '.join(f'<a href="./{entry["slug"]}/">{escape(entry["title"])}</a>' for entry in common)
        marker = "<!-- common-use-links -->"
        if common and marker not in page:
            raise ValueError("Add the common-use-links marker to the main page")
        page = page.replace(marker, f'<nav aria-label="Common uses">{links}</nav>' if common else "")
        index.write_text(render_page(page, tool, "./"), encoding="utf-8")
        for entry in common:
            directory = stage / entry["slug"]
            if directory.exists():
                raise ValueError(f"Common-use route collides with web content: {entry['slug']}")
            directory.mkdir()
            definition = root / "common-pages" / (entry["slug"] + ".html")
            if definition.is_symlink():
                raise ValueError("Common-use HTML must not be a symlink")
            preset = dict(tool, title=entry["title"], description=entry["description"],
                          url=f'{tool["url"]}{entry["slug"]}/')
            body = render_page(definition.read_text(encoding="utf-8"), preset, "../")
            (directory / "index.html").write_text(body, encoding="utf-8")
        if is_coolcode(tool):
            finish_navigation(stage)
        (stage / ".nojekyll").touch()
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built dist/ for {tool["id"]}')


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Build failed: {exc}")
