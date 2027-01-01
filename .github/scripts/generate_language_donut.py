import json
import math
import os
import urllib.request
from collections import Counter
from pathlib import Path
from urllib.parse import quote

OWNER = os.environ["GITHUB_REPOSITORY"].split("/")[0]
TOKEN = os.environ["GH_TOKEN"]
API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "profile-language-donut",
}

def get_json(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

totals = Counter()
page = 1
while True:
    repos = get_json(f"{API}/users/{quote(OWNER)}/repos?type=owner&per_page=100&page={page}")
    if not repos:
        break
    for repo in repos:
        if repo.get("fork"):
            continue
        languages = get_json(repo["languages_url"])
        totals.update(languages)
    if len(repos) < 100:
        break
    page += 1

if not totals:
    raise SystemExit("No language data found for owned repositories.")

top = totals.most_common(8)
remainder = sum(totals.values()) - sum(value for _, value in top)
if remainder:
    top.append(("Other", remainder))

palette = ["#58A6FF", "#F1E05A", "#3572A5", "#E34C26", "#563D7C",
           "#DA5B0B", "#4F5D95", "#89E051", "#8B949E"]
total = sum(value for _, value in top)
cx, cy, radius, thickness = 160, 180, 112, 34

def point(angle, r):
    return cx + r * math.cos(angle), cy + r * math.sin(angle)

def arc_path(start, end):
    x1, y1 = point(start, radius)
    x2, y2 = point(end, radius)
    large = 1 if end - start > math.pi else 0
    return f"M {x1:.2f} {y1:.2f} A {radius} {radius} 0 {large} 1 {x2:.2f} {y2:.2f}"

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="360" viewBox="0 0 760 360">',
    '<rect width="760" height="360" rx="16" fill="#0d1117"/>',
    '<text x="32" y="42" fill="#f0f6fc" font-family="Arial,sans-serif" font-size="21" font-weight="700">Language usage across my repositories</text>',
]
angle = -math.pi / 2
for index, (language, value) in enumerate(top):
    sweep = (value / total) * 2 * math.pi
    end = angle + sweep
    svg.append(f'<path d="{arc_path(angle, end)}" fill="none" stroke="{palette[index % len(palette)]}" stroke-width="{thickness}" stroke-linecap="butt"/>')
    angle = end

svg.extend([
    f'<circle cx="{cx}" cy="{cy}" r="{radius-thickness/2}" fill="#0d1117"/>',
    '<text x="160" y="174" fill="#f0f6fc" text-anchor="middle" font-family="Arial,sans-serif" font-size="27" font-weight="700">100%</text>',
    '<text x="160" y="198" fill="#8b949e" text-anchor="middle" font-family="Arial,sans-serif" font-size="12">code volume</text>',
])
for index, (language, value) in enumerate(top):
    y = 92 + index * 31
    pct = value / total * 100
    svg.append(f'<circle cx="340" cy="{y-5}" r="6" fill="{palette[index % len(palette)]}"/>')
    svg.append(f'<text x="358" y="{y}" fill="#f0f6fc" font-family="Arial,sans-serif" font-size="15">{language}</text>')
    svg.append(f'<text x="700" y="{y}" fill="#8b949e" text-anchor="end" font-family="Arial,sans-serif" font-size="14">{pct:.1f}%</text>')
svg.append('<text x="32" y="334" fill="#8b949e" font-family="Arial,sans-serif" font-size="11">Based on GitHub language byte counts in non-fork repositories owned by this account.</text>')
svg.append('</svg>')

output = Path("assets/language-donut.svg")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text("\n".join(svg), encoding="utf-8")
print(f"Wrote {output}; aggregated {len(totals)} languages.")

# Workflow update: ensure generated SVG is committed even when it is untracked.

# Generate a dependency-free profile statistics card alongside the language donut.
profile = get_json(f"{API}/users/{quote(OWNER)}")
repo_count = 0
star_count = 0
fork_count = 0
page = 1
while True:
    repos = get_json(f"{API}/users/{quote(OWNER)}/repos?type=owner&per_page=100&page={page}")
    if not repos:
        break
    for repo in repos:
        if repo.get("fork"):
            continue
        repo_count += 1
        star_count += repo.get("stargazers_count", 0)
        fork_count += repo.get("forks_count", 0)
    if len(repos) < 100:
        break
    page += 1

stats = [
    ("PUBLIC REPOSITORIES", str(repo_count)),
    ("TOTAL STARS", str(star_count)),
    ("TOTAL FORKS", str(fork_count)),
    ("FOLLOWERS", str(profile.get("followers", 0))),
]
stats_svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="220" viewBox="0 0 760 220">',
    '<rect width="760" height="220" rx="16" fill="#0d1117"/>',
    '<text x="32" y="42" fill="#f0f6fc" font-family="Arial,sans-serif" font-size="21" font-weight="700">GitHub Profile Statistics</text>',
]
for index, (label, value) in enumerate(stats):
    x = 32 + index * 184
    stats_svg.append(f'<rect x="{x}" y="72" width="164" height="104" rx="12" fill="#161b22" stroke="#30363d"/>')
    stats_svg.append(f'<text x="{x+82}" y="119" fill="#58a6ff" text-anchor="middle" font-family="Arial,sans-serif" font-size="30" font-weight="700">{value}</text>')
    stats_svg.append(f'<text x="{x+82}" y="146" fill="#8b949e" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" font-weight="700">{label}</text>')
stats_svg.append('<text x="32" y="202" fill="#8b949e" font-family="Arial,sans-serif" font-size="11">Counts are based on public, non-fork repositories owned by this account.</text>')
stats_svg.append('</svg>')
Path("assets/github-stats.svg").write_text("\\n".join(stats_svg), encoding="utf-8")
print("Wrote assets/github-stats.svg.")
