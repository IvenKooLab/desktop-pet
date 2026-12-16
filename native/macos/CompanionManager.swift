import AppKit
import Foundation

// MARK: - 独立调优配置（与 companion_tuning.json 同构，缺失时安全回退默认）

struct CompanionLevelSpec: Codable {
    let level: Int
    let min_affection: Int
    let zh: String
    let en: String
}

struct AffectionRule: Codable {
    let points: Int
    let cooldown_sec: Double
    let daily_cap: Int
}

struct CompanionTuning: Codable {
    struct EmotionsConfig: Codable {
        var decay_sec: [String: Double]
        var bored_after_idle_sec: Double
        var sleepy_after_session_sec: Double
        var sleepy_start_hour: Int
        var sleepy_end_hour: Int
    }
    struct HealthDefaults: Codable {
        var water_min: Int
        var sedentary_min: Int
        var eye_rest_min: Int
        var late_night_hour: Int
        var dnd_start: String
        var dnd_end: String
    }
    var version: Int
    var levels: [CompanionLevelSpec]
    var affection: [String: AffectionRule]
    var emotions: EmotionsConfig
    var health_defaults: HealthDefaults

    static let bundled = CompanionTuning(
        version: 1,
        levels: [
            CompanionLevelSpec(level: 1, min_affection: 0, zh: "初次见面", en: "First Meeting"),
            CompanionLevelSpec(level: 2, min_affection: 100, zh: "有点熟悉", en: "Getting Acquainted"),
            CompanionLevelSpec(level: 3, min_affection: 300, zh: "摸鱼搭子", en: "Break Buddy"),
            CompanionLevelSpec(level: 4, min_affection: 800, zh: "工作伙伴", en: "Work Partner"),
            CompanionLevelSpec(level: 5, min_affection: 1600, zh: "最佳拍档", en: "Best Partner"),
            CompanionLevelSpec(level: 6, min_affection: 3000, zh: "形影不离", en: "Inseparable"),
            CompanionLevelSpec(level: 7, min_affection: 6000, zh: "灵魂搭档", en: "Soulmate"),
        ],
        affection: [
            "daily_first_launch": AffectionRule(points: 20, cooldown_sec: 0, daily_cap: 20),
            "click_pet": AffectionRule(points: 2, cooldown_sec: 30, daily_cap: 20),
            "double_click_pet": AffectionRule(points: 4, cooldown_sec: 45, daily_cap: 24),
            "action_play": AffectionRule(points: 3, cooldown_sec: 60, daily_cap: 24),
            "holiday_interaction": AffectionRule(points: 8, cooldown_sec: 120, daily_cap: 32),
            "pomodoro_complete": AffectionRule(points: 25, cooldown_sec: 0, daily_cap: 150),
            "task_completed": AffectionRule(points: 15, cooldown_sec: 10, daily_cap: 150),
            "companion_time": AffectionRule(points: 5, cooldown_sec: 600, daily_cap: 60),
            "achievement_unlock": AffectionRule(points: 30, cooldown_sec: 0, daily_cap: 600),
        ],
        emotions: EmotionsConfig(
            decay_sec: [
                "happy": 420, "focused": 300, "sleepy": 600, "bored": 480,
                "impatient": 360, "sad": 480, "relaxed": 420, "surprised": 360,
            ],
            bored_after_idle_sec: 480,
            sleepy_after_session_sec: 10800,
            sleepy_start_hour: 23,
            sleepy_end_hour: 5
        ),
        health_defaults: HealthDefaults(
            water_min: 45, sedentary_min: 60, eye_rest_min: 30,
            late_night_hour: 23, dnd_start: "23:00", dnd_end: "08:00"
        )
    )

    static func load(directory: URL?) -> CompanionTuning {
        var candidates: [URL] = []
        if let res = Bundle.main.resourceURL {
            candidates.append(res.appendingPathComponent("companion_tuning.json"))
        }
        if let dir = directory {
            candidates.append(dir.appendingPathComponent("companion_tuning.json"))
        }
        for url in candidates {
            if let data = try? Data(contentsOf: url),
               var parsed = try? JSONDecoder().decode(CompanionTuning.self, from: data),
               !parsed.levels.isEmpty {
                parsed.levels.sort { $0.min_affection < $1.min_affection }
                return parsed
            }
        }
        return bundled
    }
}

// MARK: - 持久化模型（与 Python companion_state.py 同构读写 ~/.comi-pet/companion.json）

struct CompanionStateData: Codable {
    struct Daily: Codable {
        var date: String
        var earned: [String: Int]
        var cooldowns: [String: Double]
        var companion_seconds: Int
        var focus_seconds: Int
        var pomodoros: Int
        var tasks: Int
    }
    struct Memory: Codable {
        var first_met_date: String
        var last_active_date: String
        var total_days: Int
        var streak_days: Int
        var launches: Int
        var total_companion_seconds: Int
        var interactions: Int
        var clicks: Int
        var flings: Int
        var tasks_completed: Int
        var weekly_tasks: [String: Int]
        var focus_seconds: Int
        var pomodoros_completed: Int
        var breaks_completed: Int
        var harness_counts: [String: Int]
        var action_counts: [String: Int]
        var distinct_actions: [String]
        var sources_connected: [String]
        var max_concurrent_sources: Int
        var halloween_played: Int
        var christmas_played: Int
    }
    struct Emotion: Codable {
        var name: String
        var intensity: Double
        var updated_at: Double
    }
    struct Preferences: Codable {
        var focus_minutes: Int
        var break_minutes: Int
        var auto_next_round: Bool
        var reminders: [String: Bool]
        var reminder_intervals_min: [String: Int]
        var dnd_enabled: Bool
        var dnd_start: String
        var dnd_end: String
        var panel_theme: String
        var favorites: [String]?
    }

    var version: Int
    var affection: Int
    var daily: Daily
    var memory: Memory
    var emotion: Emotion
    var achievements: [String: String]
    var preferences: Preferences

    static func makeDefault(now: TimeInterval = Date().timeIntervalSince1970) -> CompanionStateData {
        let today = CompanionManager.dayString(now)
        return CompanionStateData(
            version: 1,
            affection: 0,
            daily: Daily(date: today, earned: [:], cooldowns: [:],
                         companion_seconds: 0, focus_seconds: 0, pomodoros: 0, tasks: 0),
            memory: Memory(
                first_met_date: today, last_active_date: "", total_days: 0, streak_days: 0,
                launches: 0, total_companion_seconds: 0, interactions: 0, clicks: 0, flings: 0,
                tasks_completed: 0, weekly_tasks: [:], focus_seconds: 0,
                pomodoros_completed: 0, breaks_completed: 0, harness_counts: [:],
                action_counts: [:], distinct_actions: [], sources_connected: [],
                max_concurrent_sources: 0, halloween_played: 0, christmas_played: 0
            ),
            emotion: Emotion(name: "calm", intensity: 0.0, updated_at: now),
            achievements: [:],
            preferences: Preferences(
                focus_minutes: 25, break_minutes: 5, auto_next_round: false,
                reminders: ["water": true, "sedentary": true, "eye_rest": true, "late_night": true],
                reminder_intervals_min: ["water": 45, "sedentary": 60, "eye_rest": 30],
                dnd_enabled: true, dnd_start: "23:00", dnd_end: "08:00", panel_theme: "system"
            )
        )
    }
}

struct AchievementDef {
    let id: String
    let icon: String
    let zh: String
    let en: String
    let descZh: String
    let descEn: String
    let metric: String
    let target: Int
}

struct AwardResult {
    var pointsAdded: Int = 0
    var leveledUp: Bool = false
    var oldLevel: Int = 1
    var newLevel: Int = 1
    var newAchievements: [AchievementDef] = []
    var returningDays: Int = 0
}

final class CompanionManager {
    static let holidayHalloween: Set<String> = ["TRICK_OR_TREAT", "GHOST_SHEET", "VAMPIRE_CAPE", "WITCH_SPELL", "BLACK_CAT"]
    static let holidayChristmas: Set<String> = ["GIFT_BOX", "SANTA_HAT", "MINI_TREE", "SNOWMAN"]

    static let emotionPriority: [String: Int] = [
        "calm": 0, "bored": 1, "sleepy": 2, "relaxed": 3, "focused": 3,
        "happy": 4, "impatient": 5, "sad": 6, "surprised": 7,
    ]
    static let emotionLabels: [String: (zh: String, en: String, icon: String)] = [
        "calm": ("平静", "Calm", "🐾"), "happy": ("开心", "Happy", "✨"),
        "focused": ("专注", "Focused", "🎬"), "sleepy": ("困倦", "Sleepy", "💤"),
        "bored": ("无聊", "Bored", "🧊"), "impatient": ("不耐烦", "Impatient", "⏳"),
        "sad": ("委屈", "Sad", "💧"), "relaxed": ("放松", "Relaxed", "☕"),
        "surprised": ("惊喜", "Surprised", "🎉"),
    ]
    static let emotionWeights: [String: [String: Double]] = [
        "happy": ["HAPPY": 3.0, "CELEBRATE": 3.0, "GREET": 2.5, "BOUNCE": 2.0],
        "focused": ["WORK": 2.8, "THINKING": 2.6, "REVIEW": 2.2],
        "sleepy": ["YAWN": 3.2, "DOZE": 3.0, "SLEEP": 2.0],
        "bored": ["RUBIK": 3.0, "SEARCH": 2.8, "STRETCH": 2.0],
        "impatient": ["IMPATIENT": 3.2, "WAITING": 2.5, "STOMP": 2.2],
        "sad": ["STOMP": 3.0, "FAILED": 2.6],
        "relaxed": ["STRETCH": 3.0, "RELIEVED": 2.8, "DOZE": 1.8],
        "surprised": ["GIFT_BOX": 2.6, "CELEBRATE": 3.0, "HAPPY": 2.5],
    ]

    static let achievements: [AchievementDef] = [
        AchievementDef(id: "first_meet", icon: "🐾", zh: "初次见面", en: "First Meeting", descZh: "首次启动 Comi Pet", descEn: "Launch Comi Pet for the first time", metric: "launches", target: 1),
        AchievementDef(id: "pat_head", icon: "🤚", zh: "摸摸头", en: "Head Pat", descZh: "首次点击或抚摸 Comi", descEn: "Click or pat Comi for the first time", metric: "clicks", target: 1),
        AchievementDef(id: "take_off", icon: "🚀", zh: "起飞啦", en: "Liftoff!", descZh: "首次把 Comi 甩出飞行", descEn: "Fling Comi across the screen for the first time", metric: "flings", target: 1),
        AchievementDef(id: "still_here", icon: "📅", zh: "今天也在", en: "Still Here", descZh: "连续陪伴 3 天", descEn: "Keep Comi company for 3 consecutive days", metric: "streak_days", target: 3),
        AchievementDef(id: "old_friend", icon: "🌿", zh: "老朋友", en: "Old Friend", descZh: "累计陪伴 30 天", descEn: "Keep Comi company for 30 total days", metric: "total_days", target: 30),
        AchievementDef(id: "hundred_days", icon: "💯", zh: "百日纪念", en: "100-Day Milestone", descZh: "累计陪伴 100 天", descEn: "Reach 100 total days with Comi", metric: "total_days", target: 100),
        AchievementDef(id: "nine_to_five", icon: "⏰", zh: "朝九晚五", en: "Nine to Five", descZh: "累计有效陪伴 8 小时", descEn: "Spend 8 active hours with Comi", metric: "total_companion_seconds", target: 8 * 3600),
        AchievementDef(id: "time_traveler", icon: "⌛", zh: "时间旅行者", en: "Time Traveler", descZh: "累计有效陪伴 100 小时", descEn: "Spend 100 active hours with Comi", metric: "total_companion_seconds", target: 100 * 3600),
        AchievementDef(id: "first_action", icon: "🎬", zh: "第一声 Action", en: "First Action!", descZh: "首次完成真实工作任务", descEn: "Complete your first real work task", metric: "tasks_completed", target: 1),
        AchievementDef(id: "clapper_master", icon: "🎞️", zh: "打板达人", en: "Clapper Master", descZh: "累计完成 100 个工作任务", descEn: "Complete 100 real work tasks", metric: "tasks_completed", target: 100),
        AchievementDef(id: "thousand_takes", icon: "🏆", zh: "千次开机", en: "1,000 Takes", descZh: "累计完成 1000 个工作任务", descEn: "Complete 1,000 real work tasks", metric: "tasks_completed", target: 1000),
        AchievementDef(id: "focus_rookie", icon: "🍅", zh: "专注新人", en: "Focus Rookie", descZh: "完成首轮番茄钟专注", descEn: "Complete your first focus Pomodoro", metric: "pomodoros_completed", target: 1),
        AchievementDef(id: "deep_focus", icon: "🎧", zh: "心无旁骛", en: "Deep Focus", descZh: "累计专注 10 小时", descEn: "Accumulate 10 hours of focus time", metric: "focus_seconds", target: 10 * 3600),
        AchievementDef(id: "work_life_balance", icon: "☕", zh: "劳逸结合", en: "Work-Life Balance", descZh: "完成 10 次完整休息", descEn: "Complete 10 full focus breaks", metric: "breaks_completed", target: 10),
        AchievementDef(id: "multitasker", icon: "🔀", zh: "多线程玩家", en: "Multitasker", descZh: "同时接入两个工作来源", descEn: "Connect two active work sources simultaneously", metric: "max_concurrent_sources", target: 2),
        AchievementDef(id: "all_rounder", icon: "🌐", zh: "全能搭档", en: "All-Rounder", descZh: "累计接入三个不同来源", descEn: "Connect 3 distinct coding-agent sources", metric: "distinct_sources", target: 3),
        AchievementDef(id: "action_collector", icon: "🎭", zh: "动作收藏家", en: "Action Collector", descZh: "主动点播 20 种动作", descEn: "Play 20 distinct actions manually", metric: "distinct_actions", target: 20),
        AchievementDef(id: "trick_or_treat_ach", icon: "🎃", zh: "不给糖就捣蛋", en: "Trick or Treat", descZh: "播放任意万圣节动作", descEn: "Play any Halloween action", metric: "halloween_played", target: 1),
        AchievementDef(id: "merry_christmas", icon: "🎄", zh: "圣诞快乐", en: "Merry Christmas", descZh: "播放任意圣诞节动作", descEn: "Play any Christmas action", metric: "christmas_played", target: 1),
        AchievementDef(id: "best_partner", icon: "💖", zh: "最佳拍档", en: "Best Partner", descZh: "好感度达到 Lv.5 最佳拍档", descEn: "Reach Lv.5 Best Partner", metric: "level", target: 5),
    ]

    let fileURL: URL
    let tuning: CompanionTuning
    var state: CompanionStateData

    init(fileURL: URL? = nil, tuning: CompanionTuning = .bundled, now: TimeInterval = Date().timeIntervalSince1970) {
        let resolvedURL = fileURL ?? ComiHome.root().appendingPathComponent("companion.json")
        self.fileURL = resolvedURL
        self.tuning = tuning
        if let data = try? Data(contentsOf: resolvedURL),
           let decoded = try? JSONDecoder().decode(CompanionStateData.self, from: data) {
            self.state = decoded
        } else {
            self.state = CompanionStateData.makeDefault(now: now)
        }
    }

    func save() {
        if let data = try? JSONEncoder().encode(state) {
            try? FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
            try? data.write(to: fileURL, options: .atomic)
        }
    }

    static func dayString(_ ts: TimeInterval) -> String {
        let fmt = DateFormatter()
        fmt.locale = Locale(identifier: "en_US_POSIX")
        fmt.dateFormat = "yyyy-MM-dd"
        return fmt.string(from: Date(timeIntervalSince1970: ts))
    }

    static func isoUTC(_ ts: TimeInterval) -> String {
        let fmt = ISO8601DateFormatter()
        fmt.formatOptions = [.withInternetDateTime]
        return fmt.string(from: Date(timeIntervalSince1970: ts))
    }

    func levelInfo(_ affection: Int? = nil) -> (level: Int, zh: String, en: String, floor: Int, next: Int?) {
        let val = affection ?? state.affection
        var current = tuning.levels[0]
        var nextThreshold: Int? = nil
        for (idx, item) in tuning.levels.enumerated() {
            if val >= item.min_affection {
                current = item
                nextThreshold = idx + 1 < tuning.levels.count ? tuning.levels[idx + 1].min_affection : nil
            }
        }
        return (current.level, current.zh, current.en, current.min_affection, nextThreshold)
    }

    @discardableResult
    private func rollDaily(now: TimeInterval) -> String {
        let today = Self.dayString(now)
        if state.daily.date != today {
            state.daily = CompanionStateData.Daily(
                date: today, earned: [:], cooldowns: [:],
                companion_seconds: 0, focus_seconds: 0, pomodoros: 0, tasks: 0
            )
        }
        return today
    }

    func metricValue(_ metric: String) -> Int {
        switch metric {
        case "level": return levelInfo().level
        case "distinct_actions": return state.memory.distinct_actions.count
        case "distinct_sources": return state.memory.sources_connected.count
        case "launches": return state.memory.launches
        case "clicks": return state.memory.clicks
        case "flings": return state.memory.flings
        case "streak_days": return state.memory.streak_days
        case "total_days": return state.memory.total_days
        case "total_companion_seconds": return state.memory.total_companion_seconds
        case "tasks_completed": return state.memory.tasks_completed
        case "pomodoros_completed": return state.memory.pomodoros_completed
        case "focus_seconds": return state.memory.focus_seconds
        case "breaks_completed": return state.memory.breaks_completed
        case "max_concurrent_sources": return state.memory.max_concurrent_sources
        case "halloween_played": return state.memory.halloween_played
        case "christmas_played": return state.memory.christmas_played
        default: return 0
        }
    }

    func evaluateAchievements(now: TimeInterval) -> [AchievementDef] {
        let ts = Self.isoUTC(now)
        var unlocked: [AchievementDef] = []
        for item in Self.achievements {
            if state.achievements[item.id] != nil { continue }
            if metricValue(item.metric) >= item.target {
                state.achievements[item.id] = ts
                unlocked.append(item)
            }
        }
        return unlocked
    }

    @discardableResult
    func awardAffection(_ reason: String, now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        rollDaily(now: now)
        let oldLvl = levelInfo().level
        var added = 0
        if let rule = tuning.affection[reason], rule.points > 0 {
            let earned = state.daily.earned[reason] ?? 0
            let lastTs = state.daily.cooldowns[reason] ?? -1e18
            if now - lastTs >= rule.cooldown_sec && earned < rule.daily_cap {
                let delta = min(rule.points, rule.daily_cap - earned)
                if delta > 0 {
                    state.affection += delta
                    state.daily.earned[reason] = earned + delta
                    state.daily.cooldowns[reason] = now
                    added += delta
                }
            }
        }
        var newly = evaluateAchievements(now: now)
        if !newly.isEmpty {
            let bonus = (tuning.affection["achievement_unlock"]?.points ?? 30) * newly.count
            if bonus > 0 {
                state.affection += bonus
                added += bonus
            }
            let extra = evaluateAchievements(now: now)
            if !extra.isEmpty { newly.append(contentsOf: extra) }
        }
        let newLvl = levelInfo().level
        if newLvl > oldLvl { triggerEmotion("surprised", intensity: 0.95, now: now) }
        return AwardResult(pointsAdded: added, leveledUp: newLvl > oldLvl, oldLevel: oldLvl, newLevel: newLvl, newAchievements: newly)
    }

    @discardableResult
    func recordLaunch(now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        let today = rollDaily(now: now)
        state.memory.launches += 1
        if state.memory.first_met_date.isEmpty { state.memory.first_met_date = today }
        let lastDate = state.memory.last_active_date
        var gap = 0
        if lastDate.isEmpty {
            state.memory.total_days = max(1, state.memory.total_days)
            state.memory.streak_days = max(1, state.memory.streak_days)
        } else if lastDate != today {
            let fmt = DateFormatter()
            fmt.locale = Locale(identifier: "en_US_POSIX")
            fmt.dateFormat = "yyyy-MM-dd"
            if let d0 = fmt.date(from: lastDate), let d1 = fmt.date(from: today) {
                gap = max(1, Int(round(d1.timeIntervalSince(d0) / 86400.0)))
            } else { gap = 1 }
            state.memory.total_days += 1
            state.memory.streak_days = (gap == 1) ? (state.memory.streak_days + 1) : 1
        }
        state.memory.last_active_date = today
        var res = awardAffection("daily_first_launch", now: now)
        res.returningDays = gap
        return res
    }

    @discardableResult
    func tickCompanionTime(_ elapsedSec: Double, now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        let sec = max(0, Int(elapsedSec.rounded()))
        guard sec > 0 else { return AwardResult() }
        rollDaily(now: now)
        state.daily.companion_seconds += sec
        state.memory.total_companion_seconds += sec
        return awardAffection("companion_time", now: now)
    }

    @discardableResult
    func recordInteraction(_ kind: String, actionName: String? = nil, now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        rollDaily(now: now)
        state.memory.interactions += 1
        var reason = "click_pet"
        if kind == "click" {
            state.memory.clicks += 1; reason = "click_pet"
            triggerEmotion("happy", intensity: 0.65, now: now)
        } else if kind == "double_click" {
            state.memory.clicks += 1; reason = "double_click_pet"
            triggerEmotion("happy", intensity: 0.9, now: now)
        } else if kind == "fling" {
            state.memory.flings += 1; reason = "click_pet"
            triggerEmotion("surprised", intensity: 0.7, now: now)
        } else if kind == "play_action" {
            if let act = actionName {
                state.memory.action_counts[act, default: 0] += 1
                if !state.memory.distinct_actions.contains(act) { state.memory.distinct_actions.append(act) }
                if Self.holidayHalloween.contains(act) { state.memory.halloween_played += 1 }
                if Self.holidayChristmas.contains(act) { state.memory.christmas_played += 1 }
            }
            if let act = actionName, Self.holidayHalloween.contains(act) || Self.holidayChristmas.contains(act) {
                reason = "holiday_interaction"
                triggerEmotion("surprised", intensity: 0.85, now: now)
            } else {
                reason = "action_play"
                if actionName == "HAPPY" || actionName == "CELEBRATE" || actionName == "GREET" {
                    triggerEmotion("happy", intensity: 0.75, now: now)
                } else if actionName == "STRETCH" || actionName == "RELIEVED" {
                    triggerEmotion("relaxed", intensity: 0.7, now: now)
                }
            }
        }
        return awardAffection(reason, now: now)
    }

    @discardableResult
    func recordTaskEvent(_ kind: String, source: String? = nil, activeSources: [String] = [], now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        let today = rollDaily(now: now)
        if let src = source, !src.isEmpty {
            if !state.memory.sources_connected.contains(src) { state.memory.sources_connected.append(src) }
            state.memory.harness_counts[src, default: 0] += 1
        }
        if !activeSources.isEmpty {
            state.memory.max_concurrent_sources = max(state.memory.max_concurrent_sources, Set(activeSources).count)
        }
        switch kind {
        case "turn.started", "tool.started":
            triggerEmotion("focused", intensity: 0.75, now: now)
        case "permission.required":
            triggerEmotion("impatient", intensity: 0.75, now: now)
        case "turn.failed", "tool.failed":
            triggerEmotion("sad", intensity: 0.85, now: now)
        case "turn.ended":
            triggerEmotion("relaxed", intensity: 0.65, now: now)
        case "task.completed":
            state.memory.tasks_completed += 1
            state.daily.tasks += 1
            state.memory.weekly_tasks[today, default: 0] += 1
            triggerEmotion("happy", intensity: 0.9, now: now)
            return awardAffection("task_completed", now: now)
        default: break
        }
        let newly = evaluateAchievements(now: now)
        if !newly.isEmpty {
            var res = awardAffection("achievement_unlock", now: now)
            res.newAchievements = newly + res.newAchievements
            return res
        }
        return AwardResult()
    }

    @discardableResult
    func recordPomodoroComplete(focusSeconds: Int, now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        let sec = max(60, focusSeconds)
        rollDaily(now: now)
        state.daily.focus_seconds += sec
        state.daily.pomodoros += 1
        state.memory.focus_seconds += sec
        state.memory.pomodoros_completed += 1
        triggerEmotion("relaxed", intensity: 0.85, now: now)
        return awardAffection("pomodoro_complete", now: now)
    }

    @discardableResult
    func recordBreakComplete(now: TimeInterval = Date().timeIntervalSince1970) -> AwardResult {
        rollDaily(now: now)
        state.memory.breaks_completed += 1
        triggerEmotion("happy", intensity: 0.75, now: now)
        let newly = evaluateAchievements(now: now)
        if !newly.isEmpty {
            var res = awardAffection("achievement_unlock", now: now)
            res.newAchievements = newly + res.newAchievements
            return res
        }
        return AwardResult()
    }

    @discardableResult
    func triggerEmotion(_ name: String, intensity: Double = 0.8, now: TimeInterval = Date().timeIntervalSince1970) -> String {
        guard let newPrio = Self.emotionPriority[name] else { return state.emotion.name }
        let curName = state.emotion.name
        let elapsed = max(0, now - state.emotion.updated_at)
        let curPrio = Self.emotionPriority[curName] ?? 0
        if curName != name && elapsed < 20.0 && curPrio > newPrio && state.emotion.intensity > 0.35 {
            return curName
        }
        state.emotion.name = name
        state.emotion.intensity = max(0, min(1, intensity))
        state.emotion.updated_at = now
        return name
    }

    func resolvedEmotion(now: TimeInterval = Date().timeIntervalSince1970, localHour: Int? = nil,
                         idleSec: Double = 0, sessionSec: Double = 0, bridgeMode: String? = nil,
                         waitingSec: Double = 0) -> (name: String, intensity: Double) {
        var name = state.emotion.name
        var intensity = state.emotion.intensity
        let elapsed = max(0, now - state.emotion.updated_at)
        if name != "calm" {
            let decay = tuning.emotions.decay_sec[name] ?? 420
            let decayed = intensity * max(0, 1.0 - elapsed / max(1, decay))
            if decayed < 0.15 {
                name = "calm"; intensity = 0
                state.emotion.name = "calm"; state.emotion.intensity = 0
            } else { intensity = decayed }
        }
        if bridgeMode == "waiting" && waitingSec >= 30 { return ("impatient", max(intensity, 0.7)) }
        if bridgeMode == "working" && (Self.emotionPriority[name] ?? 0) <= (Self.emotionPriority["focused"] ?? 3) {
            return ("focused", 0.75)
        }
        if name == "calm" {
            let hour = localHour ?? Calendar.current.component(.hour, from: Date(timeIntervalSince1970: now))
            let sh = tuning.emotions.sleepy_start_hour, eh = tuning.emotions.sleepy_end_hour
            let isLate = sh > eh ? (hour >= sh || hour < eh) : (hour >= sh && hour < eh)
            if isLate || sessionSec >= tuning.emotions.sleepy_after_session_sec { return ("sleepy", 0.65) }
            if idleSec >= tuning.emotions.bored_after_idle_sec { return ("bored", 0.6) }
        }
        return (name, intensity)
    }

    func pickWeightedAction(from pool: [String], emotion: String) -> String? {
        guard !pool.isEmpty else { return nil }
        let boosts = Self.emotionWeights[emotion] ?? [:]
        let weights = pool.map { boosts[$0] ?? 1.0 }
        let total = weights.reduce(0, +)
        guard total > 0 else { return pool.randomElement() }
        var r = Double.random(in: 0..<total)
        for (item, w) in zip(pool, weights) {
            r -= w
            if r <= 0 { return item }
        }
        return pool.last
    }

    func daysSinceMet(now: TimeInterval = Date().timeIntervalSince1970) -> Int {
        let fmt = DateFormatter()
        fmt.locale = Locale(identifier: "en_US_POSIX")
        fmt.dateFormat = "yyyy-MM-dd"
        if let d0 = fmt.date(from: state.memory.first_met_date),
           let d1 = fmt.date(from: Self.dayString(now)) {
            return max(1, Int(round(d1.timeIntervalSince(d0) / 86400.0)) + 1)
        }
        return max(1, state.memory.total_days)
    }

    func weeklyTaskCount(now: TimeInterval = Date().timeIntervalSince1970) -> Int {
        let today = Self.dayString(now)
        let cutoff = Self.dayString(now - 6 * 86400)
        return state.memory.weekly_tasks.reduce(0) { acc, kv in
            (kv.key >= cutoff && kv.key <= today) ? acc + kv.value : acc
        }
    }

    func contextualLine(zh: Bool, now: TimeInterval = Date().timeIntervalSince1970, returningDays: Int = 0, emotion: String? = nil) -> String {
        if returningDays >= 3 {
            return zh ? "好久不见，我还以为你把我忘了呢。" : "Long time no see—I almost thought you forgot about me!"
        }
        var pool: [String] = []
        let days = daysSinceMet(now: now)
        if days > 1 {
            pool.append(zh ? "今天是我们认识的第 \(days) 天啦！" : "Today marks day \(days) since we first met!")
        }
        let wtasks = weeklyTaskCount(now: now)
        if wtasks > 0 {
            pool.append(zh ? "这周已经陪你完成了 \(wtasks) 个任务，辛苦啦。" : "We've finished \(wtasks) tasks together this week—nice work!")
        }
        let emo = emotion ?? state.emotion.name
        let emoLines: [String: (String, String)] = [
            "happy": ("今天心情超好，要不要再击个掌？", "Feeling super happy today!"),
            "focused": ("正在认真陪你拍这一条，冲呀！", "Focused on this take with you!"),
            "sleepy": ("有点困啦…记得别熬太晚哦。", "Getting a bit sleepy… don't stay up too late."),
            "bored": ("好安静呀，要不要点个动作陪我玩？", "It's quiet… want to pick an action together?"),
            "impatient": ("还在等你点头呢～", "Still waiting for your confirmation~"),
            "sad": ("呜…刚才卡住了，我们再试一次吧。", "Aww… hit a snag earlier. Let's try again!"),
            "relaxed": ("呼——终于收工喘口气啦。", "Phew—time for a quick breather!"),
            "surprised": ("太棒啦！又有新进展了！", "Awesome! Look at that milestone!"),
        ]
        if let pair = emoLines[emo] { pool.append(zh ? pair.0 : pair.1) }
        if pool.isEmpty { pool.append(zh ? "今天也要一起好好加油呀！" : "Let's make today a great take together!") }
        return pool.randomElement()!
    }

    static func isDndActive(_ prefs: CompanionStateData.Preferences, localHM: (Int, Int)? = nil, now: TimeInterval = Date().timeIntervalSince1970) -> Bool {
        guard prefs.dnd_enabled else { return false }
        let comps = Calendar.current.dateComponents([.hour, .minute], from: Date(timeIntervalSince1970: now))
        let cur = (localHM?.0 ?? comps.hour ?? 0) * 60 + (localHM?.1 ?? comps.minute ?? 0)
        func parseHM(_ s: String) -> Int? {
            let parts = s.split(separator: ":")
            guard parts.count == 2, let h = Int(parts[0]), let m = Int(parts[1]) else { return nil }
            return h * 60 + m
        }
        guard let start = parseHM(prefs.dnd_start), let end = parseHM(prefs.dnd_end), start != end else { return false }
        return start < end ? (cur >= start && cur < end) : (cur >= start || cur < end)
    }

    func dueHealthReminder(lastSent: [String: TimeInterval], now: TimeInterval = Date().timeIntervalSince1970) -> (key: String, titleZh: String, bodyZh: String, titleEn: String, bodyEn: String)? {
        let prefs = state.preferences
        guard !Self.isDndActive(prefs, now: now) else { return nil }
        let hd = tuning.health_defaults
        let checks: [(String, Int, String, String, String, String)] = [
            ("eye_rest", prefs.reminder_intervals_min["eye_rest"] ?? hd.eye_rest_min,
             "护眼提醒", "已经盯着屏幕好一会儿了，看看远处放松一下眼睛吧～",
             "Eye Rest", "You've been looking at the screen for a while—rest your eyes!"),
            ("water", prefs.reminder_intervals_min["water"] ?? hd.water_min,
             "喝水提醒", "场记休息时间！喝一口水润润喉吧～",
             "Hydration Break", "Quick water break! Take a sip and stay hydrated~"),
            ("sedentary", prefs.reminder_intervals_min["sedentary"] ?? hd.sedentary_min,
             "久坐提醒", "坐太久啦，站起来伸个懒腰走两步吧！",
             "Stretch Break", "You've been sitting a while—stand up and stretch!"),
        ]
        for (key, mins, tzh, bzh, ten, ben) in checks {
            guard prefs.reminders[key] ?? true else { continue }
            let prev = lastSent[key] ?? now
            if now - prev >= Double(max(1, mins) * 60) { return (key, tzh, bzh, ten, ben) }
        }
        if prefs.reminders["late_night"] ?? true {
            let hour = Calendar.current.component(.hour, from: Date(timeIntervalSince1970: now))
            if hour >= hd.late_night_hour || hour < 4 {
                let prev = lastSent["late_night"] ?? 0
                if now - prev >= 3600 {
                    return ("late_night", "深夜提醒", "夜深啦，注意休息，明天继续开工哦！",
                            "Late Night", "It's getting late—remember to get some rest!")
                }
            }
        }
        return nil
    }
}

// MARK: - 原生 AppKit 轻量陪伴管理面板

final class CompanionPanelController: NSWindowController {
    struct Callbacks {
        let isZh: () -> Bool
        let getManager: () -> CompanionManager
        let getLiveEmotion: () -> String
        let getFocusStatus: () -> (phase: String, remaining: Double, total: Int, paused: Bool)
        let getBridgeInfo: () -> (enabled: Bool, selected: String?, statuses: [String: String])
        let getPrefsInfo: () -> (displayHidden: Bool, autoplay: Bool, pinned: Bool, uiLanguage: String, notifyMode: String, updateAuto: Bool)
        let moves: () -> [String]
        let frameFor: (String, Int) -> NSImage?
        let playMove: (String) -> Void
        let getPreviewImages: () -> [NSImage]
        let onStartFocus: (Int, Int) -> Void
        let onTogglePauseFocus: () -> Void
        let onStopFocus: () -> Void
        let onSetDisplay: (String) -> Void
        let onToggleAutoplay: () -> Void
        let onTogglePinned: () -> Void
        let onToggleBridge: () -> Void
        let onSetLanguage: (String) -> Void
        let onSetNotify: (String) -> Void
        let onToggleUpdateCheck: () -> Void
    }

    private let cb: Callbacks
    private var activeTab = "home"
    private let sidebar = NSView()
    private let contentArea = NSView()
    private var navButtons: [String: NSButton] = [:]
    private var previewView: NSImageView?
    private var previewTimer: Timer?
    private var previewIdx = 0
    private var focusLabel: NSTextField?
    private var focusSubLabel: NSTextField?
    private var refreshTimer: Timer?

    private static let tabs: [(key: String, zh: String, en: String)] = [
        ("home", "我的可米", "My Comi"),
        ("gallery", "动作图鉴", "Moves"),
        ("focus", "专注陪伴", "Focus & Health"),
        ("achievements", "成就收藏", "Achievements"),
        ("work", "工作联动", "Work Bridge"),
        ("settings", "个性设置", "Preferences"),
    ]

    init(callbacks: Callbacks) {
        self.cb = callbacks
        let win = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 730, height: 500),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered, defer: false
        )
        win.minSize = NSSize(width: 730, height: 520)
        win.center()
        win.isReleasedWhenClosed = false
        super.init(window: win)
        setupLayout()
        applyTheme()
        renderTab()
        startTimers()
    }
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    func show(tab: String = "home") {
        if Self.tabs.contains(where: { $0.key == tab }) { activeTab = tab }
        applyTheme()
        renderTab()
        window?.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func refreshIfVisible() {
        guard window?.isVisible == true else { return }
        applyTheme()
        renderTab()
    }

    private func t(_ zh: String, _ en: String) -> String { cb.isZh() ? zh : en }

    private var isDark: Bool {
        let pref = cb.getManager().state.preferences.panel_theme
        if pref == "dark" { return true }
        if pref == "light" { return false }
        return NSApp.effectiveAppearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua
    }

    private var accentColor: NSColor {
        isDark ? NSColor(srgbRed: 0.65, green: 0.54, blue: 0.88, alpha: 1)
               : NSColor(srgbRed: 0.49, green: 0.38, blue: 0.72, alpha: 1)
    }
    private var cyanColor: NSColor {
        isDark ? NSColor(srgbRed: 0.27, green: 0.71, blue: 0.84, alpha: 1)
               : NSColor(srgbRed: 0.15, green: 0.59, blue: 0.72, alpha: 1)
    }
    private var cardBg: NSColor {
        isDark ? NSColor(srgbRed: 0.15, green: 0.14, blue: 0.21, alpha: 1)
               : NSColor(srgbRed: 0.99, green: 0.985, blue: 0.995, alpha: 1)
    }
    private var sidebarBg: NSColor {
        isDark ? NSColor(srgbRed: 0.13, green: 0.12, blue: 0.18, alpha: 1)
               : NSColor(srgbRed: 0.93, green: 0.91, blue: 0.97, alpha: 1)
    }
    private var windowBg: NSColor {
        isDark ? NSColor(srgbRed: 0.10, green: 0.09, blue: 0.14, alpha: 1)
               : NSColor(srgbRed: 0.97, green: 0.96, blue: 0.99, alpha: 1)
    }
    private var borderColor: NSColor {
        isDark ? NSColor(srgbRed: 0.24, green: 0.21, blue: 0.33, alpha: 1)
               : NSColor(srgbRed: 0.87, green: 0.84, blue: 0.94, alpha: 1)
    }

    private func setupLayout() {
        guard let root = window?.contentView else { return }
        root.wantsLayer = true
        sidebar.wantsLayer = true
        contentArea.wantsLayer = true
        sidebar.translatesAutoresizingMaskIntoConstraints = false
        contentArea.translatesAutoresizingMaskIntoConstraints = false
        root.addSubview(sidebar)
        root.addSubview(contentArea)
        NSLayoutConstraint.activate([
            sidebar.leadingAnchor.constraint(equalTo: root.leadingAnchor),
            sidebar.topAnchor.constraint(equalTo: root.topAnchor),
            sidebar.bottomAnchor.constraint(equalTo: root.bottomAnchor),
            sidebar.widthAnchor.constraint(equalToConstant: 162),
            contentArea.leadingAnchor.constraint(equalTo: sidebar.trailingAnchor, constant: 16),
            contentArea.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -16),
            contentArea.topAnchor.constraint(equalTo: root.topAnchor, constant: 16),
            contentArea.bottomAnchor.constraint(equalTo: root.bottomAnchor, constant: -16),
        ])
        buildSidebar()
    }

    private func buildSidebar() {
        sidebar.subviews.forEach { $0.removeFromSuperview() }
        navButtons.removeAll()
        let title = NSTextField(labelWithString: "Comi Pet")
        title.font = .systemFont(ofSize: 16, weight: .bold)
        title.textColor = accentColor
        title.translatesAutoresizingMaskIntoConstraints = false
        sidebar.addSubview(title)

        let sub = NSTextField(labelWithString: t("专属陪伴工作台", "Desktop Companion"))
        sub.font = .systemFont(ofSize: 11)
        sub.textColor = .secondaryLabelColor
        sub.translatesAutoresizingMaskIntoConstraints = false
        sidebar.addSubview(sub)

        NSLayoutConstraint.activate([
            title.leadingAnchor.constraint(equalTo: sidebar.leadingAnchor, constant: 16),
            title.topAnchor.constraint(equalTo: sidebar.topAnchor, constant: 20),
            sub.leadingAnchor.constraint(equalTo: title.leadingAnchor),
            sub.topAnchor.constraint(equalTo: title.bottomAnchor, constant: 2),
        ])

        var prevAnchor = sub.bottomAnchor
        for (idx, item) in Self.tabs.enumerated() {
            let btn = NSButton(title: t(item.zh, item.en), target: self, action: #selector(selectNav(_:)))
            let symbols = ["house", "film", "timer", "rosette", "terminal", "slider.horizontal.3"]
            btn.image = NSImage(systemSymbolName: symbols[idx], accessibilityDescription: nil)
            btn.imagePosition = .imageLeading
            btn.title = "  " + btn.title
            btn.identifier = NSUserInterfaceItemIdentifier(item.key)
            btn.isBordered = false
            btn.wantsLayer = true
            btn.layer?.cornerRadius = 8
            btn.alignment = .left
            btn.font = .systemFont(ofSize: 13, weight: item.key == activeTab ? .semibold : .regular)
            btn.translatesAutoresizingMaskIntoConstraints = false
            sidebar.addSubview(btn)
            NSLayoutConstraint.activate([
                btn.leadingAnchor.constraint(equalTo: sidebar.leadingAnchor, constant: 12),
                btn.trailingAnchor.constraint(equalTo: sidebar.trailingAnchor, constant: -12),
                btn.topAnchor.constraint(equalTo: prevAnchor, constant: idx == 0 ? 18 : 6),
                btn.heightAnchor.constraint(equalToConstant: 34),
            ])
            navButtons[item.key] = btn
            prevAnchor = btn.bottomAnchor
        }
    }

    @objc private func selectNav(_ sender: NSButton) {
        guard let id = sender.identifier?.rawValue else { return }
        activeTab = id
        applyTheme()
        renderTab()
    }

    private func applyTheme() {
        let pref = cb.getManager().state.preferences.panel_theme
        window?.appearance = pref == "dark" ? NSAppearance(named: .darkAqua)
                           : (pref == "light" ? NSAppearance(named: .aqua) : nil)
        window?.title = t("Comi Pet · 陪伴中心", "Comi Pet · Companion")
        window?.contentView?.layer?.backgroundColor = windowBg.cgColor
        sidebar.layer?.backgroundColor = sidebarBg.cgColor
        buildSidebar()
        for (key, btn) in navButtons {
            let active = key == activeTab
            btn.layer?.backgroundColor = active ? accentColor.withAlphaComponent(0.16).cgColor : NSColor.clear.cgColor
            btn.contentTintColor = active ? accentColor : .labelColor
        }
    }

    private func startTimers() {
        previewTimer = Timer.scheduledTimer(withTimeInterval: 0.22, repeats: true) { [weak self] _ in
            guard let self, self.window?.isVisible == true, self.activeTab == "home", let pv = self.previewView else { return }
            let imgs = self.cb.getPreviewImages()
            guard !imgs.isEmpty else { return }
            self.previewIdx = (self.previewIdx + 1) % imgs.count
            pv.image = imgs[self.previewIdx]
        }
        refreshTimer = Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { [weak self] _ in
            guard let self, self.window?.isVisible == true, self.activeTab == "focus" else { return }
            self.updateFocusLabels()
        }
    }

    private func makeCard() -> NSView {
        let v = NSView()
        v.wantsLayer = true
        v.layer?.backgroundColor = cardBg.cgColor
        v.layer?.cornerRadius = 12
        v.layer?.borderWidth = 1
        v.layer?.borderColor = borderColor.cgColor
        v.translatesAutoresizingMaskIntoConstraints = false
        return v
    }

    private func renderTab() {
        galleryTimer?.invalidate()
        contentArea.subviews.forEach { $0.removeFromSuperview() }
        previewView = nil; focusLabel = nil; focusSubLabel = nil
        switch activeTab {
        case "home": renderHome()
        case "gallery": renderGallery()
        case "focus": renderFocus()
        case "achievements": renderAchievements()
        case "work": renderWork()
        default: renderSettings()
        }
    }

    private func fmtDuration(_ sec: Int) -> String {
        let s = max(0, sec)
        let h = s / 3600, m = (s % 3600) / 60
        return h > 0 ? "\(h)h \(String(format: "%02d", m))m" : "\(m)m"
    }

    // ---------- 1. 我的可米 ----------
    private var chosen = ""
    private var galleryStart = 0.0
    private var galleryTimer: Timer?
    private var favoritesOnly = false

    private func renderGallery() {
        let favorites = cb.getManager().state.preferences.favorites ?? []
        let moves = cb.moves().filter { !favoritesOnly || favorites.contains($0) }
        if !moves.contains(chosen) { chosen = moves.first ?? "" }
        let list = NSPopUpButton()
        let labels = ["CHEER": "打板", "SPIN": "观察四周", "RUN": "小跳快走", "SHY": "害羞", "BOUNCE": "弹跳", "HAPPY": "开心", "GREET": "挥手打招呼", "THINKING": "苦思冥想", "WORK": "工作", "REVIEW": "检查", "WAITING": "等待", "IMPATIENT": "等待不耐烦", "TOKEN_LOW": "额度不足（表演）", "RELIEVED": "松口气", "FAILED": "失落", "STRETCH": "伸懒腰", "DOZE": "打瞌睡", "RUBIK": "玩魔方", "YAWN": "困倦眨眼", "STOMP": "委屈表情", "CELEBRATE": "挥手庆祝", "SEARCH": "左右观察", "TRICK_OR_TREAT": "不给糖就捣蛋", "GHOST_SHEET": "白布幽灵", "VAMPIRE_CAPE": "吸血鬼披风亮相", "WITCH_SPELL": "小女巫施法", "BLACK_CAT": "黑猫", "GIFT_BOX": "拆圣诞礼物", "SANTA_HAT": "戴圣诞帽", "MINI_TREE": "点亮圣诞树", "SNOWMAN": "堆小雪人"]
        list.addItems(withTitles: moves.map { t(labels[$0] ?? $0, $0.replacingOccurrences(of: "_", with: " ").capitalized) })
        if let index = moves.firstIndex(of: chosen) { list.selectItem(at: index) }
        list.target = self
        list.action = #selector(changeMove(_:))
        let filter = NSButton(checkboxWithTitle: t("只看收藏", "Favorites only"), target: self, action: #selector(filterMoves))
        filter.state = favoritesOnly ? .on : .off
        let image = NSImageView()
        image.image = cb.frameFor(chosen, 0)
        image.widthAnchor.constraint(equalToConstant: 200).isActive = true
        image.heightAnchor.constraint(equalToConstant: 200).isActive = true
        galleryStart = ProcessInfo.processInfo.systemUptime
        galleryTimer = Timer.scheduledTimer(withTimeInterval: 0.04, repeats: true) { [weak self, weak image] timer in
            guard let self, let image, self.window?.isVisible == true else { timer.invalidate(); return }
            let ms = Int((ProcessInfo.processInfo.systemUptime - self.galleryStart) * 1000 * playbackSpeed)
            image.image = self.cb.frameFor(self.chosen, ms)
        }
        let favorite = NSButton(title: favorites.contains(chosen) ? t("★ 已收藏","★ Saved") : t("☆ 收藏","☆ Save"), target: self, action: #selector(toggleFavorite))
        let play = NSButton(title: t("桌面播放","Play on desktop"), target: self, action: #selector(playSelected))
        let share = NSButton(title: t("复制试玩链接","Copy link"), target: self, action: #selector(copyMove(_:)))
        share.isHidden = !Self.sharedMoves.contains(chosen)
        for button in [favorite, play, share] { button.isEnabled = !chosen.isEmpty }
        if chosen.isEmpty { list.addItem(withTitle: t("还没有收藏","No favorites yet")); list.isEnabled = false }
        let stage = makeCard()
        stage.addSubview(image)
        image.translatesAutoresizingMaskIntoConstraints = false
        stage.widthAnchor.constraint(equalToConstant: 448).isActive = true
        stage.heightAnchor.constraint(equalToConstant: 220).isActive = true
        image.centerXAnchor.constraint(equalTo: stage.centerXAnchor).isActive = true
        image.centerYAnchor.constraint(equalTo: stage.centerYAnchor, constant: -14).isActive = true
        for step in [-1, 1] {
            let arrow = NSButton(image: NSImage(systemSymbolName: step < 0 ? "chevron.left.circle.fill" : "chevron.right.circle.fill", accessibilityDescription: step < 0 ? t("上一个","Previous") : t("下一个","Next"))!, target: self, action: #selector(stepMove(_:)))
            arrow.tag = step
            arrow.isBordered = false
            arrow.contentTintColor = accentColor
            arrow.symbolConfiguration = NSImage.SymbolConfiguration(pointSize: 24, weight: .regular)
            arrow.isEnabled = moves.count > 1
            arrow.translatesAutoresizingMaskIntoConstraints = false
            stage.addSubview(arrow)
            arrow.centerXAnchor.constraint(equalTo: stage.centerXAnchor, constant: CGFloat(step * 180)).isActive = true
            arrow.centerYAnchor.constraint(equalTo: stage.centerYAnchor).isActive = true
        }
        let count = NSTextField(labelWithString: String(format: "%02d  /  %02d", list.indexOfSelectedItem + (moves.isEmpty ? 0 : 1), moves.count))
        count.font = .monospacedDigitSystemFont(ofSize: 12, weight: .medium)
        count.textColor = .secondaryLabelColor
        count.translatesAutoresizingMaskIntoConstraints = false
        stage.addSubview(count)
        count.centerXAnchor.constraint(equalTo: stage.centerXAnchor).isActive = true
        count.bottomAnchor.constraint(equalTo: stage.bottomAnchor, constant: -10).isActive = true
        play.bezelColor = accentColor
        let stack = NSStackView(views: [NSStackView(views: [list, filter]), stage, NSStackView(views: [favorite, play, share])])
        stack.orientation = .vertical
        stack.spacing = 20
        stack.translatesAutoresizingMaskIntoConstraints = false
        contentArea.addSubview(stack)
        stack.centerXAnchor.constraint(equalTo: contentArea.centerXAnchor).isActive = true
        stack.centerYAnchor.constraint(equalTo: contentArea.centerYAnchor).isActive = true
    }

    private static let sharedMoves: Set<String> = ["GIFT_BOX","SANTA_HAT","MINI_TREE","SNOWMAN","BLACK_CAT","TRICK_OR_TREAT","GREET","BOUNCE","RUBIK","STRETCH","YAWN","SEARCH","WORK","THINKING","WAITING","FAILED","RELIEVED","CELEBRATE"]
    @objc private func changeMove(_ sender: NSPopUpButton) {
        let favorites = cb.getManager().state.preferences.favorites ?? []
        let moves = cb.moves().filter { !favoritesOnly || favorites.contains($0) }
        guard moves.indices.contains(sender.indexOfSelectedItem) else { return }
        chosen = moves[sender.indexOfSelectedItem]
        renderTab()
    }
    @objc private func stepMove(_ sender: NSButton) {
        let favorites = cb.getManager().state.preferences.favorites ?? []
        let moves = cb.moves().filter { !favoritesOnly || favorites.contains($0) }
        guard let index = moves.firstIndex(of: chosen) else { return }
        chosen = moves[(index + sender.tag + moves.count) % moves.count]
        renderTab()
    }
    @objc private func filterMoves() { favoritesOnly.toggle(); renderTab() }
    @objc private func toggleFavorite() {
        let mgr = cb.getManager()
        var ids = mgr.state.preferences.favorites ?? []
        if ids.contains(chosen) { ids.removeAll { $0 == chosen } } else { ids.append(chosen) }
        mgr.state.preferences.favorites = ids
        mgr.save()
        renderTab()
    }
    @objc private func playSelected() { cb.playMove(chosen) }
    @objc private func copyMove(_ sender: NSButton) {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString("https://ivenkoolab.github.io/desktop-pet/?lang=" + t("zh","en") + "#" + chosen, forType: .string)
        sender.title = t("已复制","Copied")
    }

    private func renderHome() {
        let mgr = cb.getManager()
        let st = mgr.state
        let zh = cb.isZh()

        let hero = makeCard()
        contentArea.addSubview(hero)
        NSLayoutConstraint.activate([
            hero.topAnchor.constraint(equalTo: contentArea.topAnchor),
            hero.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            hero.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            hero.heightAnchor.constraint(equalToConstant: 172),
        ])

        let previewBox = NSView()
        previewBox.wantsLayer = true
        previewBox.layer?.cornerRadius = 10
        previewBox.layer?.backgroundColor = sidebarBg.cgColor
        previewBox.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(previewBox)

        let pv = NSImageView()
        pv.imageScaling = .scaleProportionallyUpOrDown
        pv.image = cb.getPreviewImages().first
        pv.translatesAutoresizingMaskIntoConstraints = false
        previewBox.addSubview(pv)
        previewView = pv

        let info = mgr.levelInfo()
        let lvlTitle = NSTextField(labelWithString: "Lv.\(info.level)  \(zh ? info.zh : info.en)")
        lvlTitle.font = .systemFont(ofSize: 18, weight: .bold)
        lvlTitle.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(lvlTitle)

        let emo = cb.getLiveEmotion()
        let eMeta = CompanionManager.emotionLabels[emo] ?? ("平静", "Calm", "🐾")
        let emoLabel = NSTextField(labelWithString: "\(eMeta.icon) \(zh ? eMeta.zh : eMeta.en)")
        emoLabel.font = .systemFont(ofSize: 12, weight: .semibold)
        emoLabel.textColor = cyanColor
        emoLabel.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(emoLabel)

        let affStr = info.next.map { "♥ \(st.affection) / \($0)" } ?? "♥ \(st.affection) (MAX)"
        let affLabel = NSTextField(labelWithString: affStr)
        affLabel.font = .systemFont(ofSize: 13, weight: .semibold)
        affLabel.textColor = NSColor(srgbRed: 0.85, green: 0.36, blue: 0.48, alpha: 1)
        affLabel.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(affLabel)

        let bar = NSView()
        bar.wantsLayer = true
        bar.layer?.cornerRadius = 4
        bar.layer?.backgroundColor = sidebarBg.cgColor
        let fill = NSView()
        fill.wantsLayer = true
        fill.layer?.cornerRadius = 4
        fill.layer?.backgroundColor = accentColor.cgColor
        fill.translatesAutoresizingMaskIntoConstraints = false
        bar.addSubview(fill)
        let ratio: Double = info.next.map { Double(st.affection - info.floor) / Double(max(1, $0 - info.floor)) } ?? 1.0
        NSLayoutConstraint.activate([
            bar.heightAnchor.constraint(equalToConstant: 8),
            fill.leadingAnchor.constraint(equalTo: bar.leadingAnchor),
            fill.topAnchor.constraint(equalTo: bar.topAnchor),
            fill.heightAnchor.constraint(equalTo: bar.heightAnchor),
            fill.widthAnchor.constraint(equalTo: bar.widthAnchor, multiplier: max(0, min(1, ratio)))
        ])
        bar.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(bar)

        let quote = NSTextField(wrappingLabelWithString: "“\(mgr.contextualLine(zh: zh, emotion: emo))”")
        quote.font = .systemFont(ofSize: 12)
        quote.textColor = .secondaryLabelColor
        quote.translatesAutoresizingMaskIntoConstraints = false
        hero.addSubview(quote)

        NSLayoutConstraint.activate([
            previewBox.leadingAnchor.constraint(equalTo: hero.leadingAnchor, constant: 14),
            previewBox.centerYAnchor.constraint(equalTo: hero.centerYAnchor),
            previewBox.widthAnchor.constraint(equalToConstant: 140),
            previewBox.heightAnchor.constraint(equalToConstant: 140),
            pv.leadingAnchor.constraint(equalTo: previewBox.leadingAnchor, constant: 6),
            pv.trailingAnchor.constraint(equalTo: previewBox.trailingAnchor, constant: -6),
            pv.topAnchor.constraint(equalTo: previewBox.topAnchor, constant: 6),
            pv.bottomAnchor.constraint(equalTo: previewBox.bottomAnchor, constant: -6),
            lvlTitle.leadingAnchor.constraint(equalTo: previewBox.trailingAnchor, constant: 16),
            lvlTitle.topAnchor.constraint(equalTo: hero.topAnchor, constant: 20),
            emoLabel.trailingAnchor.constraint(equalTo: hero.trailingAnchor, constant: -16),
            emoLabel.centerYAnchor.constraint(equalTo: lvlTitle.centerYAnchor),
            affLabel.leadingAnchor.constraint(equalTo: lvlTitle.leadingAnchor),
            affLabel.topAnchor.constraint(equalTo: lvlTitle.bottomAnchor, constant: 10),
            bar.leadingAnchor.constraint(equalTo: lvlTitle.leadingAnchor),
            bar.trailingAnchor.constraint(equalTo: hero.trailingAnchor, constant: -16),
            bar.topAnchor.constraint(equalTo: affLabel.bottomAnchor, constant: 6),
            quote.leadingAnchor.constraint(equalTo: lvlTitle.leadingAnchor),
            quote.trailingAnchor.constraint(equalTo: hero.trailingAnchor, constant: -16),
            quote.topAnchor.constraint(equalTo: bar.bottomAnchor, constant: 12),
        ])

        let days = mgr.daysSinceMet()
        let stats: [(String, String)] = [
            (t("相识天数", "Days Known"), t("\(days) 天", "\(days)d")),
            (t("连续陪伴", "Streak"), t("\(st.memory.streak_days) 天", "\(st.memory.streak_days)d")),
            (t("今日陪伴", "Today Active"), fmtDuration(st.daily.companion_seconds)),
            (t("累计陪伴", "Total Active"), fmtDuration(st.memory.total_companion_seconds)),
            (t("完成任务", "Tasks Done"), "\(st.memory.tasks_completed)"),
            (t("今日专注", "Today Focus"), fmtDuration(st.daily.focus_seconds)),
        ]
        let grid = NSGridView(numberOfColumns: 3, rows: 2)
        grid.rowSpacing = 10; grid.columnSpacing = 10
        grid.translatesAutoresizingMaskIntoConstraints = false
        contentArea.addSubview(grid)
        for idx in 0..<6 {
            let r = idx / 3, c = idx % 3
            let cell = makeCard()
            let lbl = NSTextField(labelWithString: stats[idx].0)
            lbl.font = .systemFont(ofSize: 11); lbl.textColor = .secondaryLabelColor
            lbl.translatesAutoresizingMaskIntoConstraints = false
            let val = NSTextField(labelWithString: stats[idx].1)
            val.font = .systemFont(ofSize: 16, weight: .bold)
            val.translatesAutoresizingMaskIntoConstraints = false
            cell.addSubview(lbl); cell.addSubview(val)
            NSLayoutConstraint.activate([
                cell.heightAnchor.constraint(equalToConstant: 74),
                lbl.leadingAnchor.constraint(equalTo: cell.leadingAnchor, constant: 12),
                lbl.topAnchor.constraint(equalTo: cell.topAnchor, constant: 14),
                val.leadingAnchor.constraint(equalTo: lbl.leadingAnchor),
                val.topAnchor.constraint(equalTo: lbl.bottomAnchor, constant: 6),
            ])
            let icons = ["calendar", "flame.fill", "sun.max.fill", "clock.fill", "checkmark.circle.fill", "timer"]
            let icon = NSImageView()
            icon.image = NSImage(systemSymbolName: icons[idx], accessibilityDescription: nil)
            icon.contentTintColor = [accentColor, .systemOrange, .systemTeal][c]
            icon.translatesAutoresizingMaskIntoConstraints = false
            cell.addSubview(icon)
            icon.trailingAnchor.constraint(equalTo: cell.trailingAnchor, constant: -12).isActive = true
            icon.centerYAnchor.constraint(equalTo: lbl.centerYAnchor).isActive = true
            grid.cell(atColumnIndex: c, rowIndex: r).contentView = cell
            cell.widthAnchor.constraint(equalTo: contentArea.widthAnchor, multiplier: 1.0 / 3, constant: -20.0 / 3).isActive = true
        }
        NSLayoutConstraint.activate([
            grid.topAnchor.constraint(equalTo: hero.bottomAnchor, constant: 14),
            grid.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            grid.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
        ])

        let favCard = makeCard()
        contentArea.addSubview(favCard)
        let topH = st.memory.harness_counts.max { $0.value < $1.value }?.key ?? t("暂无记录", "None yet")
        let topA = st.memory.action_counts.max { $0.value < $1.value }?.key ?? t("暂无记录", "None yet")
        let favText = NSTextField(labelWithString: t(
            "最常助手：\(topH)   ·   最爱动作：\(topA)   ·   已解锁成就：\(st.achievements.count)/\(CompanionManager.achievements.count)",
            "Top Harness: \(topH)   ·   Favorite Action: \(topA)   ·   Achievements: \(st.achievements.count)/\(CompanionManager.achievements.count)"
        ))
        favText.font = .systemFont(ofSize: 12); favText.textColor = .secondaryLabelColor
        favText.translatesAutoresizingMaskIntoConstraints = false
        favCard.addSubview(favText)
        NSLayoutConstraint.activate([
            favCard.topAnchor.constraint(equalTo: grid.bottomAnchor, constant: 14),
            favCard.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            favCard.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            favCard.heightAnchor.constraint(equalToConstant: 44),
            favText.leadingAnchor.constraint(equalTo: favCard.leadingAnchor, constant: 14),
            favText.centerYAnchor.constraint(equalTo: favCard.centerYAnchor),
        ])
    }

    // ---------- 2. 专注陪伴 ----------
    private var customFocusField: NSTextField?
    private var customBreakField: NSTextField?
    private var dndStartField: NSTextField?
    private var dndEndField: NSTextField?
    private var dndCheck: NSButton?

    private func renderFocus() {
        let mgr = cb.getManager()
        let prefs = mgr.state.preferences
        let pom = makeCard()
        contentArea.addSubview(pom)
        NSLayoutConstraint.activate([
            pom.topAnchor.constraint(equalTo: contentArea.topAnchor),
            pom.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            pom.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            pom.heightAnchor.constraint(equalToConstant: 220),
        ])

        let heading = NSTextField(labelWithString: t("番茄专注计时", "Pomodoro Focus Timer"))
        heading.font = .systemFont(ofSize: 14, weight: .bold); heading.translatesAutoresizingMaskIntoConstraints = false
        let timerLbl = NSTextField(labelWithString: ""); timerLbl.font = .monospacedDigitSystemFont(ofSize: 24, weight: .bold)
        timerLbl.textColor = accentColor; timerLbl.translatesAutoresizingMaskIntoConstraints = false
        focusLabel = timerLbl
        let subLbl = NSTextField(labelWithString: ""); subLbl.font = .systemFont(ofSize: 12)
        subLbl.textColor = .secondaryLabelColor; subLbl.translatesAutoresizingMaskIntoConstraints = false
        focusSubLabel = subLbl

        let b25 = NSButton(title: t("25+5 分钟", "25+5m"), target: self, action: #selector(start25))
        let b50 = NSButton(title: t("50+10 分钟", "50+10m"), target: self, action: #selector(start50))
        let bPause = NSButton(title: t("暂停 / 继续", "Pause / Resume"), target: self, action: #selector(togglePause))
        let bStop = NSButton(title: t("结束本轮", "Stop"), target: self, action: #selector(stopFocus))
        let btnRow = NSStackView(views: [b25, b50, bPause, bStop])
        btnRow.spacing = 8; btnRow.translatesAutoresizingMaskIntoConstraints = false

        let fField = NSTextField(string: "\(prefs.focus_minutes)"); fField.translatesAutoresizingMaskIntoConstraints = false
        let brField = NSTextField(string: "\(prefs.break_minutes)"); brField.translatesAutoresizingMaskIntoConstraints = false
        customFocusField = fField; customBreakField = brField
        let bCustom = NSButton(title: t("开始自定义", "Start Custom"), target: self, action: #selector(startCustom))
        let customLbl = NSTextField(labelWithString: t("自定义专注/休息(分):", "Custom focus/break (m):"))
        customLbl.font = .systemFont(ofSize: 12); customLbl.textColor = .secondaryLabelColor
        let customRow = NSStackView(views: [customLbl, fField, brField, bCustom])
        customRow.spacing = 8; customRow.translatesAutoresizingMaskIntoConstraints = false

        let autoChk = NSButton(checkboxWithTitle: t("休息结束后自动进入下一轮", "Auto-start next round after break"),
                               target: self, action: #selector(toggleAutoRound(_:)))
        autoChk.state = prefs.auto_next_round ? .on : .off
        autoChk.translatesAutoresizingMaskIntoConstraints = false

        [heading, timerLbl, subLbl, btnRow, customRow, autoChk].forEach { pom.addSubview($0) }
        NSLayoutConstraint.activate([
            heading.leadingAnchor.constraint(equalTo: pom.leadingAnchor, constant: 14),
            heading.topAnchor.constraint(equalTo: pom.topAnchor, constant: 14),
            timerLbl.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            timerLbl.topAnchor.constraint(equalTo: heading.bottomAnchor, constant: 8),
            subLbl.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            subLbl.topAnchor.constraint(equalTo: timerLbl.bottomAnchor, constant: 4),
            btnRow.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            btnRow.topAnchor.constraint(equalTo: subLbl.bottomAnchor, constant: 12),
            fField.widthAnchor.constraint(equalToConstant: 44),
            brField.widthAnchor.constraint(equalToConstant: 44),
            customRow.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            customRow.topAnchor.constraint(equalTo: btnRow.bottomAnchor, constant: 10),
            autoChk.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            autoChk.topAnchor.constraint(equalTo: customRow.bottomAnchor, constant: 10),
        ])
        updateFocusLabels()

        // 健康提醒卡
        let hCard = makeCard()
        contentArea.addSubview(hCard)
        NSLayoutConstraint.activate([
            hCard.topAnchor.constraint(equalTo: pom.bottomAnchor, constant: 14),
            hCard.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            hCard.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            hCard.heightAnchor.constraint(equalToConstant: 148),
        ])
        let hTitle = NSTextField(labelWithString: t("健康提醒与免打扰", "Health Reminders & Quiet Hours"))
        hTitle.font = .systemFont(ofSize: 14, weight: .bold); hTitle.translatesAutoresizingMaskIntoConstraints = false
        hCard.addSubview(hTitle)

        var remChecks: [NSButton] = []
        for (k, lzh, len) in [("water","喝水提醒","Hydration"),("sedentary","久坐提醒","Stretch"),
                              ("eye_rest","护眼提醒","Eye Rest"),("late_night","深夜休息","Late Night")] {
            let chk = NSButton(checkboxWithTitle: t(lzh, len), target: self, action: #selector(toggleReminder(_:)))
            chk.identifier = NSUserInterfaceItemIdentifier(k)
            chk.state = (prefs.reminders[k] ?? true) ? .on : .off
            remChecks.append(chk)
        }
        let remStack = NSStackView(views: remChecks)
        remStack.spacing = 14; remStack.translatesAutoresizingMaskIntoConstraints = false
        hCard.addSubview(remStack)

        let dndChk = NSButton(checkboxWithTitle: t("免打扰时段:", "Quiet hours:"), target: self, action: #selector(saveDnd))
        dndChk.state = prefs.dnd_enabled ? .on : .off; dndCheck = dndChk
        let ds = NSTextField(string: prefs.dnd_start); dndStartField = ds
        let de = NSTextField(string: prefs.dnd_end); dndEndField = de
        let dndSave = NSButton(title: t("保存", "Save"), target: self, action: #selector(saveDnd))
        let dndStack = NSStackView(views: [dndChk, ds, NSTextField(labelWithString: "–"), de, dndSave])
        dndStack.spacing = 8; dndStack.translatesAutoresizingMaskIntoConstraints = false
        hCard.addSubview(dndStack)

        NSLayoutConstraint.activate([
            hTitle.leadingAnchor.constraint(equalTo: hCard.leadingAnchor, constant: 14),
            hTitle.topAnchor.constraint(equalTo: hCard.topAnchor, constant: 14),
            remStack.leadingAnchor.constraint(equalTo: hTitle.leadingAnchor),
            remStack.topAnchor.constraint(equalTo: hTitle.bottomAnchor, constant: 12),
            ds.widthAnchor.constraint(equalToConstant: 60),
            de.widthAnchor.constraint(equalToConstant: 60),
            dndStack.leadingAnchor.constraint(equalTo: hTitle.leadingAnchor),
            dndStack.topAnchor.constraint(equalTo: remStack.bottomAnchor, constant: 14),
        ])
    }

    private func updateFocusLabels() {
        let info = cb.getFocusStatus()
        let st = cb.getManager().state
        if info.phase == "idle" {
            focusLabel?.stringValue = t("未开始", "Ready")
        } else {
            let rem = max(0, Int(info.remaining))
            let mm = rem / 60, ss = rem % 60
            let phaseText = info.phase == "focus" ? t("专注中", "Focusing") : t("休息中", "Break")
            let pauseText = info.paused ? t(" · 已暂停", " · Paused") : ""
            focusLabel?.stringValue = String(format: "%02d:%02d  (%@%@)", mm, ss, phaseText, pauseText)
        }
        focusSubLabel?.stringValue = t(
            "今日专注：\(st.daily.pomodoros) 轮 · \(st.daily.focus_seconds / 60) 分钟  |  累计：\(st.memory.pomodoros_completed) 轮",
            "Today: \(st.daily.pomodoros) rounds · \(st.daily.focus_seconds / 60)m  |  Total: \(st.memory.pomodoros_completed) rounds"
        )
    }

    @objc private func start25() { cb.onStartFocus(25, 5); updateFocusLabels() }
    @objc private func start50() { cb.onStartFocus(50, 10); updateFocusLabels() }
    @objc private func startCustom() {
        let fm = max(1, min(180, Int(customFocusField?.stringValue ?? "") ?? 25))
        let bm = max(1, min(60, Int(customBreakField?.stringValue ?? "") ?? 5))
        cb.onStartFocus(fm, bm); updateFocusLabels()
    }
    @objc private func togglePause() { cb.onTogglePauseFocus(); updateFocusLabels() }
    @objc private func stopFocus() { cb.onStopFocus(); updateFocusLabels() }
    @objc private func toggleAutoRound(_ sender: NSButton) {
        cb.getManager().state.preferences.auto_next_round = (sender.state == .on)
        cb.getManager().save()
    }
    @objc private func toggleReminder(_ sender: NSButton) {
        guard let k = sender.identifier?.rawValue else { return }
        cb.getManager().state.preferences.reminders[k] = (sender.state == .on)
        cb.getManager().save()
    }
    @objc private func saveDnd() {
        let mgr = cb.getManager()
        mgr.state.preferences.dnd_enabled = (dndCheck?.state == .on)
        mgr.state.preferences.dnd_start = dndStartField?.stringValue.trimmingCharacters(in: .whitespaces) ?? "23:00"
        mgr.state.preferences.dnd_end = dndEndField?.stringValue.trimmingCharacters(in: .whitespaces) ?? "08:00"
        mgr.save()
    }

    // ---------- 3. 成就收藏 ----------
    private func renderAchievements() {
        let mgr = cb.getManager()
        let zh = cb.isZh()
        let header = NSTextField(labelWithString: t(
            "成就收藏（已解锁 \(mgr.state.achievements.count) / \(CompanionManager.achievements.count)）",
            "Achievements (\(mgr.state.achievements.count) / \(CompanionManager.achievements.count) Unlocked)"
        ))
        header.font = .systemFont(ofSize: 14, weight: .bold); header.translatesAutoresizingMaskIntoConstraints = false
        contentArea.addSubview(header)

        let scroll = NSScrollView()
        scroll.hasVerticalScroller = true; scroll.drawsBackground = false; scroll.translatesAutoresizingMaskIntoConstraints = false
        let stack = NSStackView(); stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 8
        stack.translatesAutoresizingMaskIntoConstraints = false

        let sorted = CompanionManager.achievements.sorted {
            (mgr.state.achievements[$0.id] != nil) && (mgr.state.achievements[$1.id] == nil)
        }
        for item in sorted {
            let unlockedAt = mgr.state.achievements[item.id]
            let val = min(item.target, mgr.metricValue(item.metric))
            let card = makeCard()
            let title = NSTextField(labelWithString: "\(item.icon)  \(zh ? item.zh : item.en)")
            title.font = .systemFont(ofSize: 13, weight: .semibold)
            title.textColor = unlockedAt != nil ? .labelColor : .secondaryLabelColor
            title.translatesAutoresizingMaskIntoConstraints = false
            let badge = NSTextField(labelWithString: unlockedAt.map { "✅ \(String($0.prefix(10)))" } ?? "\(val) / \(item.target)")
            badge.font = .systemFont(ofSize: 11, weight: .medium)
            badge.textColor = unlockedAt != nil ? NSColor.systemGreen : .secondaryLabelColor
            badge.translatesAutoresizingMaskIntoConstraints = false
            let desc = NSTextField(labelWithString: zh ? item.descZh : item.descEn)
            desc.font = .systemFont(ofSize: 11); desc.textColor = .secondaryLabelColor
            desc.translatesAutoresizingMaskIntoConstraints = false
            [title, badge, desc].forEach { card.addSubview($0) }
            NSLayoutConstraint.activate([
                card.widthAnchor.constraint(equalToConstant: 500),
                card.heightAnchor.constraint(equalToConstant: 54),
                title.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 12),
                title.topAnchor.constraint(equalTo: card.topAnchor, constant: 8),
                badge.trailingAnchor.constraint(equalTo: card.trailingAnchor, constant: -12),
                badge.centerYAnchor.constraint(equalTo: title.centerYAnchor),
                desc.leadingAnchor.constraint(equalTo: title.leadingAnchor),
                desc.topAnchor.constraint(equalTo: title.bottomAnchor, constant: 3),
            ])
            stack.addArrangedSubview(card)
        }
        final class TopAlignedView: NSView { override var isFlipped: Bool { true } }
        let doc = TopAlignedView(frame: NSRect(x: 0, y: 0, width: 515, height: max(400, sorted.count * 62)))
        doc.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: doc.topAnchor),
            stack.leadingAnchor.constraint(equalTo: doc.leadingAnchor),
        ])
        scroll.documentView = doc
        contentArea.addSubview(scroll)
        NSLayoutConstraint.activate([
            header.topAnchor.constraint(equalTo: contentArea.topAnchor),
            header.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            scroll.topAnchor.constraint(equalTo: header.bottomAnchor, constant: 10),
            scroll.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            scroll.bottomAnchor.constraint(equalTo: contentArea.bottomAnchor),
        ])
    }

    // ---------- 4. 工作联动 ----------
    private func renderWork() {
        let mgr = cb.getManager()
        let b = cb.getBridgeInfo()
        let card = makeCard()
        contentArea.addSubview(card)
        NSLayoutConstraint.activate([
            card.topAnchor.constraint(equalTo: contentArea.topAnchor),
            card.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            card.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            card.heightAnchor.constraint(equalToConstant: 360),
        ])
        let head = NSTextField(labelWithString: t("编码助手联动状态", "Coding-Agent Bridge"))
        head.font = .systemFont(ofSize: 14, weight: .bold); head.translatesAutoresizingMaskIntoConstraints = false
        let summary = NSTextField(labelWithString: t(
            "今日完成：\(mgr.state.daily.tasks)   |   累计完成：\(mgr.state.memory.tasks_completed)   |   关注来源：\(b.selected ?? "自动")",
            "Today: \(mgr.state.daily.tasks)   |   Total: \(mgr.state.memory.tasks_completed)   |   Source: \(b.selected ?? "Auto")"
        ))
        summary.font = .systemFont(ofSize: 12); summary.textColor = .secondaryLabelColor; summary.translatesAutoresizingMaskIntoConstraints = false
        card.addSubview(head); card.addSubview(summary)
        NSLayoutConstraint.activate([
            head.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 14),
            head.topAnchor.constraint(equalTo: card.topAnchor, constant: 14),
            summary.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            summary.topAnchor.constraint(equalTo: head.bottomAnchor, constant: 6),
        ])
        var prev = summary.bottomAnchor
        for (src, label) in [("dsh","DSH"),("zcode","ZCode"),("codex","Codex"),("claude-code","Claude Code"),
                             ("cursor","Cursor"),("opencode","OpenCode"),("antigravity","Antigravity"),("trae","TRAE"),("doubao-work","豆包工作 · Beta"),("terminal","Terminal")] {
            let st = b.statuses[src] ?? "未收到事件"
            let stShow = cb.isZh() ? st : (["工作中":"Working","等你确认":"Needs approval","空闲（已收到事件）":"Idle","未收到事件":"No events"][st] ?? st)
            let row = NSTextField(labelWithString: "●  \(label)   —   \(stShow)")
            row.font = .systemFont(ofSize: 12)
            row.textColor = st.contains("确认") ? .systemOrange : (st.contains("工作") ? .systemGreen : .secondaryLabelColor)
            row.translatesAutoresizingMaskIntoConstraints = false
            card.addSubview(row)
            NSLayoutConstraint.activate([
                row.leadingAnchor.constraint(equalTo: head.leadingAnchor, constant: 4),
                row.topAnchor.constraint(equalTo: prev, constant: 9),
            ])
            prev = row.bottomAnchor
        }
    }

    // ---------- 5. 个性设置 ----------
    private func renderSettings() {
        let mgr = cb.getManager()
        let pInfo = cb.getPrefsInfo()
        let bInfo = cb.getBridgeInfo()
        let card = makeCard()
        contentArea.addSubview(card)
        NSLayoutConstraint.activate([
            card.topAnchor.constraint(equalTo: contentArea.topAnchor),
            card.leadingAnchor.constraint(equalTo: contentArea.leadingAnchor),
            card.trailingAnchor.constraint(equalTo: contentArea.trailingAnchor),
            card.heightAnchor.constraint(equalToConstant: 310),
        ])
        let head = NSTextField(labelWithString: t("外观与基础偏好", "Appearance & Preferences"))
        head.font = .systemFont(ofSize: 14, weight: .bold); head.translatesAutoresizingMaskIntoConstraints = false
        card.addSubview(head)

        let themePopup = NSPopUpButton(frame: .zero, pullsDown: false)
        for (code, lzh, len) in [("system","跟随系统","System"),("light","浅色","Light"),("dark","深色","Dark")] {
            themePopup.addItem(withTitle: t(lzh, len))
            themePopup.lastItem?.representedObject = code
        }
        if let idx = ["system","light","dark"].firstIndex(of: mgr.state.preferences.panel_theme) { themePopup.selectItem(at: idx) }
        themePopup.target = self; themePopup.action = #selector(changeTheme(_:))
        let themeRow = NSStackView(views: [NSTextField(labelWithString: t("面板主题:", "Panel theme:")), themePopup])
        themeRow.spacing = 10; themeRow.translatesAutoresizingMaskIntoConstraints = false

        let langPopup = NSPopUpButton(frame: .zero, pullsDown: false)
        for (code, lbl) in [("system", t("跟随系统","System")), ("zh","简体中文"), ("en","English")] {
            langPopup.addItem(withTitle: lbl); langPopup.lastItem?.representedObject = code
        }
        if let idx = ["system","zh","en"].firstIndex(of: pInfo.uiLanguage) { langPopup.selectItem(at: idx) }
        langPopup.target = self; langPopup.action = #selector(changeLang(_:))
        let langRow = NSStackView(views: [NSTextField(labelWithString: t("界面语言:", "Language:")), langPopup])
        langRow.spacing = 10; langRow.translatesAutoresizingMaskIntoConstraints = false

        let chkAuto = NSButton(checkboxWithTitle: t("启用自动轮播动作", "Enable automatic animations"), target: self, action: #selector(toggleAuto))
        chkAuto.state = pInfo.autoplay ? .on : .off; chkAuto.translatesAutoresizingMaskIntoConstraints = false
        let chkPin = NSButton(checkboxWithTitle: t("固定在当前位置", "Pin in place"), target: self, action: #selector(togglePin))
        chkPin.state = pInfo.pinned ? .on : .off; chkPin.translatesAutoresizingMaskIntoConstraints = false
        let chkBridge = NSButton(checkboxWithTitle: t("启用编码助手宿主桥接", "Enable coding-agent host bridge"), target: self, action: #selector(toggleBridge))
        chkBridge.state = bInfo.enabled ? .on : .off; chkBridge.translatesAutoresizingMaskIntoConstraints = false
        let chkUpd = NSButton(checkboxWithTitle: t("启动时检查更新", "Check for updates on launch"), target: self, action: #selector(toggleUpd))
        chkUpd.state = pInfo.updateAuto ? .on : .off; chkUpd.translatesAutoresizingMaskIntoConstraints = false

        let dirLbl = NSTextField(labelWithString: t("数据目录：\(ComiHome.root().path)", "Data dir: \(ComiHome.root().path)"))
        dirLbl.font = .systemFont(ofSize: 11); dirLbl.textColor = .secondaryLabelColor
        dirLbl.translatesAutoresizingMaskIntoConstraints = false

        [themeRow, langRow, chkAuto, chkPin, chkBridge, chkUpd, dirLbl].forEach { card.addSubview($0) }
        NSLayoutConstraint.activate([
            head.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 14),
            head.topAnchor.constraint(equalTo: card.topAnchor, constant: 14),
            themeRow.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            themeRow.topAnchor.constraint(equalTo: head.bottomAnchor, constant: 14),
            langRow.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            langRow.topAnchor.constraint(equalTo: themeRow.bottomAnchor, constant: 10),
            chkAuto.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            chkAuto.topAnchor.constraint(equalTo: langRow.bottomAnchor, constant: 14),
            chkPin.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            chkPin.topAnchor.constraint(equalTo: chkAuto.bottomAnchor, constant: 8),
            chkBridge.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            chkBridge.topAnchor.constraint(equalTo: chkPin.bottomAnchor, constant: 8),
            chkUpd.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            chkUpd.topAnchor.constraint(equalTo: chkBridge.bottomAnchor, constant: 8),
            dirLbl.leadingAnchor.constraint(equalTo: head.leadingAnchor),
            dirLbl.topAnchor.constraint(equalTo: chkUpd.bottomAnchor, constant: 16),
        ])
    }

    @objc private func changeTheme(_ sender: NSPopUpButton) {
        if let code = sender.selectedItem?.representedObject as? String {
            cb.getManager().state.preferences.panel_theme = code
            cb.getManager().save()
            applyTheme()
            renderTab()
        }
    }
    @objc private func changeLang(_ sender: NSPopUpButton) {
        if let code = sender.selectedItem?.representedObject as? String {
            cb.onSetLanguage(code)
            applyTheme()
            renderTab()
        }
    }
    @objc private func toggleAuto() { cb.onToggleAutoplay() }
    @objc private func togglePin() { cb.onTogglePinned() }
    @objc private func toggleBridge() { cb.onToggleBridge() }
    @objc private func toggleUpd() { cb.onToggleUpdateCheck() }
}
