"""Generate dark/light terminal telemetry hero SVGs for Umarofff0303."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from themes import LANG_COLORS, THEMES, Theme, sanitize_text, validate_svg, xml_escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
USERNAME = os.environ.get("GITHUB_PROFILE_USER", "Umarofff0303")
LIVE_URL = "https://13.239.85.220.nip.io/"

FALLBACK_TELEMETRY: dict[str, Any] = {
    "contributions": 116,
    "public_repos": 10,
    "languages": [
        ("TypeScript", 59.0),
        ("Dart", 27.2),
        ("JavaScript", 13.0),
        ("CSS", 0.5),
        ("Shell", 0.3),
    ],
    "endpoint_status": "200 OK",
    "endpoint_ms": 48,
}


def _http_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "User-Agent": f"{USERNAME}-profile-telemetry",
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


def probe_endpoint(url: str) -> tuple[str, int]:
    """Check live HTTP status and response latency of production endpoint."""
    start = time.monotonic()
    try:
        req = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": f"{USERNAME}-telemetry-probe"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            ms = max(1, int((time.monotonic() - start) * 1000))
            return f"{resp.status} OK", ms
    except urllib.error.HTTPError as err:
        ms = max(1, int((time.monotonic() - start) * 1000))
        return f"HTTP {err.code}", ms
    except Exception:
        return "STANDBY", 0


def fetch_telemetry(username: str, token: str | None) -> dict[str, Any]:
    """Fetch live GitHub contributions, repo count, and language breakdown."""
    result = dict(FALLBACK_TELEMETRY)
    status, ms = probe_endpoint(LIVE_URL)
    result["endpoint_status"] = status
    result["endpoint_ms"] = ms

    try:
        repos = _http_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner",
            token=token,
        )
        if isinstance(repos, list):
            non_profile = [r for r in repos if r.get("name") not in {username, f"{username}.github.io"}]
            result["public_repos"] = len(non_profile)

            totals: dict[str, int] = {}
            for repo in non_profile:
                if repo.get("fork") or not repo.get("languages_url"):
                    continue
                langs = _http_json(repo["languages_url"], token=token)
                if isinstance(langs, dict):
                    for lang, bytes_count in langs.items():
                        totals[lang] = totals.get(lang, 0) + int(bytes_count)

            grand_total = sum(totals.values())
            if grand_total > 0:
                sorted_langs = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:5]
                result["languages"] = [
                    (lang, round((count / grand_total) * 100.0, 1))
                    for lang, count in sorted_langs
                ]
    except Exception:
        pass

    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                totalContributions
              }
            }
          }
        }
        """
        try:
            gql = _http_json(
                "https://api.github.com/graphql",
                token=token,
                payload={"query": query, "variables": {"login": username}},
            )
            contribs = (
                gql.get("data", {})
                .get("user", {})
                .get("contributionsCollection", {})
                .get("contributionCalendar", {})
                .get("totalContributions")
            )
            if isinstance(contribs, int):
                result["contributions"] = contribs
        except Exception:
            pass

    return result


def render_hero_svg(theme: Theme, data: dict[str, Any]) -> str:
    """Render dark or light terminal telemetry SVG."""
    uz_tz = timezone(timedelta(hours=5))
    now_uz = datetime.now(uz_tz).strftime("%Y-%m-%d %H:%M UTC+5")
    sync_hm = datetime.now(uz_tz).strftime("%H:%M UTC+5")

    endpoint_str = (
        f"13.239.85.220.nip.io [{data['endpoint_status']} · {data['endpoint_ms']}ms]"
        if data["endpoint_ms"] > 0
        else f"13.239.85.220.nip.io [{data['endpoint_status']}]"
    )
    endpoint_color = theme.green if "200" in data["endpoint_status"] else theme.amber

    services = [
        ("avto-poisk", "Next.js + Pg", theme.accent),
        ("turon", "Express + Bot", theme.green),
        ("Memory2", "Flutter + AI", theme.purple),
        ("City--Fix-", "React + Gemini", theme.amber),
    ]

    service_cards = []
    for idx, (svc_name, svc_tag, dot_color) in enumerate(services):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 244
        y = 334 + row * 36
        service_cards.append(
            f'<rect x="{x}" y="{y}" width="232" height="28" rx="6" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>'
            f'<circle cx="{x + 14}" cy="{y + 14}" r="3.5" fill="{dot_color}"/>'
            f'<text x="{x + 26}" y="{y + 18}" fill="{theme.text}" font-size="11.5" font-weight="600">{xml_escape(svc_name)}</text>'
            f'<text x="{x + 220}" y="{y + 18}" fill="{theme.text_muted}" font-size="10.5" text-anchor="end">{xml_escape(svc_tag)}</text>'
        )

    lang_rows = []
    for idx, (lang_name, pct) in enumerate(data["languages"][:5]):
        y = 222 + idx * 29
        color = LANG_COLORS.get(lang_name, theme.accent)
        bar_w = max(8.0, min(296.0, (float(pct) / 100.0) * 296.0))
        lang_rows.append(
            f'<text x="542" y="{y}" fill="{theme.text}" font-size="11.5" font-weight="600">{xml_escape(sanitize_text(lang_name, 16))}</text>'
            f'<text x="838" y="{y}" fill="{theme.text_muted}" font-size="11" text-anchor="end">{pct:.1f}%</text>'
            f'<rect x="542" y="{y + 6}" width="296" height="6" rx="3" fill="{theme.bar_track}"/>'
            f'<rect x="542" y="{y + 6}" width="{bar_w:.1f}" height="6" rx="3" fill="{color}" class="bar-grow"/>'
        )

    uptime_short = "200 OK" if "200" in data["endpoint_status"] else sanitize_text(data["endpoint_status"], 8)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="430" viewBox="0 0 880 430" role="img" aria-label="Umarov Backend Telemetry Terminal">
  <defs>
    <style>
      text {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      @keyframes blink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes pulse {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.45; transform: scale(0.85); }}
      }}
      @keyframes barReveal {{
        from {{ opacity: 0.4; }}
        to {{ opacity: 1; }}
      }}
      .cursor {{ animation: blink 1.1s steps(1) infinite; }}
      .pulse-dot {{ transform-origin: 726px 28px; animation: pulse 2.2s ease-in-out infinite; }}
      .bar-grow {{ animation: barReveal 1.2s ease-out; }}
    </style>
  </defs>

  <rect x="8" y="8" width="864" height="414" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>
  <path d="M 8 22 Q 8 8 22 8 L 858 8 Q 872 8 872 22 L 872 48 L 8 48 Z" fill="{theme.header_bg}"/>
  <line x1="8" y1="48" x2="872" y2="48" stroke="{theme.border}" stroke-width="1"/>

  <circle cx="30" cy="28" r="6" fill="#ff5f57"/>
  <circle cx="50" cy="28" r="6" fill="#febc2e"/>
  <circle cx="70" cy="28" r="6" fill="#28c840"/>
  <text x="94" y="32" fill="{theme.text_muted}" font-size="12" font-weight="600">umarov@pdp-uz: ~/github/{xml_escape(USERNAME)} — backend-telemetry</text>

  <rect x="710" y="16" width="144" height="24" rx="12" fill="{theme.green_soft}" stroke="{theme.green}" stroke-opacity="0.4" stroke-width="1"/>
  <circle cx="726" cy="28" r="4" fill="{theme.green}" class="pulse-dot"/>
  <text x="738" y="32" fill="{theme.green}" font-size="11" font-weight="700">NODE ONLINE</text>

  <!-- Left Shell Pane -->
  <text x="24" y="82" fill="{theme.green}" font-size="12.5" font-weight="700">$</text>
  <text x="40" y="82" fill="{theme.text}" font-size="12.5" font-weight="600">whoami --verbose</text>
  <rect x="168" y="70" width="7" height="14" rx="1" fill="{theme.accent}" class="cursor"/>

  <text x="24" y="108" fill="{theme.text_muted}" font-size="11.5">role     :</text>
  <text x="104" y="108" fill="{theme.text}" font-size="11.5" font-weight="600">Backend &amp; Full-Stack Engineer</text>

  <text x="24" y="130" fill="{theme.text_muted}" font-size="11.5">base     :</text>
  <text x="104" y="130" fill="{theme.text}" font-size="11.5">PDP University · Tashkent, Uzbekistan</text>

  <text x="24" y="152" fill="{theme.text_muted}" font-size="11.5">focus    :</text>
  <text x="104" y="152" fill="{theme.accent}" font-size="11.5">REST APIs · Distributed Data · Telegram Bots · Mobile</text>

  <text x="24" y="174" fill="{theme.text_muted}" font-size="11.5">prod     :</text>
  <text x="104" y="174" fill="{endpoint_color}" font-size="11.5" font-weight="600">{xml_escape(endpoint_str)}</text>

  <line x1="24" y1="190" x2="500" y2="190" stroke="{theme.border}" stroke-dasharray="4 4"/>

  <text x="24" y="212" fill="{theme.green}" font-size="12.5" font-weight="700">$</text>
  <text x="40" y="212" fill="{theme.text}" font-size="12.5" font-weight="600">ls -la ./core-stack</text>

  <text x="24" y="236" fill="{theme.text_muted}" font-size="11.5">backend  :</text>
  <text x="104" y="236" fill="{theme.text}" font-size="11.5">TypeScript · Node.js · Express · Next.js · Prisma</text>

  <text x="24" y="258" fill="{theme.text_muted}" font-size="11.5">data/ops :</text>
  <text x="104" y="258" fill="{theme.text}" font-size="11.5">PostgreSQL · MongoDB · Redis · Meilisearch · Docker</text>

  <text x="24" y="280" fill="{theme.text_muted}" font-size="11.5">clients  :</text>
  <text x="104" y="280" fill="{theme.text}" font-size="11.5">React · Telegraf / Grammy · Flutter / Dart · SQLite</text>

  <line x1="24" y1="296" x2="500" y2="296" stroke="{theme.border}" stroke-dasharray="4 4"/>

  <text x="24" y="318" fill="{theme.green}" font-size="12.5" font-weight="700">$</text>
  <text x="40" y="318" fill="{theme.text}" font-size="12.5" font-weight="600">systemctl status active-projects</text>

  {"".join(service_cards)}

  <!-- Right Telemetry Panel -->
  <rect x="524" y="64" width="332" height="338" rx="10" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="542" y="88" fill="{theme.accent}" font-size="11" font-weight="700" letter-spacing="0.8">TELEMETRY // LIVE</text>
  <text x="838" y="88" fill="{theme.text_dim}" font-size="10.5" text-anchor="end">{xml_escape(sync_hm)}</text>

  <rect x="542" y="104" width="94" height="60" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="589" y="132" fill="{theme.text}" font-size="20" font-weight="700" text-anchor="middle">{int(data['contributions'])}</text>
  <text x="589" y="151" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">CONTRIBS</text>

  <rect x="643" y="104" width="94" height="60" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="690" y="132" fill="{theme.text}" font-size="20" font-weight="700" text-anchor="middle">{int(data['public_repos'])}</text>
  <text x="690" y="151" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">PROJECTS</text>

  <rect x="744" y="104" width="94" height="60" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="791" y="132" fill="{endpoint_color}" font-size="14.5" font-weight="700" text-anchor="middle">{xml_escape(uptime_short)}</text>
  <text x="791" y="151" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">LIVE API</text>

  <line x1="542" y1="180" x2="838" y2="180" stroke="{theme.border}" stroke-width="1"/>
  <text x="542" y="200" fill="{theme.text_muted}" font-size="10.5" font-weight="700" letter-spacing="0.6">LANGUAGE DISTRIBUTION</text>

  {"".join(lang_rows)}

  <line x1="542" y1="366" x2="838" y2="366" stroke="{theme.border}" stroke-width="1"/>
  <text x="542" y="386" fill="{theme.text_dim}" font-size="10">Synced: {xml_escape(now_uz)}</text>
</svg>"""
    validate_svg(svg)
    return svg


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    data = fetch_telemetry(USERNAME, token)
    for theme in THEMES:
        svg = render_hero_svg(theme, data)
        out_path = ASSETS_DIR / f"terminal-hero-{theme.name}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
