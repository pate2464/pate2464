"""Draw the graphs of the profile page from GitHub's own numbers: public repositories and contributions of the last year."""
import json, os, urllib.request
from html import escape
from pathlib import Path

LOGIN = os.environ.get("LOGIN", "pate2464")
QUERY = """query($login: String!) { user(login: $login) {
  followers { totalCount }
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) { totalCount nodes {
    stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } } }"""
THEMES = {"light": dict(ink="#1f2328", muted="#59636e", line="#d1d9e0", main="#bc4c00"),
          "dark": dict(ink="#f0f6fc", muted="#9198a1", line="#3d444d", main="#f0883e")}


def ask() -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    headers = {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=60) as r:
        answer = json.load(r)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    return answer["data"]["user"]


def draw(user: dict, c: dict) -> str:
    repos = user["repositories"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
    figures = [(calendar["totalContributions"], "contributions in a year"), (repos["totalCount"], "public repositories"),
               (sum(r["stargazerCount"] for r in repos["nodes"]), "stars"), (user["followers"]["totalCount"], "followers")]
    sizes, colors = {}, {}
    for repo in repos["nodes"]:
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            sizes[name] = sizes.get(name, 0) + e["size"]
            colors[name] = e["node"]["color"] or c["muted"]
    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    total = sum(sizes.values()) or 1
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 290" width="800" height="290" role="img" '
           'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="13">',
           f"<title>GitHub figures of {escape(LOGIN)}: " + ", ".join(f"{n} {t}" for n, t in figures) + "</title>"]
    for i, (number, text) in enumerate(figures):
        text = text.rstrip("s") if number == 1 and text.endswith("s") else text
        out += [f'<text x="{i * 200}" y="32" font-size="30" font-weight="600" fill="{c["ink"]}">{number:,}</text>',
                f'<text x="{i * 200}" y="54" fill="{c["muted"]}">{text}</text>']
    out.append(f'<text x="0" y="92" font-weight="600" fill="{c["ink"]}">Contributions per week</text>')
    high, step = max(max(weeks, default=0), 1), 800 / max(len(weeks), 1)
    for i, n in enumerate(weeks):
        height = max(90 * n / high, 1.5)
        out.append(f'<rect x="{i * step:.1f}" y="{195 - height:.1f}" width="{step - 3:.1f}" height="{height:.1f}" rx="1.5" '
                   f'fill="{c["main"] if n else c["line"]}"/>')
    out.append(f'<text x="0" y="230" font-weight="600" fill="{c["ink"]}">Languages</text>')
    x, place = 0.0, 0
    for name, size in top:
        width = 800 * size / total
        out.append(f'<rect x="{x:.1f}" y="241" width="{max(width - 2, 1):.1f}" height="10" rx="2" fill="{colors[name]}"/>')
        out += [f'<circle cx="{place + 5}" cy="272" r="5" fill="{colors[name]}"/>',
                f'<text x="{place + 16}" y="277" fill="{c["muted"]}">{escape(name)} {100 * size / total:.1f}%</text>']
        x, place = x + width, place + 160
    return "\n".join(out + ["</svg>"]) + "\n"


user = ask()
for theme, colors in THEMES.items():
    Path(__file__).with_name(f"stats-{theme}.svg").write_text(draw(user, colors), encoding="utf-8", newline="\n")
