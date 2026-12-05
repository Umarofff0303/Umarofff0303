"""Automated unit tests for SVG generators and Issue-Ops handler."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_animations import (
    FALLBACK_ACTIVITY,
    render_activity_pulse,
    render_animated_header,
    render_tech_orbit,
)
from generate_hero import FALLBACK_TELEMETRY, render_hero_svg
from generate_widgets import render_banner, render_interactive_wall, render_tictactoe
from handle_issue import choose_bot_move, process_issue
from themes import DARK_THEME, LIGHT_THEME, THEMES, validate_svg


class TestProfileGenerators(unittest.TestCase):
    def setUp(self) -> None:
        self.base_state = {
            "reactions": {"boost": 1, "fire": 1, "backend": 1},
            "last_reactor": "Umarofff0303",
            "guestbook": [
                {"user": "Umarofff0303", "date": "2026-12-05", "message": "Terminal online."}
            ],
            "total_pings": 1,
            "game": {
                "board": ["", "", "", "", "", "", "", "", ""],
                "status": "active",
                "winner": None,
                "win_line": [],
                "last_move": "Waiting",
                "scores": {"visitors": 0, "draws": 0, "bot": 0},
                "rounds": 0,
            },
        }

    def test_hero_svg_valid_and_escapes_special_chars(self) -> None:
        payload = copy.deepcopy(FALLBACK_TELEMETRY)
        payload["languages"] = [("C<&>", 50.0), ("TypeScript", 50.0)]
        for theme in THEMES:
            svg = render_hero_svg(theme, payload)
            validate_svg(svg)
            self.assertIn("Umarofff0303", svg)
            self.assertIn("C&lt;&amp;&gt;", svg)

    def test_widgets_escape_xss_and_xml_injection(self) -> None:
        state = copy.deepcopy(self.base_state)
        handled, reply = process_issue(
            state,
            title='guest:<script>alert("xss")</script> & "test"',
            body="",
            user='attacker<img src=x>',
            date_str="2026-12-05",
        )
        self.assertTrue(handled)
        self.assertIn("Guestbook updated", reply)
        for theme in (DARK_THEME, LIGHT_THEME):
            wall = render_interactive_wall(theme, state)
            validate_svg(wall)
            self.assertNotIn("<script>", wall)
            ttt = render_tictactoe(theme, state)
            validate_svg(ttt)
            banner = render_banner(theme)
            validate_svg(banner)

    def test_reaction_increment(self) -> None:
        state = copy.deepcopy(self.base_state)
        before = state["reactions"]["fire"]
        handled, _ = process_issue(state, title="react:fire", body="", user="alice")
        self.assertTrue(handled)
        self.assertEqual(state["reactions"]["fire"], before + 1)
        self.assertEqual(state["last_reactor"], "alice")

    def test_guestbook_form_body_extraction(self) -> None:
        state = copy.deepcopy(self.base_state)
        handled, reply = process_issue(
            state,
            title="Guestbook Note",
            body="### Message\n\nAwesome backend stack!",
            user="bob",
            labels=["guestbook"],
            date_str="2026-12-05",
        )
        self.assertTrue(handled)
        self.assertIn("Awesome backend stack!", reply)
        self.assertEqual(state["guestbook"][0]["user"], "bob")

    def test_tictactoe_move_and_reset(self) -> None:
        state = copy.deepcopy(self.base_state)
        handled, reply = process_issue(state, title="move:A1", body="", user="player1")
        self.assertTrue(handled)
        self.assertIn("Move recorded", reply)
        self.assertEqual(state["game"]["board"][0], "X")
        self.assertEqual(state["game"]["board"][4], "O")

        # Duplicate occupied cell rejected safely
        handled2, reply2 = process_issue(state, title="move:A1", body="", user="player2")
        self.assertTrue(handled2)
        self.assertIn("already occupied", reply2)

        # Reset restores blank board
        handled3, _ = process_issue(state, title="game:reset", body="", user="player1")
        self.assertTrue(handled3)
        self.assertEqual(state["game"]["board"], [""] * 9)
        self.assertEqual(state["game"]["status"], "active")

    def test_minimax_blocks_immediate_win(self) -> None:
        board = ["X", "X", "", "", "O", "", "", "", ""]
        self.assertEqual(choose_bot_move(board), 2)

    def test_unrelated_issue_is_ignored(self) -> None:
        state = copy.deepcopy(self.base_state)
        handled, reply = process_issue(
            state,
            title="Question about AvtoPoisk Docker setup",
            body="How do I configure Meilisearch?",
            user="dev",
        )
        self.assertFalse(handled)
        self.assertEqual(reply, "")

    def test_animated_svgs_valid_and_escaped(self) -> None:
        activity = copy.deepcopy(FALLBACK_ACTIVITY)
        activity["recent_commits"] = [("repo<x>", 'fix & <deploy> "test"')]
        for theme in THEMES:
            hdr = render_animated_header(theme)
            validate_svg(hdr)
            orbit = render_tech_orbit(theme)
            validate_svg(orbit)
            self.assertIn("animateTransform", orbit)
            pulse = render_activity_pulse(theme, activity)
            validate_svg(pulse)
            self.assertIn("repo&lt;x&gt;", pulse)
            self.assertIn("&amp;", pulse)


if __name__ == "__main__":
    unittest.main(verbosity=2)
