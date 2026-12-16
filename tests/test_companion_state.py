"""companion_state 单元测试：等级、好感度冷却上限、陪伴记忆、情绪衰减、番茄钟与 20 成就。"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import companion_state  # noqa: E402


class CompanionStateTests(unittest.TestCase):
    def test_comi_home_resolution_and_corrupt_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_home = os.environ.get("HOME")
            old_comi = os.environ.get("COMI_HOME")
            try:
                os.environ["HOME"] = tmp
                os.environ.pop("COMI_HOME", None)
                legacy = Path(tmp) / ".iven-pet"
                legacy.mkdir()
                self.assertEqual(companion_state.companion_path(), legacy / "companion.json")
                corrupt = legacy / "companion.json"
                corrupt.write_text("{broken json", encoding="utf-8")
                loaded = companion_state.load_state(corrupt, now=1_800_000_000)
                self.assertEqual(loaded["affection"], 0)
                self.assertEqual(loaded["version"], 1)
                self.assertTrue(companion_state.save_state(loaded, corrupt, now=1_800_000_000))
                self.assertEqual(json.loads(corrupt.read_text(encoding="utf-8"))["version"], 1)
            finally:
                if old_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = old_home
                if old_comi is None:
                    os.environ.pop("COMI_HOME", None)
                else:
                    os.environ["COMI_HOME"] = old_comi

    def test_levels_and_tuning_load(self):
        tuning = companion_state.load_tuning()
        self.assertEqual(companion_state.level_info(0, tuning)[:3], (1, "初次见面", "First Meeting"))
        self.assertEqual(companion_state.level_info(100, tuning)[:3], (2, "有点熟悉", "Getting Acquainted"))
        self.assertEqual(companion_state.level_info(300, tuning)[:3], (3, "摸鱼搭子", "Break Buddy"))
        self.assertEqual(companion_state.level_info(800, tuning)[:3], (4, "工作伙伴", "Work Partner"))
        self.assertEqual(companion_state.level_info(1600, tuning)[:3], (5, "最佳拍档", "Best Partner"))
        self.assertEqual(companion_state.level_info(3000, tuning)[:3], (6, "形影不离", "Inseparable"))
        self.assertEqual(companion_state.level_info(6000, tuning)[:3], (7, "灵魂搭档", "Soulmate"))

    def test_affection_cooldown_daily_cap_and_no_offline_penalty(self):
        t0 = 1_800_000_000.0
        st = companion_state.default_state(now=t0)
        companion_state.record_launch(st, now=t0)
        base_affection = st["affection"]
        # First click unlocks pat_head (+30 achievement bonus) + click (+2) = 32
        r1 = companion_state.record_interaction(st, "click", now=t0)
        self.assertEqual(r1["points_added"], 32)
        self.assertEqual(st["affection"], base_affection + 32)
        # Rapid spam within 30s cooldown awards 0
        r2 = companion_state.record_interaction(st, "click", now=t0 + 5)
        self.assertEqual(r2["points_added"], 0)
        self.assertEqual(st["affection"], base_affection + 32)
        # Daily cap for click_pet is 20 (2 pts/click -> 9 more clicks allowed, 10th gets 0)
        for i in range(1, 12):
            companion_state.record_interaction(st, "click", now=t0 + i * 35)
        self.assertEqual(st["daily"]["earned"]["click_pet"], 20)
        # Offline gap of 10 days does not deduct affection
        before = st["affection"]
        res = companion_state.record_launch(st, now=t0 + 10 * 86400)
        self.assertGreaterEqual(st["affection"], before)
        self.assertEqual(res["returning_days"], 10)
        self.assertEqual(st["memory"]["streak_days"], 1)

    def test_streak_and_total_days(self):
        day1 = 1_800_000_000.0
        st = companion_state.default_state(now=day1)
        companion_state.record_launch(st, now=day1)
        companion_state.record_launch(st, now=day1 + 86400)
        companion_state.record_launch(st, now=day1 + 2 * 86400)
        self.assertEqual(st["memory"]["total_days"], 3)
        self.assertEqual(st["memory"]["streak_days"], 3)
        self.assertIn("first_meet", st["achievements"])
        self.assertIn("still_here", st["achievements"])

    def test_turn_ended_never_counts_as_task_completed(self):
        t0 = 1_800_000_000.0
        st = companion_state.default_state(now=t0)
        r_end = companion_state.record_task_event(st, "turn.ended", source="dsh", now=t0)
        self.assertEqual(st["memory"]["tasks_completed"], 0)
        self.assertEqual(r_end["points_added"], 0)
        self.assertEqual(st["emotion"]["name"], "relaxed")

        r_done = companion_state.record_task_event(
            st, "task.completed", source="dsh", active_sources=["dsh", "zcode"], now=t0 + 25)
        self.assertEqual(st["memory"]["tasks_completed"], 1)
        self.assertEqual(companion_state.weekly_task_count(st, now=t0 + 25), 1)
        self.assertIn("first_action", st["achievements"])
        self.assertIn("multitasker", st["achievements"])
        self.assertGreater(r_done["points_added"], 0)

    def test_emotion_decay_priority_and_weights(self):
        t0 = 1_800_000_000.0
        st = companion_state.default_state(now=t0)
        companion_state.trigger_emotion(st, "sad", 0.9, now=t0)
        # Lower priority within 20s must not override fresh sad
        self.assertEqual(companion_state.trigger_emotion(st, "happy", 0.7, now=t0 + 5), "sad")
        # After decay duration, emotion settles back to calm or idle bored
        name, _ = companion_state.resolved_emotion(st, now=t0 + 1000, local_hour=14, idle_sec=600)
        self.assertEqual(name, "bored")
        weights = companion_state.emotion_action_weights("bored", ["WORK", "RUBIK", "SEARCH"])
        self.assertGreater(weights[1], weights[0])

    def test_pomodoro_and_all_20_achievements_defined(self):
        self.assertEqual(len(companion_state.ACHIEVEMENTS), 20)
        t0 = 1_800_000_000.0
        st = companion_state.default_state(now=t0)
        companion_state.record_pomodoro_complete(st, 25 * 60, now=t0)
        self.assertIn("focus_rookie", st["achievements"])
        self.assertEqual(st["memory"]["pomodoros_completed"], 1)
        companion_state.record_interaction(st, "play_action", action_name="GIFT_BOX", now=t0 + 10)
        self.assertIn("merry_christmas", st["achievements"])
        companion_state.record_interaction(st, "play_action", action_name="TRICK_OR_TREAT", now=t0 + 200)
        self.assertIn("trick_or_treat_ach", st["achievements"])

    def test_dnd_midnight_wraparound(self):
        prefs = {"dnd_enabled": True, "dnd_start": "23:00", "dnd_end": "08:00"}
        self.assertTrue(companion_state.is_dnd_active(prefs, local_hm=(23, 30)))
        self.assertTrue(companion_state.is_dnd_active(prefs, local_hm=(2, 15)))
        self.assertFalse(companion_state.is_dnd_active(prefs, local_hm=(14, 0)))

    def test_contextual_line_reflects_days_and_weekly_tasks(self):
        t0 = 1_800_000_000.0
        st = companion_state.default_state(now=t0)
        st["memory"]["first_met_date"] = companion_state._today_str(t0 - 29 * 86400)
        st["memory"]["weekly_tasks"] = {companion_state._today_str(t0): 28}
        line = companion_state.contextual_line(st, lang="zh", now=t0, returning_days=3)
        self.assertIn("好久不见", line)
        companion_state.trigger_emotion(st, "happy", 0.9, now=t0)
        line_en = companion_state.contextual_line(st, lang="en", now=t0, returning_days=0)
        self.assertTrue(any(tok in line_en for tok in ("day 30", "28 tasks", "happy")))

    def test_companion_panel_module_imports(self):
        import companion_panel
        self.assertEqual([tab[0] for tab in companion_panel.CompanionPanel.NAV_TABS],
                         ["home", "gallery", "focus", "achievements", "work", "settings"])

    def test_old_save_and_favorites(self):
        st = companion_state.default_state()
        st["preferences"].pop("favorites")
        st["affection"] = 345
        state = companion_state.normalize_state(st)
        self.assertEqual(state["preferences"]["favorites"], [])
        state["preferences"]["favorites"] = ["BLACK_CAT"]
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "companion.json"
            companion_state.save_state(state, file)
            restored = companion_state.load_state(file)
            self.assertEqual(restored["affection"], 345)
            self.assertEqual(restored["preferences"]["favorites"], ["BLACK_CAT"])


if __name__ == "__main__":
    unittest.main()
