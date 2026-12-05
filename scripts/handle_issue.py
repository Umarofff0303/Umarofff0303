"""Issue-Ops processor for reactions, guestbook entries, and Tic-Tac-Toe moves."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from generate_widgets import COORDS, render_all
from themes import sanitize_text

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "state.json"

WIN_LINES = [
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
]

REACTION_NAMES = {
    "boost": "Boost Stack",
    "fire": "Clean Code",
    "backend": "Backend Pro",
}


def check_winner(board: list[str]) -> tuple[str | None, list[int]]:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], [a, b, c]
    return None, []


def _minimax(board: list[str], is_bot: bool, depth: int) -> int:
    winner, _ = check_winner(board)
    if winner == "O":
        return 10 - depth
    if winner == "X":
        return depth - 10
    if all(cell != "" for cell in board):
        return 0

    best = -999 if is_bot else 999
    mark = "O" if is_bot else "X"
    for idx in range(9):
        if board[idx] == "":
            board[idx] = mark
            score = _minimax(board, not is_bot, depth + 1)
            board[idx] = ""
            best = max(best, score) if is_bot else min(best, score)
    return best


def choose_bot_move(board: list[str]) -> int | None:
    """Choose best move for O using Minimax (center preference on empty/early tie)."""
    empty = [i for i, v in enumerate(board) if v == ""]
    if not empty:
        return None
    if board[4] == "" and len(empty) == 8:
        return 4

    best_score = -999
    best_idx = empty[0]
    for idx in empty:
        board[idx] = "O"
        score = _minimax(board, False, 0)
        board[idx] = ""
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def _extract_guest_message(title: str, body: str) -> str:
    if title.lower().startswith("guest:"):
        raw = title.split(":", 1)[1].strip()
        if raw and raw.lower() != "your message here":
            return sanitize_text(raw, 80)

    # Parse Issue Form markdown ("### Message\n\n...")
    match = re.search(r"###\s*(?:Message|Note|Guestbook)\s*\n+([^\n#].*)", body, re.IGNORECASE)
    if match:
        candidate = sanitize_text(match.group(1), 80)
        if candidate and candidate != "_No response_":
            return candidate

    first_line = sanitize_text(body.splitlines()[0] if body.strip() else "", 80)
    return first_line


def _board_markdown(board: list[str]) -> str:
    rows = []
    for r in range(3):
        cells = []
        for c in range(3):
            idx = r * 3 + c
            cells.append(board[idx] if board[idx] else COORDS[idx])
        rows.append("| " + " | ".join(cells) + " |")
    return "| Col 1 | Col 2 | Col 3 |\n| :---: | :---: | :---: |\n" + "\n".join(rows)


def process_issue(
    state: dict[str, Any],
    *,
    title: str,
    body: str,
    user: str,
    labels: list[str] | None = None,
    date_str: str | None = None,
) -> tuple[bool, str]:
    """Process an interactive issue command against state. Mutates state in place."""
    clean_title = title.strip()
    lower_title = clean_title.lower()
    clean_user = sanitize_text(user or "guest", 24) or "guest"
    label_set = {lbl.lower() for lbl in (labels or [])}
    uz_date = date_str or datetime.now(timezone(timedelta(hours=5))).strftime("%Y-%m-%d")

    # 1. Reaction command
    if lower_title.startswith("react:"):
        key = lower_title.split(":", 1)[1].strip()
        if key not in REACTION_NAMES:
            return True, f"Unknown reaction `{key}`. Supported: `boost`, `fire`, `backend`."
        reactions = state.setdefault("reactions", {"boost": 0, "fire": 0, "backend": 0})
        reactions[key] = int(reactions.get(key, 0)) + 1
        state["last_reactor"] = clean_user
        return (
            True,
            f"Recorded **{REACTION_NAMES[key]}** boost from @{clean_user}! Current count: **{reactions[key]}**.",
        )

    # 2. Guestbook command
    if lower_title.startswith("guest:") or "guestbook" in label_set:
        msg = _extract_guest_message(clean_title, body)
        if not msg:
            return True, f"Hi @{clean_user} — your guestbook message was empty, so nothing was posted."
        entries = state.setdefault("guestbook", [])
        entries.insert(0, {"user": clean_user, "date": uz_date, "message": msg})
        state["guestbook"] = entries[:20]
        state["total_pings"] = int(state.get("total_pings", 0)) + 1
        return True, f'Guestbook updated! Added note from @{clean_user}: `"{msg}"`.'

    # 3. Game reset
    if lower_title == "game:reset":
        game = state.setdefault("game", {})
        game["board"] = [""] * 9
        game["status"] = "active"
        game["winner"] = None
        game["win_line"] = []
        game["last_move"] = f"Board reset by @{clean_user}"
        return True, f"Board reset by @{clean_user}! Visitors (`X`) move first.\n\n{_board_markdown(game['board'])}"

    # 4. Tic-Tac-Toe move
    if lower_title.startswith("move:"):
        coord = lower_title.split(":", 1)[1].strip().upper()
        if coord not in COORDS:
            return True, f"Invalid cell `{coord}`. Choose one of `A1`–`C3`."

        game = state.setdefault("game", {})
        board = list(game.get("board", [""] * 9))
        while len(board) < 9:
            board.append("")
        scores = game.setdefault("scores", {"visitors": 0, "draws": 0, "bot": 0})

        if game.get("status", "active") != "active":
            return (
                True,
                f"This round is already finished! Click **New Game** on the profile README to start a fresh round.\n\n{_board_markdown(board)}",
            )

        idx = COORDS.index(coord)
        if board[idx] != "":
            return True, f"Cell `{coord}` is already occupied (`{board[idx]}`). Try another empty cell!\n\n{_board_markdown(board)}"

        board[idx] = "X"
        winner, win_line = check_winner(board)
        if winner == "X":
            game["board"] = board
            game["status"] = "won"
            game["winner"] = "X"
            game["win_line"] = win_line
            game["rounds"] = int(game.get("rounds", 0)) + 1
            scores["visitors"] = int(scores.get("visitors", 0)) + 1
            game["last_move"] = f"@{clean_user} played {coord} and WON!"
            return True, f"Victory! @{clean_user} (`X`) won on `{coord}`!\n\n{_board_markdown(board)}"

        if all(cell != "" for cell in board):
            game["board"] = board
            game["status"] = "draw"
            game["winner"] = None
            game["win_line"] = []
            game["rounds"] = int(game.get("rounds", 0)) + 1
            scores["draws"] = int(scores.get("draws", 0)) + 1
            game["last_move"] = f"@{clean_user} played {coord} -> Draw!"
            return True, f"Draw game after @{clean_user} played `{coord}`!\n\n{_board_markdown(board)}"

        bot_idx = choose_bot_move(board)
        bot_coord = COORDS[bot_idx] if bot_idx is not None else "-"
        if bot_idx is not None:
            board[bot_idx] = "O"

        winner, win_line = check_winner(board)
        game["board"] = board
        if winner == "O":
            game["status"] = "won"
            game["winner"] = "O"
            game["win_line"] = win_line
            game["rounds"] = int(game.get("rounds", 0)) + 1
            scores["bot"] = int(scores.get("bot", 0)) + 1
            game["last_move"] = f"@{clean_user}->{coord}, Bot->{bot_coord} (Bot won)"
            return True, f"@{clean_user} played `{coord}`, Bot (`O`) responded `{bot_coord}` and won!\n\n{_board_markdown(board)}"

        if all(cell != "" for cell in board):
            game["status"] = "draw"
            game["winner"] = None
            game["win_line"] = []
            game["rounds"] = int(game.get("rounds", 0)) + 1
            scores["draws"] = int(scores.get("draws", 0)) + 1
            game["last_move"] = f"@{clean_user}->{coord}, Bot->{bot_coord} (Draw)"
            return True, f"@{clean_user} played `{coord}`, Bot (`O`) responded `{bot_coord}` — Draw!\n\n{_board_markdown(board)}"

        game["status"] = "active"
        game["winner"] = None
        game["win_line"] = []
        game["last_move"] = f"@{clean_user}->{coord}, Bot->{bot_coord}"
        return True, f"Move recorded: @{clean_user} played `{coord}`, Bot (`O`) played `{bot_coord}`.\n\n{_board_markdown(board)}"

    # Unrelated human issue — leave open untouched
    return False, ""


def main() -> None:
    title = os.environ.get("ISSUE_TITLE", "")
    body = os.environ.get("ISSUE_BODY", "")
    user = os.environ.get("ISSUE_USER", "")
    labels_json = os.environ.get("ISSUE_LABELS_JSON", "[]")
    try:
        labels = [str(x) for x in json.loads(labels_json)]
    except Exception:
        labels = []

    if "[bot]" in user.lower():
        _write_outputs(False, "")
        return

    state = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    handled, reply = process_issue(state, title=title, body=body, user=user, labels=labels)
    if handled:
        DATA_FILE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        render_all(state)
    _write_outputs(handled, reply)


def _write_outputs(handled: bool, reply: str) -> None:
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output:
        with open(gh_output, "a", encoding="utf-8") as f:
            f.write(f"handled={'true' if handled else 'false'}\n")
            f.write("reply<<__EOF_REPLY__\n")
            f.write(reply + "\n")
            f.write("__EOF_REPLY__\n")
    else:
        print(json.dumps({"handled": handled, "reply": reply}, indent=2))


if __name__ == "__main__":
    main()
