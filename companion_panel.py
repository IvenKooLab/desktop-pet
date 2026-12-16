"""companion_panel · 轻量级 Comi Pet 独立管理面板（纯标准库 Tkinter）。

设计原则：
- 淡紫 / 青蓝 / 暖白品牌配色，支持浅色 / 深色 / 跟随系统；
- 圆角风格卡片、克制留白、无重量级运行时依赖；
- 六大分区：我的可米 / 动作图鉴 / 专注陪伴 / 成就收藏 / 工作联动 / 个性设置；
- 独立于 DSH 运行，中英文实时同步。
"""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import ttk
import companion_state
from bridge_display import SOURCES

LIGHT_PALETTE = {
    "bg": "#f7f4fc",
    "sidebar": "#eee8f8",
    "card": "#fcfbfe",
    "card_alt": "#f3eefb",
    "border": "#dfd5ef",
    "text": "#2a2338",
    "muted": "#6f6484",
    "accent": "#7c60b8",
    "accent_soft": "#e7dff7",
    "cyan": "#2596b8",
    "heart": "#d65d7a",
    "ok": "#3a946b",
    "warn": "#cc8820",
    "bar_bg": "#e6def3",
}

DARK_PALETTE = {
    "bg": "#181622",
    "sidebar": "#211e2e",
    "card": "#262336",
    "card_alt": "#2f2b42",
    "border": "#3c3654",
    "text": "#f1edf8",
    "muted": "#a89ec0",
    "accent": "#9e83dc",
    "accent_soft": "#342c4d",
    "cyan": "#44b5d6",
    "heart": "#e87895",
    "ok": "#50b889",
    "warn": "#e5a63c",
    "bar_bg": "#36314c",
}


def detect_system_dark():
    if sys.platform == "darwin":
        try:
            out = subprocess.check_output(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                stderr=subprocess.DEVNULL, text=True, timeout=1.0,
            )
            return "dark" in out.lower()
        except Exception:
            return False
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return val == 0
        except Exception:
            return False
    return False


def format_duration(seconds, zh=True):
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    mins = rem // 60
    if zh:
        return f"{hours}h {mins:02d}m" if hours else f"{mins}m"
    return f"{hours}h {mins:02d}m" if hours else f"{mins}m"


class CompanionPanel:
    """独立轻量化管理面板，由 Pet 按需创建/唤起。"""

    NAV_TABS = (
        ("home", "我的可米", "My Comi"),
        ("gallery", "动作图鉴", "Moves"),
        ("focus", "专注陪伴", "Focus & Health"),
        ("achievements", "成就收藏", "Achievements"),
        ("work", "工作联动", "Work Bridge"),
        ("settings", "个性设置", "Preferences"),
    )

    def __init__(self, root, callbacks):
        self.root = root
        self.cb = callbacks
        self.win = None
        self.active_tab = "home"
        self.chosen = None
        self.favorites_only = False
        self._nav_buttons = {}
        self._body = None
        self._preview_idx = 0
        self._preview_job = None
        self._refresh_job = None
        self._preview_label = None
        self._status_vars = {}

    def is_open(self):
        return self.win is not None and bool(self.win.winfo_exists())

    def open(self, tab="home"):
        if tab in dict((t[0], True) for t in self.NAV_TABS):
            self.active_tab = tab
        if self.is_open():
            self.win.deiconify()
            self.win.lift()
            self._render_tab()
            return
        w = tk.Toplevel(self.root)
        w.title(self._t("Comi Pet · 陪伴中心", "Comi Pet · Companion"))
        w.geometry("720x500")
        w.minsize(640, 440)
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.win = w
        self._build_chrome()
        self._render_tab()
        self._schedule_refresh()
        self._schedule_preview()

    def close(self):
        if self._preview_job and self.win:
            try:
                self.win.after_cancel(self._preview_job)
            except Exception:
                pass
            self._preview_job = None
        if self._refresh_job and self.win:
            try:
                self.win.after_cancel(self._refresh_job)
            except Exception:
                pass
            self._refresh_job = None
        if self.win:
            try:
                self.win.destroy()
            except Exception:
                pass
            self.win = None

    def refresh_if_open(self):
        if self.is_open():
            self._apply_theme_chrome()
            self._render_tab()

    def _zh(self):
        return bool(self.cb["is_zh"]())

    def _t(self, zh, en):
        return zh if self._zh() else en

    def _palette(self):
        st = self.cb["get_state"]()
        mode = st["preferences"].get("panel_theme", "system")
        dark = detect_system_dark() if mode == "system" else (mode == "dark")
        return DARK_PALETTE if dark else LIGHT_PALETTE

    def _build_chrome(self):
        p = self._palette()
        self.win.configure(bg=p["bg"])
        for child in self.win.winfo_children():
            child.destroy()

        outer = tk.Frame(self.win, bg=p["bg"])
        outer.pack(fill="both", expand=True)
        self._outer = outer

        sidebar = tk.Frame(outer, bg=p["sidebar"], width=156)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self._sidebar = sidebar

        brand = tk.Frame(sidebar, bg=p["sidebar"])
        brand.pack(fill="x", padx=14, pady=(18, 12))
        tk.Label(brand, text="Comi Pet", font=("Segoe UI", 14, "bold"),
                 fg=p["accent"], bg=p["sidebar"]).pack(anchor="w")
        tk.Label(brand, text=self._t("专属陪伴工作台", "Desktop Companion"),
                 font=("Segoe UI", 9), fg=p["muted"], bg=p["sidebar"]).pack(anchor="w", pady=(2, 0))

        self._nav_buttons = {}
        for key, zh, en in self.NAV_TABS:
            btn = tk.Button(
                sidebar, text=self._t(zh, en), anchor="w", relief="flat", bd=0,
                font=("Segoe UI", 10, "bold" if key == self.active_tab else "normal"),
                padx=14, pady=9, cursor="hand2",
                command=lambda k=key: self._select_tab(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_buttons[key] = btn

        self._body = tk.Frame(outer, bg=p["bg"])
        self._body.pack(side="left", fill="both", expand=True, padx=16, pady=16)
        self._apply_theme_chrome()

    def _apply_theme_chrome(self):
        if not self.is_open():
            return
        p = self._palette()
        for key, zh, en in self.NAV_TABS:
            btn = self._nav_buttons.get(key)
            if not btn:
                continue
            active = (key == self.active_tab)
            btn.configure(
                text=self._t(zh, en),
                bg=p["accent_soft"] if active else p["sidebar"],
                fg=p["accent"] if active else p["text"],
                activebackground=p["accent_soft"],
                activeforeground=p["accent"],
                font=("Segoe UI", 10, "bold" if active else "normal"),
            )

    def _select_tab(self, key):
        self.active_tab = key
        self._apply_theme_chrome()
        self._render_tab()

    def _schedule_preview(self):
        if not self.is_open():
            return
        if self.active_tab == "home" and self._preview_label is not None:
            frames = self.cb["preview_frames"]()
            if frames:
                self._preview_idx = (self._preview_idx + 1) % len(frames)
                try:
                    self._preview_label.configure(image=frames[self._preview_idx])
                except Exception:
                    pass
        self._preview_job = self.win.after(220, self._schedule_preview)

    def _schedule_refresh(self):
        if not self.is_open():
            return
        if self.active_tab == "focus":
            self._update_focus_readout()
        self._refresh_job = self.win.after(1000, self._schedule_refresh)

    def _card(self, parent, p, pad=12):
        frame = tk.Frame(parent, bg=p["card"], highlightbackground=p["border"],
                         highlightthickness=1, padx=pad, pady=pad)
        return frame

    def _render_tab(self):
        if not self.is_open() or self._body is None:
            return
        p = self._palette()
        self.win.configure(bg=p["bg"])
        self._body.configure(bg=p["bg"])
        for child in self._body.winfo_children():
            child.destroy()
        self._preview_label = None
        self._status_vars = {}

        if self.active_tab == "home":
            self._render_home(p)
        elif self.active_tab == "gallery":
            self._render_gallery(p)
        elif self.active_tab == "focus":
            self._render_focus(p)
        elif self.active_tab == "achievements":
            self._render_achievements(p)
        elif self.active_tab == "work":
            self._render_work(p)
        else:
            self._render_settings(p)

    # ---------- 1. 我的可米 ----------
    def _render_gallery(self, p):
        import time
        saved = self.cb["get_state"]()["preferences"].get("favorites", [])
        moves = [k for k in self.cb["moves"]() if not self.favorites_only or k in saved]
        if self.chosen not in moves:
            self.chosen = moves[0] if moves else None
        box = self._card(self._body, p)
        box.pack(expand=True, fill="both")
        row = tk.Frame(box, bg=p["card"])
        row.pack(pady=15)
        def select(event):
            self.chosen = moves[combo.current()]
            self._render_tab()
        def toggle_filter():
            self.favorites_only = not self.favorites_only
            self._render_tab()
        labels = {'CHEER': '打板', 'SPIN': '观察四周', 'RUN': '小跳快走', 'SHY': '害羞', 'BOUNCE': '弹跳', 'HAPPY': '开心', 'GREET': '挥手打招呼', 'THINKING': '苦思冥想', 'WORK': '工作', 'REVIEW': '检查', 'WAITING': '等待', 'IMPATIENT': '等待不耐烦', 'TOKEN_LOW': '额度不足（表演）', 'RELIEVED': '松口气', 'FAILED': '失落', 'STRETCH': '伸懒腰', 'DOZE': '打瞌睡', 'RUBIK': '玩魔方', 'YAWN': '困倦眨眼', 'STOMP': '委屈表情', 'CELEBRATE': '挥手庆祝', 'SEARCH': '左右观察', 'TRICK_OR_TREAT': '不给糖就捣蛋', 'GHOST_SHEET': '白布幽灵', 'VAMPIRE_CAPE': '吸血鬼披风亮相', 'WITCH_SPELL': '小女巫施法', 'BLACK_CAT': '黑猫', 'GIFT_BOX': '拆圣诞礼物', 'SANTA_HAT': '戴圣诞帽', 'MINI_TREE': '点亮圣诞树', 'SNOWMAN': '堆小雪人'}
        combo = ttk.Combobox(row, state="readonly", values=[self._t(labels.get(k, k), k.replace("_", " ").title()) for k in moves])
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", select)
        ttk.Button(row, text=self._t("全部动作", "All moves") if self.favorites_only else self._t("只看收藏", "Favorites only"), command=toggle_filter).pack(side="left")
        if not moves:
            tk.Label(box, text=self._t("还没有收藏", "No favorites yet"), bg=p["card"], fg=p["text"]).pack()
            return
        key = self.chosen
        combo.current(moves.index(key))
        stage = tk.Frame(box, bg=p["card_alt"])
        stage.pack(fill="x")
        def step(offset):
            self.chosen = moves[(moves.index(key) + offset) % len(moves)]
            self._render_tab()
        for side, arrow, offset in (("left", "‹", -1), ("right", "›", 1)):
            tk.Button(stage, text=arrow, font=("Segoe UI", 20), relief="flat", bg=p["card_alt"],
                      fg=p["accent"], command=lambda n=offset: step(n)).pack(side=side, padx=16)
        preview = tk.Label(stage, bg=p["card_alt"])
        preview.pack()
        tk.Label(stage, text=f"{moves.index(key)+1:02d}  /  {len(moves):02d}",
                 bg=p["card_alt"], fg=p["muted"]).pack(pady=(0, 6))
        start = time.monotonic()
        def animate():
            preview.configure(image=self.cb["move_frame"](key, (time.monotonic()-start)*1000))
            preview.after(40, animate)
        animate()
        def favorite():
            updated = [k for k in saved if k != key] if key in saved else saved + [key]
            self.cb["update_prefs"]({"favorites": updated})
            self._render_tab()
        def copy():
            self.win.clipboard_clear()
            self.win.clipboard_append("https://ivenkoolab.github.io/desktop-pet/?lang=" + self._t("zh", "en") + "#" + key)
            share.configure(text=self._t("已复制", "Copied"))
        buttons = tk.Frame(box, bg=p["card"])
        buttons.pack(pady=8)
        ttk.Button(buttons, text=self._t("★ 已收藏", "★ Saved") if key in saved else self._t("☆ 收藏", "☆ Save"), command=favorite).pack(side="left", padx=4)
        ttk.Button(buttons, text=self._t("桌面播放", "Play on desktop"), command=lambda: self.cb["play_move"](key)).pack(side="left", padx=4)
        if key in ("GIFT_BOX", "SANTA_HAT", "MINI_TREE", "SNOWMAN", "BLACK_CAT", "TRICK_OR_TREAT",
                   "GREET", "BOUNCE", "RUBIK", "STRETCH", "YAWN", "SEARCH", "WORK", "THINKING",
                   "WAITING", "FAILED", "RELIEVED", "CELEBRATE"):
            share = ttk.Button(buttons, text=self._t("复制试玩链接", "Copy link"), command=copy)
            share.pack(side="left", padx=4)

    def _render_home(self, p):
        st = self.cb["get_state"]()
        tuning = self.cb["get_tuning"]()
        snap = self.cb["get_live_snapshot"]()
        zh = self._zh()

        hero = self._card(self._body, p, pad=14)
        hero.pack(fill="x", pady=(0, 12))

        left = tk.Frame(hero, bg=p["card_alt"], width=152, height=152,
                        highlightbackground=p["border"], highlightthickness=1)
        left.pack(side="left", padx=(0, 16))
        left.pack_propagate(False)
        frames = self.cb["preview_frames"]()
        img = frames[0] if frames else None
        lbl = tk.Label(left, bg=p["card_alt"], image=img)
        lbl.pack(expand=True)
        self._preview_label = lbl

        right = tk.Frame(hero, bg=p["card"])
        right.pack(side="left", fill="both", expand=True)

        lvl, t_zh, t_en, floor_aff, next_aff = companion_state.level_info(st["affection"], tuning)
        title = t_zh if zh else t_en
        top_row = tk.Frame(right, bg=p["card"])
        top_row.pack(fill="x")
        tk.Label(top_row, text=f"Lv.{lvl}  {title}", font=("Segoe UI", 15, "bold"),
                 fg=p["text"], bg=p["card"]).pack(side="left")

        emo_name = snap["emotion"]
        ezh, een, eicon = companion_state.EMOTION_LABELS.get(emo_name, ("平静", "Calm", "🐾"))
        emo_pill = tk.Label(
            top_row, text=f"{eicon} {ezh if zh else een}",
            font=("Segoe UI", 9, "bold"), fg=p["cyan"], bg=p["accent_soft"], padx=8, pady=3,
        )
        emo_pill.pack(side="right")

        aff_text = (f"♥ {st['affection']} / {next_aff}" if next_aff is not None
                    else f"♥ {st['affection']} (MAX)")
        tk.Label(right, text=aff_text, font=("Segoe UI", 10, "bold"),
                 fg=p["heart"], bg=p["card"]).pack(anchor="w", pady=(8, 4))

        bar = tk.Canvas(right, height=10, bg=p["bar_bg"], highlightthickness=0)
        bar.pack(fill="x", pady=(0, 10))
        ratio = 1.0 if next_aff is None else max(0.0, min(1.0, (st["affection"] - floor_aff) / max(1, next_aff - floor_aff)))
        fill = bar.create_rectangle(0, 0, 0, 10, fill=p["accent"], outline="")
        bar.bind("<Configure>", lambda event: bar.coords(fill, 0, 0, event.width * ratio, 10))

        quote = companion_state.contextual_line(st, lang="zh" if zh else "en", emotion_name=emo_name)
        tk.Label(right, text=f"“{quote}”", font=("Segoe UI", 9), fg=p["muted"],
                 bg=p["card"], wraplength=330, justify="left").pack(anchor="w")

        # 统计卡片网格
        grid = tk.Frame(self._body, bg=p["bg"])
        grid.pack(fill="x", pady=(0, 10))
        mem = st["memory"]
        daily = st["daily"]
        days = companion_state.days_since_met(st)
        stats = [
            (self._t("相识天数", "Days Known"), self._t(f"{days} 天", f"{days}d")),
            (self._t("连续陪伴", "Streak"), self._t(f"{mem['streak_days']} 天", f"{mem['streak_days']}d")),
            (self._t("今日陪伴", "Today Active"), format_duration(daily["companion_seconds"], zh)),
            (self._t("累计陪伴", "Total Active"), format_duration(mem["total_companion_seconds"], zh)),
            (self._t("完成任务", "Tasks Done"), str(mem["tasks_completed"])),
            (self._t("今日专注", "Today Focus"), format_duration(daily["focus_seconds"], zh)),
        ]
        for idx, (label, val) in enumerate(stats):
            r, c = divmod(idx, 3)
            cell = self._card(grid, p, pad=10)
            cell.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)
            tk.Label(cell, text=label, font=("Segoe UI", 9), fg=p["muted"], bg=p["card"]).pack(anchor="w")
            tk.Label(cell, text=val, font=("Segoe UI", 13, "bold"), fg=p["text"], bg=p["card"]).pack(anchor="w", pady=(2, 0))
        for c in range(3):
            grid.columnconfigure(c, weight=1)

        # 最爱汇总
        fav_card = self._card(self._body, p, pad=10)
        fav_card.pack(fill="x")
        fav_h = companion_state.favorite_harness(st)
        fav_h_label = SOURCES.get(fav_h, fav_h) if fav_h else self._t("暂无记录", "None yet")
        fav_a = companion_state.favorite_action(st) or self._t("暂无记录", "None yet")
        tk.Label(
            fav_card,
            text=self._t(
                f"最常联动助手：{fav_h_label}    ·    最常点播动作：{fav_a}    ·    已解锁成就：{len(st['achievements'])} / {len(companion_state.ACHIEVEMENTS)}",
                f"Top Harness: {fav_h_label}   ·   Favorite Action: {fav_a}   ·   Achievements: {len(st['achievements'])}/{len(companion_state.ACHIEVEMENTS)}",
            ),
            font=("Segoe UI", 9), fg=p["muted"], bg=p["card"],
        ).pack(anchor="w")

    # ---------- 2. 专注陪伴 ----------
    def _render_focus(self, p):
        st = self.cb["get_state"]()
        prefs = st["preferences"]
        zh = self._zh()

        pom_card = self._card(self._body, p, pad=14)
        pom_card.pack(fill="x", pady=(0, 12))
        tk.Label(pom_card, text=self._t("番茄专注计时", "Pomodoro Focus Timer"),
                 font=("Segoe UI", 12, "bold"), fg=p["text"], bg=p["card"]).pack(anchor="w")

        self._status_vars["focus_timer"] = tk.StringVar(value="")
        self._status_vars["focus_sub"] = tk.StringVar(value="")
        tk.Label(pom_card, textvariable=self._status_vars["focus_timer"],
                 font=("Segoe UI", 22, "bold"), fg=p["accent"], bg=p["card"]).pack(anchor="w", pady=(6, 2))
        tk.Label(pom_card, textvariable=self._status_vars["focus_sub"],
                 font=("Segoe UI", 9), fg=p["muted"], bg=p["card"]).pack(anchor="w", pady=(0, 8))

        btn_row = tk.Frame(pom_card, bg=p["card"])
        btn_row.pack(fill="x", pady=(0, 8))
        for label, fm, bm in (
            (self._t("开始 25+5 分钟", "Start 25+5m"), 25, 5),
            (self._t("开始 50+10 分钟", "Start 50+10m"), 50, 10),
        ):
            tk.Button(btn_row, text=label, bg=p["accent_soft"], fg=p["accent"], relief="flat",
                      padx=10, pady=5, cursor="hand2",
                      command=lambda f=fm, b=bm: self._action_refresh(lambda: self.cb["start_focus"](f, b))).pack(side="left", padx=(0, 6))
        tk.Button(btn_row, text=self._t("暂停 / 继续", "Pause / Resume"), bg=p["card_alt"], fg=p["text"],
                  relief="flat", padx=10, pady=5, cursor="hand2",
                  command=lambda: self._action_refresh(self.cb["toggle_pause_focus"])).pack(side="left", padx=(0, 6))
        tk.Button(btn_row, text=self._t("结束本轮", "Stop"), bg=p["card_alt"], fg=p["heart"],
                  relief="flat", padx=10, pady=5, cursor="hand2",
                  command=lambda: self._action_refresh(self.cb["stop_focus"])).pack(side="left")

        custom_row = tk.Frame(pom_card, bg=p["card"])
        custom_row.pack(fill="x", pady=(2, 0))
        tk.Label(custom_row, text=self._t("自定义(分):", "Custom (min):"),
                 font=("Segoe UI", 9), fg=p["muted"], bg=p["card"]).pack(side="left")
        f_var = tk.IntVar(value=int(prefs.get("focus_minutes", 25)))
        b_var = tk.IntVar(value=int(prefs.get("break_minutes", 5)))
        tk.Spinbox(custom_row, from_=1, to=180, width=4, textvariable=f_var).pack(side="left", padx=4)
        tk.Label(custom_row, text=self._t("休息:", "Break:"), font=("Segoe UI", 9), fg=p["muted"], bg=p["card"]).pack(side="left")
        tk.Spinbox(custom_row, from_=1, to=60, width=4, textvariable=b_var).pack(side="left", padx=4)
        tk.Button(custom_row, text=self._t("开始自定义", "Start Custom"), bg=p["card_alt"], fg=p["cyan"],
                  relief="flat", padx=8, pady=3, cursor="hand2",
                  command=lambda: self._action_refresh(lambda: self.cb["start_focus"](f_var.get(), b_var.get()))).pack(side="left", padx=6)

        auto_var = tk.BooleanVar(value=bool(prefs.get("auto_next_round", False)))
        tk.Checkbutton(
            pom_card, text=self._t("休息结束后自动进入下一轮专注", "Auto-start next focus round after break"),
            variable=auto_var, bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
            command=lambda: self.cb["update_prefs"]({"auto_next_round": bool(auto_var.get())}),
        ).pack(anchor="w", pady=(8, 0))
        self._update_focus_readout()

        # 健康提醒卡
        health_card = self._card(self._body, p, pad=14)
        health_card.pack(fill="x")
        tk.Label(health_card, text=self._t("健康提醒与免打扰", "Health Reminders & Quiet Hours"),
                 font=("Segoe UI", 12, "bold"), fg=p["text"], bg=p["card"]).pack(anchor="w", pady=(0, 6))

        rem = prefs.get("reminders", {})
        rem_vars = {}
        rem_row = tk.Frame(health_card, bg=p["card"])
        rem_row.pack(fill="x", pady=(0, 8))
        for key, lzh, len_ in (
            ("water", "喝水提醒", "Hydration"),
            ("sedentary", "久坐提醒", "Stretch"),
            ("eye_rest", "护眼提醒", "Eye Rest"),
            ("late_night", "深夜休息", "Late Night"),
        ):
            v = tk.BooleanVar(value=bool(rem.get(key, True)))
            rem_vars[key] = v
            tk.Checkbutton(
                rem_row, text=self._t(lzh, len_), variable=v,
                bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
                command=lambda: self.cb["update_prefs"]({"reminders": {k: bool(rv.get()) for k, rv in rem_vars.items()}}),
            ).pack(side="left", padx=(0, 10))

        dnd_row = tk.Frame(health_card, bg=p["card"])
        dnd_row.pack(fill="x")
        dnd_var = tk.BooleanVar(value=bool(prefs.get("dnd_enabled", True)))
        start_var = tk.StringVar(value=str(prefs.get("dnd_start", "23:00")))
        end_var = tk.StringVar(value=str(prefs.get("dnd_end", "08:00")))
        tk.Checkbutton(dnd_row, text=self._t("免打扰时段:", "Quiet hours:"), variable=dnd_var,
                       bg=p["card"], fg=p["text"], selectcolor=p["card_alt"]).pack(side="left")
        tk.Entry(dnd_row, textvariable=start_var, width=6).pack(side="left", padx=4)
        tk.Label(dnd_row, text="–", bg=p["card"], fg=p["muted"]).pack(side="left")
        tk.Entry(dnd_row, textvariable=end_var, width=6).pack(side="left", padx=4)

        def _save_dnd():
            self.cb["update_prefs"]({
                "dnd_enabled": bool(dnd_var.get()),
                "dnd_start": start_var.get().strip() or "23:00",
                "dnd_end": end_var.get().strip() or "08:00",
            })
        tk.Button(dnd_row, text=self._t("保存", "Save"), bg=p["accent_soft"], fg=p["accent"],
                  relief="flat", padx=10, pady=3, cursor="hand2", command=_save_dnd).pack(side="left", padx=8)

    def _action_refresh(self, fn):
        fn()
        self._update_focus_readout()

    def _update_focus_readout(self):
        if "focus_timer" not in self._status_vars:
            return
        info = self.cb["get_focus_status"]()
        st = self.cb["get_state"]()
        zh = self._zh()
        phase = info["phase"]
        rem = max(0, int(info["remaining_sec"]))
        mm, ss = divmod(rem, 60)
        if phase == "idle":
            self._status_vars["focus_timer"].set(self._t("未开始", "Ready"))
        else:
            label = self._t("专注中", "Focusing") if phase == "focus" else self._t("休息中", "Break")
            paused = self._t(" · 已暂停", " · Paused") if info["paused"] else ""
            self._status_vars["focus_timer"].set(f"{mm:02d}:{ss:02d}  ({label}{paused})")
        d = st["daily"]
        self._status_vars["focus_sub"].set(self._t(
            f"今日专注：{d['pomodoros']} 轮 · {d['focus_seconds'] // 60} 分钟   |   累计：{st['memory']['pomodoros_completed']} 轮",
            f"Today: {d['pomodoros']} rounds · {d['focus_seconds'] // 60}m   |   Total: {st['memory']['pomodoros_completed']} rounds",
        ))

    # ---------- 3. 成就收藏 ----------
    def _render_achievements(self, p):
        st = self.cb["get_state"]()
        tuning = self.cb["get_tuning"]()
        zh = self._zh()
        unlocked = len(st["achievements"])
        total = len(companion_state.ACHIEVEMENTS)

        tk.Label(
            self._body,
            text=self._t(f"成就收藏（已解锁 {unlocked} / {total}）", f"Achievements ({unlocked} / {total} Unlocked)"),
            font=("Segoe UI", 12, "bold"), fg=p["text"], bg=p["bg"],
        ).pack(anchor="w", pady=(0, 8))

        canvas = tk.Canvas(self._body, bg=p["bg"], highlightthickness=0)
        scroll = ttk.Scrollbar(self._body, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=p["bg"])
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=500)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        items = [companion_state.achievement_progress(st, item, tuning) for item in companion_state.ACHIEVEMENTS]
        items.sort(key=lambda x: (not x["unlocked"], x["id"]))
        for prog in items:
            card = self._card(inner, p, pad=9)
            card.pack(fill="x", pady=3, padx=(0, 6))
            name = prog["zh"] if zh else prog["en"]
            desc = prog["desc_zh"] if zh else prog["desc_en"]
            badge = (f"✅ {prog['unlocked_at'][:10]}" if prog["unlocked"]
                     else f"{prog['current']} / {prog['target']}")
            top = tk.Frame(card, bg=p["card"])
            top.pack(fill="x")
            tk.Label(top, text=f"{prog['icon']}  {name}", font=("Segoe UI", 10, "bold"),
                     fg=p["text"] if prog["unlocked"] else p["muted"], bg=p["card"]).pack(side="left")
            tk.Label(top, text=badge, font=("Segoe UI", 9, "bold" if prog["unlocked"] else "normal"),
                     fg=p["ok"] if prog["unlocked"] else p["muted"], bg=p["card"]).pack(side="right")
            tk.Label(card, text=desc, font=("Segoe UI", 9), fg=p["muted"], bg=p["card"]).pack(anchor="w", pady=(2, 0))

    # ---------- 4. 工作联动 ----------
    def _render_work(self, p):
        st = self.cb["get_state"]()
        snap = self.cb["get_live_snapshot"]()
        zh = self._zh()

        card = self._card(self._body, p, pad=14)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(card, text=self._t("编码助手联动状态", "Coding-Agent Bridge"),
                 font=("Segoe UI", 12, "bold"), fg=p["text"], bg=p["card"]).pack(anchor="w", pady=(0, 6))
        tk.Label(
            card,
            text=self._t(
                f"今日完成任务：{st['daily']['tasks']}   |   累计完成：{st['memory']['tasks_completed']}   |   当前关注：{snap['following'] or '自动'}",
                f"Today tasks: {st['daily']['tasks']}   |   Total: {st['memory']['tasks_completed']}   |   Source: {snap['following'] or 'Auto'}",
            ),
            font=("Segoe UI", 9), fg=p["muted"], bg=p["card"],
        ).pack(anchor="w", pady=(0, 8))

        for src, label in SOURCES.items():
            status = snap["source_statuses"].get(src, "未收到事件")
            if not zh:
                status = {"工作中": "Working", "等你确认": "Needs approval",
                          "未收到事件": "No events", "空闲（已收到事件）": "Idle"}.get(status, status)
            row = tk.Frame(card, bg=p["card_alt"], padx=10, pady=6)
            row.pack(fill="x", pady=2)
            dot_color = p["warn"] if "确认" in status or "approval" in status else (
                p["ok"] if "工作" in status or "Working" in status else p["muted"])
            tk.Label(row, text="●", fg=dot_color, bg=p["card_alt"], font=("Segoe UI", 10)).pack(side="left", padx=(0, 6))
            tk.Label(row, text=label, fg=p["text"], bg=p["card_alt"], font=("Segoe UI", 10, "bold")).pack(side="left")
            tk.Label(row, text=status, fg=p["muted"], bg=p["card_alt"], font=("Segoe UI", 9)).pack(side="right")

    # ---------- 5. 个性设置 ----------
    def _render_settings(self, p):
        st = self.cb["get_state"]()
        prefs = st["preferences"]
        snap = self.cb["get_live_snapshot"]()

        card = self._card(self._body, p, pad=14)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(card, text=self._t("外观与基础偏好", "Appearance & Preferences"),
                 font=("Segoe UI", 12, "bold"), fg=p["text"], bg=p["card"]).pack(anchor="w", pady=(0, 10))

        # 面板主题
        theme_row = tk.Frame(card, bg=p["card"])
        theme_row.pack(fill="x", pady=4)
        tk.Label(theme_row, text=self._t("面板主题：", "Panel theme:"), font=("Segoe UI", 10),
                 fg=p["text"], bg=p["card"]).pack(side="left")
        t_var = tk.StringVar(value=prefs.get("panel_theme", "system"))
        for code, lzh, len_ in (("system", "跟随系统", "System"), ("light", "浅色", "Light"), ("dark", "深色", "Dark")):
            tk.Radiobutton(
                theme_row, text=self._t(lzh, len_), variable=t_var, value=code,
                bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
                command=lambda: (self.cb["update_prefs"]({"panel_theme": t_var.get()}), self._build_chrome(), self._render_tab()),
            ).pack(side="left", padx=6)

        # 语言切换
        lang_row = tk.Frame(card, bg=p["card"])
        lang_row.pack(fill="x", pady=4)
        tk.Label(lang_row, text=self._t("界面语言：", "Language:"), font=("Segoe UI", 10),
                 fg=p["text"], bg=p["card"]).pack(side="left")
        l_var = tk.StringVar(value=snap["ui_language"])
        for code, lbl in (("system", self._t("跟随系统", "System")), ("zh", "简体中文"), ("en", "English")):
            tk.Radiobutton(
                lang_row, text=lbl, variable=l_var, value=code,
                bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
                command=lambda: (self.cb["set_language"](l_var.get()), self._build_chrome(), self._render_tab()),
            ).pack(side="left", padx=6)

        # 轮播与显示
        auto_var = tk.BooleanVar(value=bool(snap["autoplay"]))
        tk.Checkbutton(
            card, text=self._t("启用自动轮播动作", "Enable automatic animations"),
            variable=auto_var, bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
            command=lambda: self.cb["set_autoplay"](bool(auto_var.get())),
        ).pack(anchor="w", pady=(8, 4))

        bridge_var = tk.BooleanVar(value=bool(snap["bridge_on"]))
        tk.Checkbutton(
            card, text=self._t("启用编码助手宿主桥接", "Enable coding-agent host bridge"),
            variable=bridge_var, bg=p["card"], fg=p["text"], selectcolor=p["card_alt"],
            command=lambda: self.cb["set_bridge"](bool(bridge_var.get())),
        ).pack(anchor="w", pady=4)

        tk.Label(
            card,
            text=self._t(
                f"数据目录：{companion_state.companion_path().parent}",
                f"Data directory: {companion_state.companion_path().parent}",
            ),
            font=("Segoe UI", 9), fg=p["muted"], bg=p["card"],
        ).pack(anchor="w", pady=(10, 0))
