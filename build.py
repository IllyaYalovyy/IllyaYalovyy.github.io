"""Build a static Pages site from the editorial catalog and a GitHub inventory."""
import json
import shutil
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNER = "https://github.com/IllyaYalovyy"
projects = json.loads((ROOT / "projects.json").read_text())
inventory = {r["name"]: r for r in json.loads(Path(sys.argv[1]).read_text())}
groups = defaultdict(list)
released = []
for project in projects:
    if "repo" in project:
        release = inventory[project["repo"]]["latestRelease"]
        if release:
            released.append((release, project))
    groups[project["category"]].append(project)


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


quick_links = ("GNOME", "COSMIC", "Games", "Android")


def card(project):
    repo = project.get("repo")
    anchor = repo or project["id"]
    links = ""
    tracking = ""
    if repo:
        release = inventory[repo]["latestRelease"]
        version = link(release["url"], release["tagName"]) if release else "No GitHub release"
        guide_label = "Setup guide"
        links = f'<div class="links">{link(project["guide"], guide_label)} {link(OWNER + "/" + repo, "Source")}</div>'
        tracking = " data-github"
    else:
        version = escape(project["status"])
        if project.get("guide"):
            links = f'<div class="links">{link(project["guide"], "Download")}</div>'
    preview = ""
    screenshots = ([project] if "image" in project else []) + project.get("screenshots", [])
    for screenshot in screenshots:
        image = escape(screenshot["image"], quote=True)
        preview += f'<a class="preview" href="{image}"><img loading="lazy" src="{image}" alt="{escape(screenshot["alt"])}"></a>'
    if project.get("videos"):
        videos = []
        for number, video in enumerate(project["videos"], 1):
            video_id = escape(video, quote=True)
            title = f'{project["name"]} demo {number}'
            videos.append(
                f'<div><iframe src="https://www.youtube-nocookie.com/embed/{video_id}" '
                f'title="{escape(title)}" loading="lazy" allowfullscreen></iframe>'
                f'{link("https://youtu.be/" + video, f"Watch demo {number} on YouTube")}</div>'
            )
        preview = f'<div class="videos">{"".join(videos)}</div>'
    description = f'<p>{escape(project["description"])}</p>' if project.get("description") else ""
    setup = ""
    if project.get("instructions"):
        setup = f'<div class="setup"><p>{escape(project["instructions"])}</p>{links}</div>'
    topics = [topic.lower() for topic in quick_links
              if topic in project["platform"] or topic == project["category"]]
    return f"""<article id="{anchor}" data-topics="{' '.join(topics)}"{tracking}><div class="entry"><div class="meta">{escape(project["platform"])} · <span class="version">{version}</span></div>
<h3>{escape(project["name"])}</h3>{description}</div>{preview}
{setup}</article>"""


nav = []
sections = []
for i, (category, members) in enumerate(groups.items()):
    anchor = f"group-{i}"
    nav.append(link("#" + anchor, category))
    cards = "".join(card(p) for p in members)
    sections.append(f'<section id="{anchor}"><h2>{escape(category)} <small>{len(members)}</small></h2><div class="grid">{cards}</div></section>')

shortcuts = "".join(link("#" + topic.lower(), topic) for topic in quick_links)
filter_headers = "".join(
    f'<div class="filter-heading" id="{topic.lower()}"><h2>{topic}</h2>{link("#directory", "All projects")}</div>'
    for topic in quick_links
)

rows = []
for release, project in sorted(released, key=lambda item: item[0]["publishedAt"], reverse=True):
    day = release["publishedAt"][:10]
    rows.append(f'<tr><th scope="row">{link("#" + project["repo"], project["name"])}</th><td>{link(release["url"], release["tagName"])}</td><td><time datetime="{day}">{day}</time></td></tr>')
page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Illya Yalovyy · Project registry</title><meta name="description" content="Browse Illya Yalovyy’s applications, desktop extensions, developer tools and games. Find releases, screenshots and installation guides."><link rel="stylesheet" href="style.css"><script defer src="releases.js"></script></head>
<body><a class="skip" href="#directory">Skip to projects</a><header><div class="wrap mast"><strong>Illya Yalovyy</strong>{link(OWNER, "GitHub profile")}</div></header>
<main class="wrap"><div class="hero"><div><h1>Project<br>registry<span>.</span></h1><p>Applications, extensions, developer tools and games by Illya Yalovyy.</p><nav class="shortcuts" aria-label="Quick links">{shortcuts}</nav><nav aria-label="Project categories">{''.join(nav)}</nav></div>
<section class="ledger"><h2>Latest releases</h2><table><thead><tr><th>Project</th><th>Version</th><th>Published (UTC)</th></tr></thead><tbody>{''.join(rows)}</tbody></table><p class="meta">Latest published GitHub releases</p></section></div>
<div id="directory">{filter_headers}{''.join(sections)}</div></main><footer class="wrap">Illya Yalovyy · {link(OWNER + "/IllyaYalovyy.github.io", "Registry source")}</footer></body></html>"""
out = ROOT / "docs"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(page)
shutil.copy(ROOT / "style.css", out)
shutil.copy(ROOT / "releases.js", out)
(out / ".nojekyll").touch()
