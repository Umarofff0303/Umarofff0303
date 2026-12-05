"""Generate animated GitHub profile SVGs (header, tech orbit, and activity pulse)."""

from __future__ import annotations

import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from themes import THEMES, Theme, sanitize_text, validate_svg, xml_escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
USERNAME = os.environ.get("GITHUB_PROFILE_USER", "Umarofff0303")

FALLBACK_ACTIVITY: dict[str, Any] = {
    "daily_counts": [
        1, 0, 2, 4, 1, 0, 0, 3, 5, 2, 1, 0, 4, 6, 3,
        2, 0, 1, 3, 2, 4, 1, 0, 2, 5, 3, 4, 2, 6, 5,
    ],
    "recent_commits": [
        ("Memory2", "Fix Gemini API key storage and add verification"),
        ("avto-poisk", "fix: preserve map pin coordinate accuracy"),
        ("turon", "deploy: add render.yaml and MongoDB Atlas configs"),
    ],
}


def _api_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "User-Agent": f"{USERNAME}-animation-telemetry",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_activity_data(username: str, token: str | None) -> dict[str, Any]:
    """Fetch 30-day contribution counts and latest commit messages from GitHub."""
    result = {
        "daily_counts": list(FALLBACK_ACTIVITY["daily_counts"]),
        "recent_commits": list(FALLBACK_ACTIVITY["recent_commits"]),
    }

    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        try:
            gql = _api_json(
                "https://api.github.com/graphql",
                token=token,
                payload={"query": query, "variables": {"login": username}},
            )
            weeks = (
                gql.get("data", {})
                .get("user", {})
                .get("contributionsCollection", {})
                .get("contributionCalendar", {})
                .get("weeks", [])
            )
            days = [
                int(day.get("contributionCount", 0))
                for week in weeks
                for day in week.get("contributionDays", [])
            ]
            if len(days) >= 30:
                result["daily_counts"] = days[-30:]
        except Exception:
            pass

    try:
        repos = _api_json(
            f"https://api.github.com/users/{username}/repos?sort=pushed&per_page=8&type=owner",
            token=token,
        )
        commits: list[tuple[str, str]] = []
        if isinstance(repos, list):
            for repo in repos:
                rname = repo.get("name", "")
                if not rname or rname == username or repo.get("size", 0) == 0:
                    continue
                try:
                    c_list = _api_json(
                        f"https://api.github.com/repos/{username}/{rname}/commits?per_page=1",
                        token=token,
                    )
                    if isinstance(c_list, list) and c_list:
                        msg = sanitize_text(
                            (c_list[0].get("commit", {}).get("message") or "").splitlines()[0],
                            42,
                        )
                        if msg:
                            commits.append((rname, msg))
                except Exception:
                    continue
                if len(commits) >= 3:
                    break
        if commits:
            result["recent_commits"] = commits[:3]
    except Exception:
        pass

    return result


def render_animated_header(theme: Theme) -> str:
    """Render self-drawing SVG header with cycling typewriter taglines & equalizer."""
    eq_bars = []
    bar_specs = [
        (748, 12, "0.0s", "1.1s"),
        (758, 22, "0.2s", "0.9s"),
        (768, 16, "0.4s", "1.3s"),
        (778, 24, "0.1s", "1.0s"),
        (788, 14, "0.3s", "1.2s"),
    ]
    for bx, bh, delay, dur in bar_specs:
        by = 54 - bh
        eq_bars.append(
            f'<rect x="{bx}" y="{by}" width="5" height="{bh}" rx="2.5" fill="{theme.accent}" '
            f'style="transform-origin: {bx + 2.5}px 54px; animation: eqBounce {dur} ease-in-out {delay} infinite alternate;"/>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="136" viewBox="0 0 880 136" role="img" aria-label="Umarov Animated Profile Header">
  <defs>
    <linearGradient id="hdr-grad-{theme.name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{theme.accent}"/>
      <stop offset="50%" stop-color="{theme.green}"/>
      <stop offset="100%" stop-color="{theme.purple}"/>
    </linearGradient>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      @keyframes drawCircuit {{
        0% {{ stroke-dashoffset: 960; }}
        65% {{ stroke-dashoffset: 0; }}
        100% {{ stroke-dashoffset: 0; }}
      }}
      @keyframes eqBounce {{
        0% {{ transform: scaleY(0.35); opacity: 0.6; }}
        100% {{ transform: scaleY(1.0); opacity: 1; }}
      }}
      @keyframes cycle1 {{
        0%, 28% {{ opacity: 1; transform: translateY(0); }}
        33%, 95% {{ opacity: 0; transform: translateY(-6px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes cycle2 {{
        0%, 30% {{ opacity: 0; transform: translateY(6px); }}
        35%, 62% {{ opacity: 1; transform: translateY(0); }}
        67%, 100% {{ opacity: 0; transform: translateY(-6px); }}
      }}
      @keyframes cycle3 {{
        0%, 64% {{ opacity: 0; transform: translateY(6px); }}
        69%, 94% {{ opacity: 1; transform: translateY(0); }}
        100% {{ opacity: 0; transform: translateY(-6px); }}
      }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .circuit-line {{
        stroke-dasharray: 960;
        stroke-dashoffset: 960;
        animation: drawCircuit 3.2s ease-out forwards;
      }}
      .sub1 {{ animation: cycle1 9s ease-in-out infinite; }}
      .sub2 {{ animation: cycle2 9s ease-in-out infinite; }}
      .sub3 {{ animation: cycle3 9s ease-in-out infinite; }}
      .beacon {{ animation: pulseDot 1.8s ease-in-out infinite; }}
    </style>
  </defs>

  <rect x="8" y="8" width="864" height="120" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>
  <path class="circuit-line" d="M 28 112 L 160 112 L 176 98 L 360 98 L 376 112 L 852 112" fill="none" stroke="url(#hdr-grad-{theme.name})" stroke-width="1.8" stroke-opacity="0.7"/>

  <!-- Left geometric animated monogram -->
  <rect x="26" y="24" width="64" height="64" rx="14" fill="{theme.panel_bg}" stroke="url(#hdr-grad-{theme.name})" stroke-width="1.8"/>
  <path d="M 44 42 L 44 62 Q 44 72 58 72 Q 72 72 72 62 L 72 42" fill="none" stroke="{theme.accent}" stroke-width="3.2" stroke-linecap="round"/>
  <circle cx="58" cy="40" r="3" fill="{theme.green}" class="beacon"/>

  <!-- Title & cycling animated taglines -->
  <text x="108" y="51" class="sans" font-size="25" font-weight="800" fill="url(#hdr-grad-{theme.name})">UMAROV · BACKEND ARCHITECT</text>

  <text x="108" y="79" class="mono sub1" font-size="12.5" fill="{theme.text}">&gt; Engineering TypeScript, Next.js 15 &amp; PostgreSQL backends</text>
  <text x="108" y="79" class="mono sub2" font-size="12.5" fill="{theme.green}">&gt; Building Telegram Mini Apps, Grammy/Telegraf bots &amp; Flutter</text>
  <text x="108" y="79" class="mono sub3" font-size="12.5" fill="{theme.accent}">&gt; Shipping production APIs @ PDP University · Tashkent, UZ</text>

  <!-- Right Audio-Wave / Telemetry Badge -->
  <rect x="732" y="24" width="122" height="62" rx="10" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  {"".join(eq_bars)}
  <text x="793" y="76" class="mono" font-size="9.5" font-weight="700" fill="{theme.text_muted}" text-anchor="middle">TASHKENT · UTC+5</text>
</svg>"""
    validate_svg(svg)
    return svg


def _orbit_nodes_svg(
    cx: int,
    cy: int,
    radius: int,
    nodes: list[tuple[str, str]],
    duration_s: int,
    reverse: bool,
    theme: Theme,
) -> str:
    """Build counter-rotating orbital nodes so labels remain upright during rotation."""
    to_deg = -360 if reverse else 360
    counter_deg = 360 if reverse else -360
    parts = [
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{theme.border}" stroke-dasharray="4 5" stroke-width="1.2"/>',
        "<g>",
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="{to_deg} {cx} {cy}" dur="{duration_s}s" repeatCount="indefinite"/>',
    ]
    count = len(nodes)
    for idx, (label, color) in enumerate(nodes):
        angle = (2 * math.pi * idx) / count - (math.pi / 2)
        px = cx + radius * math.cos(angle)
        py = cy + radius * math.sin(angle)
        w = max(56, len(label) * 7 + 16)
        parts.append(
            f'<g transform="translate({px:.1f}, {py:.1f})"><g>'
            f'<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="{counter_deg} 0 0" dur="{duration_s}s" repeatCount="indefinite"/>'
            f'<rect x="{-w/2:.1f}" y="-12" width="{w}" height="24" rx="12" fill="{theme.panel_bg_alt}" stroke="{color}" stroke-width="1.3"/>'
            f'<text x="0" y="4" fill="{theme.text}" font-size="10.5" font-weight="700" text-anchor="middle">{xml_escape(label)}</text>'
            f"</g></g>"
        )
    parts.append("</g>")
    return "".join(parts)


def render_tech_orbit(theme: Theme) -> str:
    """Render floating tech constellation + animated backend pipeline SVG."""
    inner_nodes = [
        ("TS", "#3178c6"),
        ("Node.js", theme.green),
        ("PgSQL", "#336790"),
        ("Docker", "#2496ed"),
    ]
    outer_nodes = [
        ("Next.js", theme.accent),
        ("Redis", "#dc382d"),
        ("Meili", theme.pink),
        ("Grammy", theme.purple),
        ("Flutter", "#00b4ab"),
        ("Mongo", theme.green),
    ]

    inner_orbit = _orbit_nodes_svg(210, 168, 62, inner_nodes, 26, False, theme)
    outer_orbit = _orbit_nodes_svg(210, 168, 114, outer_nodes, 40, True, theme)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="320" viewBox="0 0 880 320" role="img" aria-label="Tech Orbit and System Pipeline">
  <defs>
    <style>
      text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes packetFlow {{
        from {{ stroke-dashoffset: 36; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes coreGlow {{
        0%, 100% {{ stroke-opacity: 0.9; }}
        50% {{ stroke-opacity: 0.35; }}
      }}
      .flow-line {{
        stroke-dasharray: 6 6;
        animation: packetFlow 1.4s linear infinite;
      }}
      .core-ring {{ animation: coreGlow 2.4s ease-in-out infinite; }}
    </style>
  </defs>

  <rect x="8" y="8" width="864" height="304" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>

  <!-- Left: Tech Constellation Orbit -->
  <rect x="22" y="22" width="376" height="276" rx="12" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="38" y="45" fill="{theme.accent}" font-size="10.5" font-weight="700" letter-spacing="0.7">TECH CONSTELLATION // ORBIT</text>

  {outer_orbit}
  {inner_orbit}

  <circle cx="210" cy="168" r="28" fill="{theme.accent_soft}" stroke="{theme.accent}" stroke-width="1.8" class="core-ring"/>
  <text x="210" y="165" fill="{theme.accent}" font-size="10" font-weight="700" text-anchor="middle">API</text>
  <text x="210" y="178" fill="{theme.text}" font-size="9.5" font-weight="700" text-anchor="middle">CORE</text>

  <!-- Right: Animated Backend Data Flow Pipeline -->
  <rect x="414" y="22" width="444" height="276" rx="12" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="432" y="45" fill="{theme.green}" font-size="10.5" font-weight="700" letter-spacing="0.7">SYSTEM TOPOLOGY // ANIMATED DATA FLOW</text>

  <!-- Tier 1: Ingress -->
  <rect x="434" y="66" width="186" height="42" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.accent}" stroke-width="1.2"/>
  <text x="527" y="85" fill="{theme.text}" font-size="11.5" font-weight="700" text-anchor="middle">Web / Next.js 15</text>
  <text x="527" y="100" fill="{theme.text_muted}" font-size="9.5" text-anchor="middle">SSR + App Router</text>

  <rect x="652" y="66" width="186" height="42" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.purple}" stroke-width="1.2"/>
  <text x="745" y="85" fill="{theme.text}" font-size="11.5" font-weight="700" text-anchor="middle">Telegram TMA &amp; Bot</text>
  <text x="745" y="100" fill="{theme.text_muted}" font-size="9.5" text-anchor="middle">Grammy · Telegraf HMAC</text>

  <!-- Animated connectors Tier 1 -> Tier 2 -->
  <path d="M 527 108 L 527 125 L 636 125 L 636 140" fill="none" stroke="{theme.accent}" stroke-width="1.8" class="flow-line"/>
  <path d="M 745 108 L 745 125 L 636 125 L 636 140" fill="none" stroke="{theme.purple}" stroke-width="1.8" class="flow-line"/>

  <!-- Tier 2: Core API -->
  <rect x="476" y="140" width="320" height="44" rx="9" fill="{theme.accent_soft}" stroke="{theme.accent}" stroke-width="1.4"/>
  <text x="636" y="160" fill="{theme.text}" font-size="12" font-weight="700" text-anchor="middle">Unified TypeScript API Gateway</text>
  <text x="636" y="176" fill="{theme.accent}" font-size="10" text-anchor="middle">Auth.js · Zod Validation · REST &amp; Webhooks</text>

  <!-- Animated connectors Tier 2 -> Tier 3 -->
  <path d="M 560 184 L 560 202 L 496 202 L 496 218" fill="none" stroke="{theme.green}" stroke-width="1.8" class="flow-line"/>
  <path d="M 636 184 L 636 218" fill="none" stroke="{theme.amber}" stroke-width="1.8" class="flow-line"/>
  <path d="M 712 184 L 712 202 L 776 202 L 776 218" fill="none" stroke="{theme.pink}" stroke-width="1.8" class="flow-line"/>

  <!-- Tier 3: Data & Infra -->
  <rect x="434" y="218" width="124" height="46" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.green}" stroke-width="1.2"/>
  <text x="496" y="238" fill="{theme.text}" font-size="11" font-weight="700" text-anchor="middle">PostgreSQL</text>
  <text x="496" y="254" fill="{theme.text_muted}" font-size="9.5" text-anchor="middle">Prisma + Mongo</text>

  <rect x="574" y="218" width="124" height="46" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.amber}" stroke-width="1.2"/>
  <text x="636" y="238" fill="{theme.text}" font-size="11" font-weight="700" text-anchor="middle">Redis + Meili</text>
  <text x="636" y="254" fill="{theme.text_muted}" font-size="9.5" text-anchor="middle">Cache &amp; Search</text>

  <rect x="714" y="218" width="124" height="46" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.pink}" stroke-width="1.2"/>
  <text x="776" y="238" fill="{theme.text}" font-size="11" font-weight="700" text-anchor="middle">Docker + S3</text>
  <text x="776" y="254" fill="{theme.text_muted}" font-size="9.5" text-anchor="middle">Prod &amp; Storage</text>

  <text x="434" y="284" fill="{theme.text_dim}" font-size="10">Pure CSS + SMIL vector animations · Zero external third-party cards</text>
</svg>"""
    validate_svg(svg)
    return svg


def _build_sparkline_paths(counts: list[int], x0: float, y0: float, width: float, height: float) -> tuple[str, str, float, float]:
    """Build smooth SVG line path and closed area path for 30-day activity."""
    n = max(len(counts), 2)
    peak = max(max(counts), 1)
    pts: list[tuple[float, float]] = []
    for i, val in enumerate(counts):
        px = x0 + (i / (n - 1)) * width
        py = y0 + height - (val / peak) * (height - 10)
        pts.append((px, py))

    line_cmds = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        prev_x, prev_y = pts[i - 1]
        cur_x, cur_y = pts[i]
        mid_x = (prev_x + cur_x) / 2
        line_cmds.append(f"C {mid_x:.1f} {prev_y:.1f}, {mid_x:.1f} {cur_y:.1f}, {cur_x:.1f} {cur_y:.1f}")

    line_path = " ".join(line_cmds)
    area_path = f"{line_path} L {pts[-1][0]:.1f} {y0 + height:.1f} L {pts[0][0]:.1f} {y0 + height:.1f} Z"
    return line_path, area_path, pts[-1][0], pts[-1][1]


def render_activity_pulse(theme: Theme, activity: dict[str, Any]) -> str:
    """Render 30-day commit heartbeat wave + recent commits stream SVG."""
    counts = [int(x) for x in (activity.get("daily_counts") or FALLBACK_ACTIVITY["daily_counts"])]
    total_30d = sum(counts)
    peak_day = max(counts) if counts else 0
    active_days = sum(1 for c in counts if c > 0)

    line_path, area_path, last_x, last_y = _build_sparkline_paths(counts, 40, 88, 392, 92)
    uz_now = datetime.now(timezone(timedelta(hours=5))).strftime("%Y-%m-%d %H:%M UTC+5")

    commits = activity.get("recent_commits") or FALLBACK_ACTIVITY["recent_commits"]
    commit_rows = []
    for idx in range(3):
        cy = 74 + idx * 50
        if idx < len(commits):
            repo_name, msg = commits[idx]
            repo_clean = sanitize_text(repo_name, 16)
            msg_clean = sanitize_text(msg, 38)
            commit_rows.append(
                f'<rect x="488" y="{cy}" width="354" height="42" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>'
                f'<circle cx="504" cy="{cy + 21}" r="4" fill="{theme.green}"/>'
                f'<text x="516" y="{cy + 17}" fill="{theme.accent}" font-size="11" font-weight="700">{xml_escape(repo_clean)}</text>'
                f'<text x="516" y="{cy + 33}" fill="{theme.text}" font-size="10.5">{xml_escape(msg_clean)}</text>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="240" viewBox="0 0 880 240" role="img" aria-label="30-Day Activity Heartbeat and Recent Commits">
  <defs>
    <linearGradient id="pulse-fill-{theme.name}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{theme.green}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="{theme.green}" stop-opacity="0.02"/>
    </linearGradient>
    <style>
      text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes drawWave {{
        from {{ stroke-dashoffset: 700; }}
        to {{ stroke-dashoffset: 0; }}
      }}
      @keyframes ping {{
        0% {{ r: 4; opacity: 1; }}
        100% {{ r: 12; opacity: 0; }}
      }}
      .wave-stroke {{
        stroke-dasharray: 700;
        stroke-dashoffset: 700;
        animation: drawWave 2.4s ease-out forwards;
      }}
      .ping-ring {{ animation: ping 2s ease-out infinite; }}
    </style>
  </defs>

  <rect x="8" y="8" width="864" height="224" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>

  <!-- Left: 30-day Commit Heartbeat Wave -->
  <rect x="22" y="22" width="430" height="196" rx="12" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="40" y="46" fill="{theme.green}" font-size="10.5" font-weight="700" letter-spacing="0.7">30-DAY CONTRIBUTION HEARTBEAT</text>
  <text x="434" y="46" fill="{theme.text_dim}" font-size="10" text-anchor="end">30d: {total_30d} · Peak: {peak_day}/day</text>

  <line x1="40" y1="134" x2="432" y2="134" stroke="{theme.border}" stroke-dasharray="3 4"/>
  <line x1="40" y1="180" x2="432" y2="180" stroke="{theme.border}"/>

  <path d="{area_path}" fill="url(#pulse-fill-{theme.name})"/>
  <path d="{line_path}" fill="none" stroke="{theme.green}" stroke-width="2.4" stroke-linecap="round" class="wave-stroke"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="{theme.green}" class="ping-ring"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="{theme.green}"/>

  <text x="40" y="202" fill="{theme.text_muted}" font-size="10">Active days (last 30d): {active_days}/30</text>
  <text x="434" y="202" fill="{theme.text_dim}" font-size="9.5" text-anchor="end">{xml_escape(uz_now)}</text>

  <!-- Right: Recent Push Stream -->
  <rect x="468" y="22" width="390" height="196" rx="12" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="488" y="46" fill="{theme.accent}" font-size="10.5" font-weight="700" letter-spacing="0.7">RECENT PUSH TELEMETRY</text>
  {"".join(commit_rows)}
</svg>"""
    validate_svg(svg)
    return svg


def render_all_animations(token: str | None = None) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    activity = fetch_activity_data(USERNAME, token)
    for theme in THEMES:
        (ASSETS_DIR / f"animated-header-{theme.name}.svg").write_text(
            render_animated_header(theme), encoding="utf-8"
        )
        (ASSETS_DIR / f"tech-orbit-{theme.name}.svg").write_text(
            render_tech_orbit(theme), encoding="utf-8"
        )
        (ASSETS_DIR / f"activity-pulse-{theme.name}.svg").write_text(
            render_activity_pulse(theme, activity), encoding="utf-8"
        )


if __name__ == "__main__":
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    render_all_animations(tok)
    print("Generated animated profile SVGs.")
