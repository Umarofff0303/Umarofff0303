"""Render interactive wall, Tic-Tac-Toe board, and web terminal banner SVGs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from themes import THEMES, Theme, sanitize_text, validate_svg, xml_escape

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "state.json"
ASSETS_DIR = ROOT / "assets"
COORDS = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"]


def load_state(path: Path = DATA_FILE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def render_interactive_wall(theme: Theme, state: dict[str, Any]) -> str:
    reactions = state.get("reactions", {})
    boost = int(reactions.get("boost", 0))
    fire = int(reactions.get("fire", 0))
    backend = int(reactions.get("backend", 0))
    max_react = max(boost, fire, backend, 1)

    reaction_defs = [
        ("BOOST STACK", boost, theme.accent),
        ("CLEAN CODE", fire, theme.amber),
        ("BACKEND PRO", backend, theme.green),
    ]

    reaction_rows = []
    for idx, (label, count, color) in enumerate(reaction_defs):
        y = 86 + idx * 54
        bar_w = max(12.0, min(258.0, (count / max_react) * 258.0))
        reaction_rows.append(
            f'<rect x="24" y="{y}" width="286" height="46" rx="8" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>'
            f'<text x="38" y="{y + 22}" fill="{theme.text}" font-size="11.5" font-weight="700">{xml_escape(label)}</text>'
            f'<text x="296" y="{y + 22}" fill="{color}" font-size="12.5" font-weight="700" text-anchor="end">{count}</text>'
            f'<rect x="38" y="{y + 32}" width="258" height="4" rx="2" fill="{theme.bar_track}"/>'
            f'<rect x="38" y="{y + 32}" width="{bar_w:.1f}" height="4" rx="2" fill="{color}"/>'
        )

    entries = state.get("guestbook", [])[:4]
    feed_rows = []
    for idx in range(4):
        y = 86 + idx * 44
        if idx < len(entries):
            entry = entries[idx]
            date_str = sanitize_text(entry.get("date", "----"), 10)[5:] or "live"
            user_str = sanitize_text(entry.get("user", "guest"), 16)
            msg_budget = max(20, 50 - len(user_str))
            msg_str = sanitize_text(entry.get("message", ""), msg_budget)
            feed_rows.append(
                f'<rect x="330" y="{y}" width="526" height="36" rx="6" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>'
                f'<text x="344" y="{y + 22}" font-size="11">'
                f'<tspan fill="{theme.text_dim}">[{xml_escape(date_str)}]</tspan> '
                f'<tspan fill="{theme.accent}" font-weight="700">@{xml_escape(user_str)}:</tspan> '
                f'<tspan fill="{theme.text}">{xml_escape(msg_str)}</tspan>'
                f'</text>'
            )
        else:
            feed_rows.append(
                f'<rect x="330" y="{y}" width="526" height="36" rx="6" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-dasharray="4 4" stroke-width="1"/>'
                f'<text x="344" y="{y + 22}" fill="{theme.text_dim}" font-size="11">[slot open] — click "Leave Guestbook Ping" below to post</text>'
            )

    total_pings = int(state.get("total_pings", len(entries)))
    last_reactor = sanitize_text(state.get("last_reactor", "none"), 20)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="290" viewBox="0 0 880 290" role="img" aria-label="Interactive Guestbook and Reactions">
  <defs>
    <style>
      text {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
    </style>
  </defs>
  <rect x="8" y="8" width="864" height="274" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>
  <path d="M 8 22 Q 8 8 22 8 L 858 8 Q 872 8 872 22 L 872 46 L 8 46 Z" fill="{theme.header_bg}"/>
  <line x1="8" y1="46" x2="872" y2="46" stroke="{theme.border}" stroke-width="1"/>

  <text x="24" y="31" fill="{theme.green}" font-size="12" font-weight="700">$</text>
  <text x="40" y="31" fill="{theme.text}" font-size="12" font-weight="600">tail -f /var/log/guestbook.log</text>
  <rect x="698" y="15" width="158" height="22" rx="11" fill="{theme.accent_soft}" stroke="{theme.accent}" stroke-opacity="0.4" stroke-width="1"/>
  <text x="777" y="30" fill="{theme.accent}" font-size="10.5" font-weight="700" text-anchor="middle">ISSUE-OPS LIVE</text>

  <text x="24" y="72" fill="{theme.text_muted}" font-size="10.5" font-weight="700" letter-spacing="0.6">REACTION TELEMETRY</text>
  {"".join(reaction_rows)}
  <text x="24" y="266" fill="{theme.text_dim}" font-size="10.5">Last boost: @{xml_escape(last_reactor)}</text>

  <text x="330" y="72" fill="{theme.text_muted}" font-size="10.5" font-weight="700" letter-spacing="0.6">GUESTBOOK STREAM</text>
  <text x="856" y="72" fill="{theme.text_dim}" font-size="10.5" text-anchor="end">Total pings: {total_pings}</text>
  {"".join(feed_rows)}
  <text x="330" y="266" fill="{theme.text_dim}" font-size="10.5">1-click Issue-Ops · Auto-verified &amp; closed by GitHub Actions</text>
</svg>"""
    validate_svg(svg)
    return svg


def render_tictactoe(theme: Theme, state: dict[str, Any]) -> str:
    game = state.get("game", {})
    board = list(game.get("board", [""] * 9))
    while len(board) < 9:
        board.append("")
    status = game.get("status", "active")
    winner = game.get("winner")
    win_line = set(game.get("win_line", []))
    scores = game.get("scores", {})
    last_move = sanitize_text(game.get("last_move", "Waiting for move"), 62)
    rounds = int(game.get("rounds", 0))

    if status == "won" and winner == "X":
        banner_text = "ROUND OVER — VISITORS (X) WIN! Click [New Game] below"
        banner_color = theme.green
        banner_bg = theme.green_soft
    elif status == "won" and winner == "O":
        banner_text = "ROUND OVER — BOT (O) WINS! Click [New Game] to rematch"
        banner_color = theme.amber
        banner_bg = theme.panel_bg_alt
    elif status == "draw":
        banner_text = "ROUND OVER — DRAW! Click [New Game] to play again"
        banner_color = theme.purple
        banner_bg = theme.panel_bg_alt
    else:
        banner_text = "YOUR TURN (X) — Click any open cell A1–C3 below!"
        banner_color = theme.accent
        banner_bg = theme.accent_soft

    cells = []
    for idx in range(9):
        row = idx // 3
        col = idx % 3
        x = 34 + col * 70
        y = 28 + row * 70
        mark = board[idx]
        is_win = idx in win_line
        cell_stroke = theme.green if is_win else theme.border
        cell_fill = theme.green_soft if is_win else theme.panel_bg
        cells.append(
            f'<rect x="{x}" y="{y}" width="64" height="64" rx="8" fill="{cell_fill}" stroke="{cell_stroke}" stroke-width="{2 if is_win else 1.2}"/>'
            f'<text x="{x + 7}" y="{y + 15}" fill="{theme.text_dim}" font-size="9" font-weight="600">{COORDS[idx]}</text>'
        )
        if mark == "X":
            cells.append(
                f'<text x="{x + 32}" y="{y + 47}" fill="{theme.accent}" font-size="30" font-weight="700" text-anchor="middle">X</text>'
            )
        elif mark == "O":
            cells.append(
                f'<text x="{x + 32}" y="{y + 47}" fill="{theme.green}" font-size="30" font-weight="700" text-anchor="middle">O</text>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="260" viewBox="0 0 880 260" role="img" aria-label="Interactive Tic-Tac-Toe Arena">
  <defs>
    <style>
      text {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
    </style>
  </defs>
  <rect x="8" y="8" width="864" height="244" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>

  {"".join(cells)}

  <rect x="264" y="28" width="592" height="204" rx="10" fill="{theme.panel_bg}" stroke="{theme.border}" stroke-width="1"/>
  <text x="284" y="54" fill="{theme.text}" font-size="13" font-weight="700">NODE ARENA // COMMUNITY TIC-TAC-TOE</text>
  <text x="836" y="54" fill="{theme.text_dim}" font-size="10.5" text-anchor="end">Rounds: {rounds}</text>

  <rect x="284" y="68" width="552" height="34" rx="7" fill="{banner_bg}" stroke="{banner_color}" stroke-opacity="0.45" stroke-width="1"/>
  <text x="298" y="89" fill="{banner_color}" font-size="11.5" font-weight="700">{xml_escape(banner_text)}</text>

  <rect x="284" y="116" width="176" height="58" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="372" y="144" fill="{theme.accent}" font-size="20" font-weight="700" text-anchor="middle">{int(scores.get('visitors', 0))}</text>
  <text x="372" y="162" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">VISITORS (X)</text>

  <rect x="472" y="116" width="176" height="58" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="560" y="144" fill="{theme.purple}" font-size="20" font-weight="700" text-anchor="middle">{int(scores.get('draws', 0))}</text>
  <text x="560" y="162" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">DRAWS</text>

  <rect x="660" y="116" width="176" height="58" rx="8" fill="{theme.panel_bg_alt}" stroke="{theme.border}" stroke-width="1"/>
  <text x="748" y="144" fill="{theme.green}" font-size="20" font-weight="700" text-anchor="middle">{int(scores.get('bot', 0))}</text>
  <text x="748" y="162" fill="{theme.text_muted}" font-size="9.5" font-weight="600" text-anchor="middle">BOT (O)</text>

  <text x="284" y="197" fill="{theme.text}" font-size="11">Last: {xml_escape(last_move)}</text>
  <text x="284" y="216" fill="{theme.text_dim}" font-size="10">Minimax AI Engine · Every move via GitHub Actions updates this SVG</text>
</svg>"""
    validate_svg(svg)
    return svg


def render_banner(theme: Theme) -> str:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="116" viewBox="0 0 880 116" role="img" aria-label="Launch Interactive Web Terminal">
  <defs>
    <style>
      text {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      }}
      @keyframes shimmer {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.72; }}
      }}
      .cta {{ animation: shimmer 2.4s ease-in-out infinite; }}
    </style>
  </defs>
  <rect x="8" y="8" width="864" height="100" rx="14" fill="{theme.panel_bg}" stroke="{theme.accent}" stroke-opacity="0.5" stroke-width="1.5"/>
  <text x="32" y="42" fill="{theme.accent}" font-size="14" font-weight="700">&gt;_ INTERACTIVE TERMINAL PORTFOLIO // umarofff0303.github.io</text>
  <text x="32" y="68" fill="{theme.text}" font-size="11.5">Run commands in browser:  whoami  ·  projects  ·  arch avto-poisk  ·  curl /api/health  ·  snake</text>
  <text x="32" y="88" fill="{theme.text_dim}" font-size="10.5">Live GitHub API explorer + endpoint playground + mini-game</text>

  <rect x="668" y="34" width="180" height="46" rx="10" fill="{theme.accent}" class="cta"/>
  <text x="758" y="62" fill="#ffffff" font-size="12.5" font-weight="700" text-anchor="middle">LAUNCH SHELL →</text>
</svg>"""
    validate_svg(svg)
    return svg


def render_snake_placeholder(theme: Theme) -> str:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="120" viewBox="0 0 880 120" role="img" aria-label="Contribution Snake">
  <rect x="8" y="8" width="864" height="104" rx="14" fill="{theme.card_bg}" stroke="{theme.border}" stroke-width="1.5"/>
  <text x="440" y="65" fill="{theme.text_muted}" font-family="monospace" font-size="12" text-anchor="middle">Contribution snake refreshing via GitHub Actions…</text>
</svg>"""
    validate_svg(svg)
    return svg


def render_all(state: dict[str, Any] | None = None) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    current = state if state is not None else load_state()
    for theme in THEMES:
        (ASSETS_DIR / f"interactive-wall-{theme.name}.svg").write_text(
            render_interactive_wall(theme, current), encoding="utf-8"
        )
        (ASSETS_DIR / f"tictactoe-{theme.name}.svg").write_text(
            render_tictactoe(theme, current), encoding="utf-8"
        )
        (ASSETS_DIR / f"web-terminal-banner-{theme.name}.svg").write_text(
            render_banner(theme), encoding="utf-8"
        )
        snake_name = "github-snake-dark.svg" if theme.name == "dark" else "github-snake.svg"
        snake_path = ASSETS_DIR / snake_name
        if not snake_path.exists():
            snake_path.write_text(render_snake_placeholder(theme), encoding="utf-8")


if __name__ == "__main__":
    render_all()
    print("Generated widget SVGs.")
