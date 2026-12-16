"""companion_state · 成长记忆、好感度、情绪状态机与成就系统（纯标准库，跨端共享数据结构）。

数据存储于 `<comi_home>/companion.json`，与 `pet_config.py` 一致遵循：
- `COMI_HOME` > `~/.iven-pet`（旧目录存在即沿用）> `~/.comi-pet`
- 原子写入，损坏或缺失安全回退默认，绝不因统计文件异常影响桌宠启动。
- 绝不保存用户代码、提示词正文或敏感工作内容，不向网络上传任何数据。
"""
import copy
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import random
import time
import comi_home

VERSION = 1
BASE_DIR = Path(__file__).resolve().parent
TUNING_FILE = BASE_DIR / "companion_tuning.json"

DEFAULT_TUNING = {
    "version": 1,
    "levels": [
        {"level": 1, "min_affection": 0, "zh": "初次见面", "en": "First Meeting"},
        {"level": 2, "min_affection": 100, "zh": "有点熟悉", "en": "Getting Acquainted"},
        {"level": 3, "min_affection": 300, "zh": "摸鱼搭子", "en": "Break Buddy"},
        {"level": 4, "min_affection": 800, "zh": "工作伙伴", "en": "Work Partner"},
        {"level": 5, "min_affection": 1600, "zh": "最佳拍档", "en": "Best Partner"},
        {"level": 6, "min_affection": 3000, "zh": "形影不离", "en": "Inseparable"},
        {"level": 7, "min_affection": 6000, "zh": "灵魂搭档", "en": "Soulmate"},
    ],
    "affection": {
        "daily_first_launch": {"points": 20, "cooldown_sec": 0, "daily_cap": 20},
        "click_pet": {"points": 2, "cooldown_sec": 30, "daily_cap": 20},
        "double_click_pet": {"points": 4, "cooldown_sec": 45, "daily_cap": 24},
        "action_play": {"points": 3, "cooldown_sec": 60, "daily_cap": 24},
        "holiday_interaction": {"points": 8, "cooldown_sec": 120, "daily_cap": 32},
        "pomodoro_complete": {"points": 25, "cooldown_sec": 0, "daily_cap": 150},
        "task_completed": {"points": 15, "cooldown_sec": 10, "daily_cap": 150},
        "companion_time": {"points": 5, "cooldown_sec": 600, "daily_cap": 60},
        "achievement_unlock": {"points": 30, "cooldown_sec": 0, "daily_cap": 600},
    },
    "emotions": {
        "decay_sec": {
            "happy": 420,
            "focused": 300,
            "sleepy": 600,
            "bored": 480,
            "impatient": 360,
            "sad": 480,
            "relaxed": 420,
            "surprised": 360,
        },
        "bored_after_idle_sec": 480,
        "sleepy_after_session_sec": 10800,
        "sleepy_start_hour": 23,
        "sleepy_end_hour": 5,
    },
    "focus": {
        "default_focus_min": 25,
        "default_break_min": 5,
        "presets": [
            {"focus_min": 25, "break_min": 5},
            {"focus_min": 50, "break_min": 10},
        ],
    },
    "health_defaults": {
        "water_min": 45,
        "sedentary_min": 60,
        "eye_rest_min": 30,
        "late_night_hour": 23,
        "dnd_start": "23:00",
        "dnd_end": "08:00",
    },
}

EMOTION_PRIORITY = {
    "calm": 0,
    "bored": 1,
    "sleepy": 2,
    "relaxed": 3,
    "focused": 3,
    "happy": 4,
    "impatient": 5,
    "sad": 6,
    "surprised": 7,
}

EMOTION_LABELS = {
    "calm": ("平静", "Calm", "🐾"),
    "happy": ("开心", "Happy", "✨"),
    "focused": ("专注", "Focused", "🎬"),
    "sleepy": ("困倦", "Sleepy", "💤"),
    "bored": ("无聊", "Bored", "🧊"),
    "impatient": ("不耐烦", "Impatient", "⏳"),
    "sad": ("委屈", "Sad", "💧"),
    "relaxed": ("放松", "Relaxed", "☕"),
    "surprised": ("惊喜", "Surprised", "🎉"),
}

EMOTION_ACTION_WEIGHTS = {
    "happy": {"HAPPY": 3.0, "CELEBRATE": 3.0, "GREET": 2.5, "BOUNCE": 2.0},
    "focused": {"WORK": 2.8, "THINKING": 2.6, "REVIEW": 2.2},
    "sleepy": {"YAWN": 3.2, "DOZE": 3.0, "SLEEP": 2.0},
    "bored": {"RUBIK": 3.0, "SEARCH": 2.8, "STRETCH": 2.0},
    "impatient": {"IMPATIENT": 3.2, "WAITING": 2.5, "STOMP": 2.2},
    "sad": {"STOMP": 3.0, "FAILED": 2.6},
    "relaxed": {"STRETCH": 3.0, "RELIEVED": 2.8, "DOZE": 1.8},
    "surprised": {"GIFT_BOX": 2.6, "CELEBRATE": 3.0, "HAPPY": 2.5},
}

HALLOWEEN_ACTIONS = frozenset((
    "TRICK_OR_TREAT", "GHOST_SHEET", "VAMPIRE_CAPE", "WITCH_SPELL", "BLACK_CAT",
))
CHRISTMAS_ACTIONS = frozenset((
    "GIFT_BOX", "SANTA_HAT", "MINI_TREE", "SNOWMAN",
))
HOLIDAY_ACTIONS = HALLOWEEN_ACTIONS | CHRISTMAS_ACTIONS

# 首批 20 个成就（与设计文档 §6 一一对应；不伪造历史数据）
ACHIEVEMENTS = (
    {"id": "first_meet", "icon": "🐾", "zh": "初次见面", "en": "First Meeting",
     "desc_zh": "首次启动 Comi Pet", "desc_en": "Launch Comi Pet for the first time",
     "metric": "launches", "target": 1},
    {"id": "pat_head", "icon": "🤚", "zh": "摸摸头", "en": "Head Pat",
     "desc_zh": "首次点击或抚摸 Comi", "desc_en": "Click or pat Comi for the first time",
     "metric": "clicks", "target": 1},
    {"id": "take_off", "icon": "🚀", "zh": "起飞啦", "en": "Liftoff!",
     "desc_zh": "首次把 Comi 甩出飞行", "desc_en": "Fling Comi across the screen for the first time",
     "metric": "flings", "target": 1},
    {"id": "still_here", "icon": "📅", "zh": "今天也在", "en": "Still Here",
     "desc_zh": "连续陪伴 3 天", "desc_en": "Keep Comi company for 3 consecutive days",
     "metric": "streak_days", "target": 3},
    {"id": "old_friend", "icon": "🌿", "zh": "老朋友", "en": "Old Friend",
     "desc_zh": "累计陪伴 30 天", "desc_en": "Keep Comi company for 30 total days",
     "metric": "total_days", "target": 30},
    {"id": "hundred_days", "icon": "💯", "zh": "百日纪念", "en": "100-Day Milestone",
     "desc_zh": "累计陪伴 100 天", "desc_en": "Reach 100 total days with Comi",
     "metric": "total_days", "target": 100},
    {"id": "nine_to_five", "icon": "⏰", "zh": "朝九晚五", "en": "Nine to Five",
     "desc_zh": "累计有效陪伴 8 小时", "desc_en": "Spend 8 active hours with Comi",
     "metric": "total_companion_seconds", "target": 8 * 3600},
    {"id": "time_traveler", "icon": "⌛", "zh": "时间旅行者", "en": "Time Traveler",
     "desc_zh": "累计有效陪伴 100 小时", "desc_en": "Spend 100 active hours with Comi",
     "metric": "total_companion_seconds", "target": 100 * 3600},
    {"id": "first_action", "icon": "🎬", "zh": "第一声 Action", "en": "First Action!",
     "desc_zh": "首次完成真实工作任务", "desc_en": "Complete your first real work task",
     "metric": "tasks_completed", "target": 1},
    {"id": "clapper_master", "icon": "🎞️", "zh": "打板达人", "en": "Clapper Master",
     "desc_zh": "累计完成 100 个工作任务", "desc_en": "Complete 100 real work tasks",
     "metric": "tasks_completed", "target": 100},
    {"id": "thousand_takes", "icon": "🏆", "zh": "千次开机", "en": "1,000 Takes",
     "desc_zh": "累计完成 1000 个工作任务", "desc_en": "Complete 1,000 real work tasks",
     "metric": "tasks_completed", "target": 1000},
    {"id": "focus_rookie", "icon": "🍅", "zh": "专注新人", "en": "Focus Rookie",
     "desc_zh": "完成首轮番茄钟专注", "desc_en": "Complete your first focus Pomodoro",
     "metric": "pomodoros_completed", "target": 1},
    {"id": "deep_focus", "icon": "🎧", "zh": "心无旁骛", "en": "Deep Focus",
     "desc_zh": "累计专注 10 小时", "desc_en": "Accumulate 10 hours of focus time",
     "metric": "focus_seconds", "target": 10 * 3600},
    {"id": "work_life_balance", "icon": "☕", "zh": "劳逸结合", "en": "Work-Life Balance",
     "desc_zh": "完成 10 次完整休息", "desc_en": "Complete 10 full focus breaks",
     "metric": "breaks_completed", "target": 10},
    {"id": "multitasker", "icon": "🔀", "zh": "多线程玩家", "en": "Multitasker",
     "desc_zh": "同时接入两个工作来源", "desc_en": "Connect two active work sources simultaneously",
     "metric": "max_concurrent_sources", "target": 2},
    {"id": "all_rounder", "icon": "🌐", "zh": "全能搭档", "en": "All-Rounder",
     "desc_zh": "累计接入三个不同来源", "desc_en": "Connect 3 distinct coding-agent sources",
     "metric": "distinct_sources", "target": 3},
    {"id": "action_collector", "icon": "🎭", "zh": "动作收藏家", "en": "Action Collector",
     "desc_zh": "主动点播 20 种动作", "desc_en": "Play 20 distinct actions manually",
     "metric": "distinct_actions", "target": 20},
    {"id": "trick_or_treat_ach", "icon": "🎃", "zh": "不给糖就捣蛋", "en": "Trick or Treat",
     "desc_zh": "播放任意万圣节动作", "desc_en": "Play any Halloween action",
     "metric": "halloween_played", "target": 1},
    {"id": "merry_christmas", "icon": "🎄", "zh": "圣诞快乐", "en": "Merry Christmas",
     "desc_zh": "播放任意圣诞节动作", "desc_en": "Play any Christmas action",
     "metric": "christmas_played", "target": 1},
    {"id": "best_partner", "icon": "💖", "zh": "最佳拍档", "en": "Best Partner",
     "desc_zh": "好感度达到 Lv.5 最佳拍档", "desc_en": "Reach Lv.5 Best Partner",
     "metric": "level", "target": 5},
)
ACHIEVEMENT_MAP = {item["id"]: item for item in ACHIEVEMENTS}


def _today_str(now=None):
    return datetime.fromtimestamp(time.time() if now is None else now).strftime("%Y-%m-%d")


def _iso_utc(now=None):
    ts = time.time() if now is None else now
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def companion_path():
    override = comi_home.env("COMI_COMPANION_PATH")
    if override:
        return Path(override).expanduser()
    return comi_home.data_dir() / "companion.json"


def load_tuning(path=None):
    """读取独立好感度/情绪/专注配置；缺失或损坏时安全回落 DEFAULT_TUNING。"""
    cfg = copy.deepcopy(DEFAULT_TUNING)
    target = Path(path) if path is not None else TUNING_FILE
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return cfg
    if not isinstance(raw, dict):
        return cfg
    if isinstance(raw.get("levels"), list) and raw["levels"]:
        valid_levels = [
            lvl for lvl in raw["levels"]
            if isinstance(lvl, dict)
            and isinstance(lvl.get("level"), int)
            and isinstance(lvl.get("min_affection"), int)
            and isinstance(lvl.get("zh"), str)
            and isinstance(lvl.get("en"), str)
        ]
        if valid_levels:
            cfg["levels"] = sorted(valid_levels, key=lambda x: x["min_affection"])
    if isinstance(raw.get("affection"), dict):
        for k, rule in raw["affection"].items():
            if k in cfg["affection"] and isinstance(rule, dict):
                pts = rule.get("points")
                cd = rule.get("cooldown_sec")
                cap = rule.get("daily_cap")
                if isinstance(pts, int) and pts >= 0:
                    cfg["affection"][k]["points"] = pts
                if isinstance(cd, (int, float)) and cd >= 0:
                    cfg["affection"][k]["cooldown_sec"] = cd
                if isinstance(cap, int) and cap >= 0:
                    cfg["affection"][k]["daily_cap"] = cap
    for section in ("emotions", "focus", "health_defaults"):
        if isinstance(raw.get(section), dict):
            cfg[section].update(raw[section])
    return cfg


def default_state(now=None):
    today = _today_str(now)
    return {
        "version": VERSION,
        "affection": 0,
        "daily": {
            "date": today,
            "earned": {},
            "cooldowns": {},
            "companion_seconds": 0,
            "focus_seconds": 0,
            "pomodoros": 0,
            "tasks": 0,
        },
        "memory": {
            "first_met_date": today,
            "last_active_date": "",
            "total_days": 0,
            "streak_days": 0,
            "launches": 0,
            "total_companion_seconds": 0,
            "interactions": 0,
            "clicks": 0,
            "flings": 0,
            "tasks_completed": 0,
            "weekly_tasks": {},
            "focus_seconds": 0,
            "pomodoros_completed": 0,
            "breaks_completed": 0,
            "harness_counts": {},
            "action_counts": {},
            "distinct_actions": [],
            "sources_connected": [],
            "max_concurrent_sources": 0,
            "halloween_played": 0,
            "christmas_played": 0,
        },
        "emotion": {
            "name": "calm",
            "intensity": 0.0,
            "updated_at": float(time.time() if now is None else now),
        },
        "achievements": {},
        "preferences": {
            "focus_minutes": 25,
            "break_minutes": 5,
            "auto_next_round": False,
            "reminders": {
                "water": True,
                "sedentary": True,
                "eye_rest": True,
                "late_night": True,
            },
            "reminder_intervals_min": {
                "water": 45,
                "sedentary": 60,
                "eye_rest": 30,
            },
            "dnd_enabled": True,
            "dnd_start": "23:00",
            "dnd_end": "08:00",
            "panel_theme": "system",
            "favorites": [],
        },
    }


def _merge_dict(base, raw):
    for k, default_val in base.items():
        val = raw.get(k)
        if isinstance(default_val, dict):
            if isinstance(val, dict):
                _merge_dict(default_val, val)
        elif isinstance(default_val, list):
            if isinstance(val, list):
                base[k] = list(val)
        elif isinstance(default_val, bool):
            if isinstance(val, bool):
                base[k] = val
        elif isinstance(default_val, int):
            if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
                base[k] = val
        elif isinstance(default_val, float):
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                base[k] = float(val)
        elif isinstance(default_val, str):
            if isinstance(val, str):
                base[k] = val


def normalize_state(raw, now=None):
    state = default_state(now)
    if not isinstance(raw, dict):
        return state
    if isinstance(raw.get("affection"), int) and not isinstance(raw.get("affection"), bool):
        state["affection"] = max(0, raw["affection"])
    for key in ("daily", "memory", "emotion", "preferences"):
        if isinstance(raw.get(key), dict):
            _merge_dict(state[key], raw[key])
            # Preserve dynamic maps inside daily/memory that default to {}
            if key == "daily":
                for map_key in ("earned", "cooldowns"):
                    if isinstance(raw[key].get(map_key), dict):
                        state[key][map_key] = {
                            str(mk): mv for mk, mv in raw[key][map_key].items()
                            if isinstance(mv, (int, float)) and not isinstance(mv, bool)
                        }
            elif key == "memory":
                for map_key in ("weekly_tasks", "harness_counts", "action_counts"):
                    if isinstance(raw[key].get(map_key), dict):
                        state[key][map_key] = {
                            str(mk): int(mv) for mk, mv in raw[key][map_key].items()
                            if isinstance(mv, int) and not isinstance(mv, bool) and mv >= 0
                        }
    if isinstance(raw.get("achievements"), dict):
        state["achievements"] = {
            str(k): str(v) for k, v in raw["achievements"].items()
            if k in ACHIEVEMENT_MAP and isinstance(v, str)
        }
    if state["emotion"]["name"] not in EMOTION_PRIORITY:
        state["emotion"]["name"] = "calm"
        state["emotion"]["intensity"] = 0.0
    state["emotion"]["intensity"] = max(0.0, min(1.0, float(state["emotion"]["intensity"])))
    if state["preferences"]["panel_theme"] not in ("system", "light", "dark"):
        state["preferences"]["panel_theme"] = "system"
    return state


def load_state(path=None, now=None):
    target = Path(path) if path is not None else companion_path()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        raw = None
    return normalize_state(raw, now=now)


def save_state(state, path=None, now=None):
    target = Path(path) if path is not None else companion_path()
    clean = normalize_state(state, now=now)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f"{target.name}.tmp-{os.getpid()}")
        tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, target)
    except OSError:
        return False
    return True


def _roll_daily(state, now=None):
    today = _today_str(now)
    if state["daily"].get("date") != today:
        state["daily"] = {
            "date": today,
            "earned": {},
            "cooldowns": {},
            "companion_seconds": 0,
            "focus_seconds": 0,
            "pomodoros": 0,
            "tasks": 0,
        }
    return today


def level_info(affection, tuning=None):
    """返回 (level, title_zh, title_en, floor_affection, next_threshold_or_None)。"""
    cfg = tuning or DEFAULT_TUNING
    levels = cfg["levels"]
    current = levels[0]
    next_threshold = None
    for idx, entry in enumerate(levels):
        if affection >= entry["min_affection"]:
            current = entry
            next_threshold = levels[idx + 1]["min_affection"] if idx + 1 < len(levels) else None
    return (current["level"], current["zh"], current["en"],
            current["min_affection"], next_threshold)


def weekly_task_count(state, now=None):
    """最近 7 天（含今天）真实完成任务总数。"""
    today_d = date.fromisoformat(_today_str(now))
    cutoff = (today_d - timedelta(days=6)).isoformat()
    total = 0
    for day_str, count in state["memory"]["weekly_tasks"].items():
        if day_str >= cutoff and day_str <= today_d.isoformat():
            total += int(count)
    return total


def _trim_weekly_tasks(state, now=None):
    today_d = date.fromisoformat(_today_str(now))
    cutoff = (today_d - timedelta(days=13)).isoformat()
    wt = state["memory"]["weekly_tasks"]
    for day_str in [k for k in wt if k < cutoff]:
        del wt[day_str]


def _metric_value(state, metric, tuning=None):
    mem = state["memory"]
    if metric == "level":
        return level_info(state["affection"], tuning)[0]
    if metric == "distinct_actions":
        return len(mem["distinct_actions"])
    if metric == "distinct_sources":
        return len(mem["sources_connected"])
    return int(mem.get(metric, 0))


def evaluate_achievements(state, now=None, tuning=None):
    """按真实累计统计评估未解锁成就，绝不伪造历史进度。返回新解锁成就 dict 列表。"""
    ts_str = _iso_utc(now)
    unlocked_now = []
    for item in ACHIEVEMENTS:
        aid = item["id"]
        if aid in state["achievements"]:
            continue
        if _metric_value(state, item["metric"], tuning) >= item["target"]:
            state["achievements"][aid] = ts_str
            unlocked_now.append(item)
    return unlocked_now


def award_affection(state, reason, now=None, tuning=None):
    """按冷却与每日上限发放好感度（离线不扣减），自动处理升级与成就联动。"""
    now = time.time() if now is None else float(now)
    cfg = tuning or DEFAULT_TUNING
    _roll_daily(state, now)

    old_lvl = level_info(state["affection"], cfg)[0]
    rule = cfg["affection"].get(reason)
    added = 0
    if rule and rule["points"] > 0:
        earned_today = int(state["daily"]["earned"].get(reason, 0))
        last_ts = float(state["daily"]["cooldowns"].get(reason, -1e18))
        cd = float(rule["cooldown_sec"])
        cap = int(rule["daily_cap"])
        if now - last_ts >= cd and earned_today < cap:
            room = cap - earned_today
            added = min(int(rule["points"]), room)
            if added > 0:
                state["affection"] += added
                state["daily"]["earned"][reason] = earned_today + added
                state["daily"]["cooldowns"][reason] = now

    new_unlocked = evaluate_achievements(state, now=now, tuning=cfg)
    if new_unlocked:
        bonus_rule = cfg["affection"].get("achievement_unlock", {"points": 30})
        bonus = int(bonus_rule.get("points", 30)) * len(new_unlocked)
        if bonus > 0:
            state["affection"] += bonus
            added += bonus
        # Re-check level-gated achievements (e.g. Lv.5 best_partner)
        extra = evaluate_achievements(state, now=now, tuning=cfg)
        if extra:
            new_unlocked.extend(extra)

    new_lvl = level_info(state["affection"], cfg)[0]
    if new_lvl > old_lvl:
        trigger_emotion(state, "surprised", 0.95, now=now)

    return {
        "points_added": added,
        "leveled_up": new_lvl > old_lvl,
        "old_level": old_lvl,
        "new_level": new_lvl,
        "new_achievements": new_unlocked,
    }


def record_launch(state, now=None, tuning=None):
    """启动时更新相识天数、连续陪伴天数并尝试发放每日首启好感度。"""
    now = time.time() if now is None else float(now)
    today = _roll_daily(state, now)
    mem = state["memory"]
    mem["launches"] += 1
    if not mem["first_met_date"]:
        mem["first_met_date"] = today

    last_date = mem["last_active_date"]
    gap_days = 0
    if not last_date:
        mem["total_days"] = max(1, mem["total_days"])
        mem["streak_days"] = max(1, mem["streak_days"])
    elif last_date != today:
        try:
            d_last = date.fromisoformat(last_date)
            d_today = date.fromisoformat(today)
            gap_days = (d_today - d_last).days
        except ValueError:
            gap_days = 1
        if gap_days > 0:
            mem["total_days"] += 1
            mem["streak_days"] = mem["streak_days"] + 1 if gap_days == 1 else 1
    mem["last_active_date"] = today

    res = award_affection(state, "daily_first_launch", now=now, tuning=tuning)
    res["returning_days"] = gap_days
    return res


def tick_companion_time(state, elapsed_sec, now=None, tuning=None):
    """累计有效陪伴时长（今日/总计），满足周期后奖励好感度。"""
    now = time.time() if now is None else float(now)
    sec = max(0, int(round(elapsed_sec)))
    if sec <= 0:
        return {"points_added": 0, "leveled_up": False, "new_achievements": []}
    _roll_daily(state, now)
    state["daily"]["companion_seconds"] += sec
    state["memory"]["total_companion_seconds"] += sec
    return award_affection(state, "companion_time", now=now, tuning=tuning)


def record_interaction(state, kind, action_name=None, now=None, tuning=None):
    """记录一次用户交互（click / double_click / fling / play_action）。"""
    now = time.time() if now is None else float(now)
    _roll_daily(state, now)
    mem = state["memory"]
    mem["interactions"] += 1

    reason = "click_pet"
    if kind == "click":
        mem["clicks"] += 1
        reason = "click_pet"
        trigger_emotion(state, "happy", 0.65, now=now)
    elif kind == "double_click":
        mem["clicks"] += 1
        reason = "double_click_pet"
        trigger_emotion(state, "happy", 0.9, now=now)
    elif kind == "fling":
        mem["flings"] += 1
        reason = "click_pet"
        trigger_emotion(state, "surprised", 0.7, now=now)
    elif kind == "play_action":
        if action_name:
            counts = mem["action_counts"]
            counts[action_name] = int(counts.get(action_name, 0)) + 1
            if action_name not in mem["distinct_actions"]:
                mem["distinct_actions"].append(action_name)
            if action_name in HALLOWEEN_ACTIONS:
                mem["halloween_played"] += 1
            if action_name in CHRISTMAS_ACTIONS:
                mem["christmas_played"] += 1
        if action_name in HOLIDAY_ACTIONS:
            reason = "holiday_interaction"
            trigger_emotion(state, "surprised", 0.85, now=now)
        else:
            reason = "action_play"
            if action_name in ("HAPPY", "CELEBRATE", "GREET"):
                trigger_emotion(state, "happy", 0.75, now=now)
            elif action_name in ("STRETCH", "RELIEVED"):
                trigger_emotion(state, "relaxed", 0.7, now=now)
    return award_affection(state, reason, now=now, tuning=tuning)


def record_task_event(state, event_kind, source=None, active_sources=(), now=None, tuning=None):
    """消费宿主桥接真实事件（严格区分 turn.ended 与 task.completed）。"""
    now = time.time() if now is None else float(now)
    today = _roll_daily(state, now)
    mem = state["memory"]

    if source:
        if source not in mem["sources_connected"]:
            mem["sources_connected"].append(source)
        hc = mem["harness_counts"]
        hc[source] = int(hc.get(source, 0)) + 1

    if active_sources:
        mem["max_concurrent_sources"] = max(
            int(mem.get("max_concurrent_sources", 0)),
            len(set(active_sources)),
        )

    if event_kind in ("turn.started", "tool.started"):
        trigger_emotion(state, "focused", 0.75, now=now)
    elif event_kind == "permission.required":
        trigger_emotion(state, "impatient", 0.75, now=now)
    elif event_kind in ("turn.failed", "tool.failed"):
        trigger_emotion(state, "sad", 0.85, now=now)
    elif event_kind == "turn.ended":
        # Stop/turn.ended 不算任务成功，仅切为放松情绪，不计任务完成数、不发任务好感度
        trigger_emotion(state, "relaxed", 0.65, now=now)
    elif event_kind == "task.completed":
        mem["tasks_completed"] += 1
        state["daily"]["tasks"] += 1
        wt = mem["weekly_tasks"]
        wt[today] = int(wt.get(today, 0)) + 1
        _trim_weekly_tasks(state, now)
        trigger_emotion(state, "happy", 0.9, now=now)
        return award_affection(state, "task_completed", now=now, tuning=tuning)

    new_unlocked = evaluate_achievements(state, now=now, tuning=tuning)
    if new_unlocked:
        return award_affection(state, "achievement_unlock", now=now, tuning=tuning)
    return {"points_added": 0, "leveled_up": False, "new_achievements": []}


def record_pomodoro_complete(state, focus_seconds, now=None, tuning=None):
    now = time.time() if now is None else float(now)
    sec = max(60, int(round(focus_seconds)))
    _roll_daily(state, now)
    state["daily"]["focus_seconds"] += sec
    state["daily"]["pomodoros"] += 1
    state["memory"]["focus_seconds"] += sec
    state["memory"]["pomodoros_completed"] += 1
    trigger_emotion(state, "relaxed", 0.85, now=now)
    return award_affection(state, "pomodoro_complete", now=now, tuning=tuning)


def record_break_complete(state, now=None, tuning=None):
    now = time.time() if now is None else float(now)
    _roll_daily(state, now)
    state["memory"]["breaks_completed"] += 1
    trigger_emotion(state, "happy", 0.75, now=now)
    new_unlocked = evaluate_achievements(state, now=now, tuning=tuning)
    if new_unlocked:
        return award_affection(state, "achievement_unlock", now=now, tuning=tuning)
    return {"points_added": 0, "leveled_up": False, "new_achievements": []}


def trigger_emotion(state, name, intensity=0.8, now=None):
    """按优先级与保鲜时间更新情绪，不因低优先级事件打断当前强烈情绪。"""
    if name not in EMOTION_PRIORITY:
        return state["emotion"]["name"]
    now = time.time() if now is None else float(now)
    cur = state["emotion"]
    cur_name = cur.get("name", "calm")
    elapsed = max(0.0, now - float(cur.get("updated_at", now)))
    cur_prio = EMOTION_PRIORITY.get(cur_name, 0)
    new_prio = EMOTION_PRIORITY[name]
    if cur_name != name and elapsed < 20.0 and cur_prio > new_prio and float(cur.get("intensity", 0.0)) > 0.35:
        return cur_name
    cur["name"] = name
    cur["intensity"] = max(0.0, min(1.0, float(intensity)))
    cur["updated_at"] = now
    return name


def resolved_emotion(state, now=None, local_hour=None, idle_sec=0.0,
                     session_sec=0.0, bridge_mode=None, waiting_sec=0.0, tuning=None):
    """返回衰减与上下文融合后的当前有效情绪 (name, intensity)。"""
    now = time.time() if now is None else float(now)
    cfg = tuning or DEFAULT_TUNING
    emo_cfg = cfg["emotions"]
    cur = state["emotion"]
    name = cur.get("name", "calm")
    intensity = float(cur.get("intensity", 0.0))
    elapsed = max(0.0, now - float(cur.get("updated_at", now)))

    if name != "calm":
        decay = float(emo_cfg["decay_sec"].get(name, 420))
        decayed = intensity * max(0.0, 1.0 - elapsed / max(1.0, decay))
        if decayed < 0.15:
            name = "calm"
            intensity = 0.0
            cur["name"] = "calm"
            cur["intensity"] = 0.0
        else:
            intensity = decayed

    if bridge_mode == "waiting" and waiting_sec >= 30.0:
        return "impatient", max(intensity if name == "impatient" else 0.7, 0.7)
    if bridge_mode == "working" and EMOTION_PRIORITY.get(name, 0) <= EMOTION_PRIORITY["focused"]:
        return "focused", 0.75

    if name == "calm":
        if local_hour is None:
            local_hour = datetime.fromtimestamp(now).hour
        start_h = int(emo_cfg.get("sleepy_start_hour", 23))
        end_h = int(emo_cfg.get("sleepy_end_hour", 5))
        is_late = (local_hour >= start_h or local_hour < end_h) if start_h > end_h else (start_h <= local_hour < end_h)
        if is_late or session_sec >= float(emo_cfg.get("sleepy_after_session_sec", 10800)):
            return "sleepy", 0.65
        if idle_sec >= float(emo_cfg.get("bored_after_idle_sec", 480)):
            return "bored", 0.6
    return name, round(intensity, 3)


def emotion_action_weights(emotion_name, candidates):
    """根据当前情绪返回自动轮播动作的权重列表，供加权采样使用。"""
    boosts = EMOTION_ACTION_WEIGHTS.get(emotion_name, {})
    return [float(boosts.get(action, 1.0)) for action in candidates]


def pick_weighted_action(candidates, emotion_name, rng=None):
    if not candidates:
        return None
    weights = emotion_action_weights(emotion_name, candidates)
    chooser = rng or random
    return chooser.choices(candidates, weights=weights, k=1)[0]


def favorite_harness(state):
    counts = state["memory"].get("harness_counts") or {}
    if not counts:
        return None
    return max(counts.items(), key=lambda kv: kv[1])[0]


def favorite_action(state):
    counts = state["memory"].get("action_counts") or {}
    if not counts:
        return None
    return max(counts.items(), key=lambda kv: kv[1])[0]


def days_since_met(state, now=None):
    first = state["memory"].get("first_met_date") or _today_str(now)
    try:
        d0 = date.fromisoformat(first)
        d1 = date.fromisoformat(_today_str(now))
        return max(1, (d1 - d0).days + 1)
    except ValueError:
        return max(1, int(state["memory"].get("total_days", 1)))


def contextual_line(state, lang="zh", now=None, returning_days=0, emotion_name=None):
    """生成带陪伴记忆或当前情绪色彩的自然台词（绝不涉及敏感内容）。"""
    zh = str(lang).startswith("zh")
    days = days_since_met(state, now)
    wtasks = weekly_task_count(state, now)

    if returning_days >= 3:
        return ("好久不见，我还以为你把我忘了呢。"
                if zh else "Long time no see—I almost thought you forgot about me!")

    pool = []
    if days > 1:
        pool.append(f"今天是我们认识的第 {days} 天啦！"
                    if zh else f"Today marks day {days} since we first met!")
    if wtasks > 0:
        pool.append(f"这周已经陪你完成了 {wtasks} 个任务，辛苦啦。"
                    if zh else f"We've finished {wtasks} tasks together this week—nice work!")

    emo = emotion_name or state["emotion"].get("name", "calm")
    emo_lines = {
        "happy": ("今天心情超好，要不要再击个掌？", "Feeling super happy today!"),
        "focused": ("正在认真陪你拍这一条，冲呀！", "Focused on this take with you!"),
        "sleepy": ("有点困啦…记得别熬太晚哦。", "Getting a bit sleepy… don't stay up too late."),
        "bored": ("好安静呀，要不要点个动作陪我玩？", "It's quiet… want to pick an action together?"),
        "impatient": ("还在等你点头呢～", "Still waiting for your confirmation~"),
        "sad": ("呜…刚才卡住了，我们再试一次吧。", "Aww… hit a snag earlier. Let's try again!"),
        "relaxed": ("呼——终于收工喘口气啦。", "Phew—time for a quick breather!"),
        "surprised": ("太棒啦！又有新进展了！", "Awesome! Look at that milestone!"),
    }
    if emo in emo_lines:
        pair = emo_lines[emo]
        pool.append(pair[0] if zh else pair[1])
    if not pool:
        pool.append("今天也要一起好好加油呀！" if zh else "Let's make today a great take together!")
    return random.choice(pool)


def is_dnd_active(preferences, local_hm=None, now=None):
    if not preferences.get("dnd_enabled", True):
        return False
    if local_hm is None:
        dt = datetime.fromtimestamp(time.time() if now is None else now)
        local_hm = (dt.hour, dt.minute)
    try:
        sh, sm = (int(x) for x in str(preferences.get("dnd_start", "23:00")).split(":"))
        eh, em = (int(x) for x in str(preferences.get("dnd_end", "08:00")).split(":"))
    except ValueError:
        return False
    cur = local_hm[0] * 60 + local_hm[1]
    start = sh * 60 + sm
    end = eh * 60 + em
    if start == end:
        return False
    if start < end:
        return start <= cur < end
    return cur >= start or cur < end


def due_health_reminder(preferences, last_sent, now=None, local_hm=None, tuning=None):
    """检查是否有到点的健康提醒；返回 (kind, title_zh, body_zh, title_en, body_en) 或 None。"""
    now = time.time() if now is None else float(now)
    if is_dnd_active(preferences, local_hm=local_hm, now=now):
        return None
    reminders = preferences.get("reminders") or {}
    intervals = preferences.get("reminder_intervals_min") or {}
    cfg = tuning or DEFAULT_TUNING
    hdef = cfg["health_defaults"]

    checks = (
        ("eye_rest", int(intervals.get("eye_rest", hdef["eye_rest_min"])) * 60,
         "护眼提醒", "已经盯着屏幕好一会儿了，看看远处放松一下眼睛吧～",
         "Eye Rest", "You've been looking at the screen for a while—rest your eyes!"),
        ("water", int(intervals.get("water", hdef["water_min"])) * 60,
         "喝水提醒", "场记休息时间！喝一口水润润喉吧～",
         "Hydration Break", "Quick water break! Take a sip and stay hydrated~"),
        ("sedentary", int(intervals.get("sedentary", hdef["sedentary_min"])) * 60,
         "久坐提醒", "坐太久啦，站起来伸个懒腰走两步吧！",
         "Stretch Break", "You've been sitting a while—stand up and stretch!"),
    )
    for key, interval_sec, t_zh, b_zh, t_en, b_en in checks:
        if not reminders.get(key, True):
            continue
        prev = float(last_sent.get(key, now))
        if now - prev >= max(60, interval_sec):
            return (key, t_zh, b_zh, t_en, b_en)

    if reminders.get("late_night", True):
        dt = datetime.fromtimestamp(now) if local_hm is None else None
        hour = local_hm[0] if local_hm is not None else dt.hour
        late_h = int(hdef.get("late_night_hour", 23))
        if hour >= late_h or hour < 4:
            prev = float(last_sent.get("late_night", 0.0))
            if now - prev >= 3600:
                return ("late_night",
                        "深夜提醒", "夜深啦，注意休息，明天继续开工哦！",
                        "Late Night", "It's getting late—remember to get some rest!")
    return None


def achievement_progress(state, item, tuning=None):
    target = int(item["target"])
    val = min(target, _metric_value(state, item["metric"], tuning))
    unlocked_at = state["achievements"].get(item["id"])
    return {
        "id": item["id"],
        "icon": item["icon"],
        "zh": item["zh"],
        "en": item["en"],
        "desc_zh": item["desc_zh"],
        "desc_en": item["desc_en"],
        "unlocked": unlocked_at is not None,
        "unlocked_at": unlocked_at,
        "current": val,
        "target": target,
    }
