# Comi Pet · 可米桌宠

简体中文 · [English](README.en.md) · [版本记录](CHANGELOG.md) · [给可米许个动作](https://github.com/IvenKooLab/desktop-pet/issues/new?template=action.yml)

**写代码时，可米帮你留意哪个任务在等你确认。合上编辑器，她还会在桌边陪你玩。**

[![点击试玩。可米拆礼物、戴圣诞帽、点亮小树、堆雪人](docs/previews/christmas.gif)](https://ivenkoolab.github.io/desktop-pet/?lang=zh#GIFT_BOX)

<p align="center">
  <strong><a href="https://ivenkoolab.github.io/desktop-pet/?lang=zh#GIFT_BOX">免安装试玩</a>　·　<a href="https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/ComiPet-v2.4.0-macos-universal.zip">下载 macOS 版</a>　·　<a href="https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/ComiPet-v2.4.0-windows-x64.zip">下载 Windows 版</a></strong>
</p>

试着把可米甩向星空，或者点播[逗黑猫](https://ivenkoolab.github.io/desktop-pet/?lang=zh#BLACK_CAT)、[玩魔方](https://ivenkoolab.github.io/desktop-pet/?lang=zh#RUBIK)、[等你确认](https://ivenkoolab.github.io/desktop-pet/?lang=zh#WAITING)。喜欢哪一段就点「分享动作」，朋友打开链接就能看到。网页只演示动作和模拟状态，接收真实任务需要桌面版。

## 把可米带回桌面

解压后直接运行。独立桌宠无需账号、Python 或模型 API。

| 系统 | 打开方式 |
| --- | --- |
| macOS 13+，Apple Silicon 或 Intel | 打开 `ComiPet.app`。应用为临时签名，未经公证。若遇到系统拦截，请核对来源，再到「系统设置 → 隐私与安全性」查看打开选项。 |
| Windows x64 | 双击 `ComiPet.exe`。试着把她拖到一个窗口上方，她会落在窗口顶边。 |

上方直链是 [v2.4.0](docs/releases/v2.4.0.md) · [校验值](https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/SHA256SUMS.txt) · [查看最新发布](https://github.com/IvenKooLab/desktop-pet/releases/latest)

单击跳一下，双击逗她开心，拖动后快速松手可以甩出去。**右键 → 动作 → 节日** 可以拆礼物、堆雪人，也可以让她自己轮播。

## 我的可米 · 陪伴面板

右键打开 **我的可米 → 管理面板**。在「动作图鉴」预览、收藏和点播动作，支持网页试玩的动作还可以复制链接。收藏和成长记录保存在本机的 `companion.json` 中。

- 在「专注陪伴」选择 25 分钟、50 分钟或自定义时长，可暂停、结束、设置休息和免打扰时间。
- 在「成就收藏」查看 20 项成就的进度。互动、陪伴和完成专注可以增加好感度，已有动作无需解锁。

这些功能已包含在 v2.4.0 下载包中，更新后即可使用。

## 让她帮你看任务

同时开着 DSH 和 ZCode 时，可米优先提示需要确认的会话，再显示最近活跃的任务。想只看一个来源，右键打开 **陪伴 → 跟踪 Harness**。[选择并安装适配器](adapters/README.md)

### 只用终端也能试

下载[源码](https://github.com/IvenKooLab/desktop-pet/archive/refs/heads/main.zip)并解压，启动桌宠，保持「宿主桥接」开启和「自动」跟踪。在源码根目录用 Python 3.8+ 运行下面的例子。Windows 可将两处 `python3` 换成 `python`。

```bash
python3 tools/comi_run.py --label "第一次见面" -- python3 -c "import time; time.sleep(6)"
```

把 `--` 后面的示例换成自己的测试或构建命令。可米会在运行时显示工作状态，成功时松口气，失败时提醒你。命令输出仍在终端，只把状态和你选填的标签交给桌宠。[使用细节](docs/TERMINAL.md)

> 终端脚本随源码提供；v2.4.0 下载版也可在「跟踪 Harness」中单独选择 Terminal。并发提醒来源的修正已包含在本版。

### 编码助手联动

![跟随 ZCode 工作中的 Comi：状态气泡显示来源、任务标签与当前步骤，右下角是"跟随 · ZCode"徽章](docs/images/bridge-zcode-working.png)

### 选择跟踪来源

右键 → **陪伴 → 跟踪 Harness**

- **自动 · 全部已接入**：接收所有已配置来源的事件，优先显示等待确认的会话，其次最近活跃的会话。
- **指定一个来源**：只显示该来源的状态与提醒，其他助手不会抢占显示。
- **查看各来源状态**：工作中、等你确认、空闲或未收到事件。打开助手应用、或在菜单中选择它，都不代表已经接通；需要先安装对应适配器。

跟随徽章显示当前跟随的助手；自动模式下的 `+1` 表示还有一个活跃来源。指定来源尚无事件时，显示"Codex · 未收到事件"等提示。一个桌宠同时接收多个来源，状态卡一次展示一个会话。

### 哪些助手可以接入

| 来源 | 接入方式 | 当前范围 |
| :--- | :--- | :--- |
| [Google Antigravity](adapters/agent-hooks.md) | Hooks | 工作、工具活动与报错、本轮结束 |
| [TRAE CN](adapters/agent-hooks.md) | Hooks | 工作、工具活动、等待确认、本轮结束 |
| [豆包工作](adapters/agent-hooks.md) | Beta | 个人插件可安装，macOS 2.38.20 实测未收到自动事件 |
| [ZCode](adapters/zcode/README.md) | Hooks | 工作、工具活动、等待确认与本轮结束；可选任务标签与回复摘要 |
| [DSH / DeepSeek Harness](adapters/dsh/README.md) | 宿主插件 | 会话和工具事件、等待确认、目标结果；可选任务标签 |
| [Claude Code](adapters/claude-code/README.md) | Hooks | 已提供适配器及事件重放测试，仍需在实际客户端验证 |
| [Cursor](adapters/cursor/README.md) | Hooks | 已提供适配器及事件重放测试，仍需在实际客户端验证 |
| [OpenCode](adapters/opencode/README.md) | Server 事件流 | 已提供状态适配器及模拟服务测试，仍需在实际客户端验证 |
| [Codex](adapters/codex/README.md) | 独立 App Server 客户端 | **当前无法跟随你正在使用的 Codex 桌面会话**。仅完成独立客户端握手、线程列表读取与模拟事件验证；不是开箱即用的桌面接入 |

各适配器需要单独安装，详见表中的链接与[能力矩阵](adapters/README.md)。

**关于内置宠物：**作者也在 Codex 桌面应用的宠物设置中使用 Comi 形象的自定义宠物。它与本仓库的独立桌宠是不同的运行方式；本仓库的下载包不包含内置宠物。内置宠物的存在并不表示独立桌宠的 Codex 适配器已经能跟随当前桌面会话；该适配器的限制仍如上表所述。

### 本地通信与内容开关

适配器通过本机文件收件箱向桌宠发送事件，全程无网络、无需额外模型调用。默认只发送状态和工具名称；任务标签与回复摘要需单独开启，并会截断——开启后这些文本才会写入本地事件文件、显示在桌面上。桌宠不自动批准权限、不发送任务，也不接管助手；关闭任意一端，另一端照常工作。

协议与开发说明见 [docs/BRIDGE.md](docs/BRIDGE.md)。

### 和 Comi 说话

右键菜单 → **"和 Comi 说话…"**，输入一句话，Comi 会用你 DSH 里配置的模型
生成回复：气泡显示，偶尔搭配一个表情动作，本地保留最近 8 轮记忆
（清空即删 `~/.comi-pet/chat/memory.json`）。需要 DSH 在线且装好适配器；
没接通时她会如实告诉你，而不是假装聊天。聊天内容由 DSH 配置的模型处理。使用云端模型时，请留意其数据处理方式。

## 两种显示模式

- **独立桌面**：macOS 原生窗口 / Windows 桌宠，脱离编码助手也能运行。
- **DSH 界面内**：安装 [DSH 适配器](adapters/dsh/README.md) 后，在 DSH 的 Comi 入口将角色移入界面；支持拖拽、动作点播和状态气泡。独立桌宠的"显示模式"菜单也可发起切换。

切换会协调两端显示，避免同时出现两个 Comi。只有 DSH 网页确认接手显示后桌宠才会隐藏；无人接手约 6 秒自动退回桌面并提示，DSH 页面关闭或失联后会在租约到期时（约 60 秒）恢复桌面显示。首次启用前端插件需要重新加载 DSH；此模式目前只适用于 DSH，其他 Harness 仍通过适配器联动独立桌宠。

## 看看她的日常

| 眨眼与四处看看 | 挥手、弹跳、打板 | 等待、工作、检查 |
| :---: | :---: | :---: |
| ![眨眼与观察](docs/previews/idle-look.gif) | ![互动动作](docs/previews/reactions.gif) | ![日常动作](docs/previews/action-cycle.gif) |

### 摸鱼时间

伸个懒腰、眯一会儿，再认真转几下魔方。三种小动作也会出现在自动轮播中，右键菜单可以单独点播。

![伸懒腰、打瞌睡和玩魔方](docs/previews/little-breaks.gif)

### 和可米一起过节

展开每个节日，看看可米的六段小表演。以下 GIF 仅供预览，暂未加入桌宠动作菜单。

<details open>
<summary><strong>春节</strong></summary>

| 醒狮拜年 | 送红包 | 包饺子 |
| :---: | :---: | :---: |
| ![醒狮拜年](docs/previews/spring-festival.gif) | ![送红包](docs/previews/spring-envelope.gif) | ![包饺子](docs/previews/spring-dumpling.gif) |

| 送福到家 | 仙女棒 | 敲锣迎春 |
| :---: | :---: | :---: |
| ![送福到家](docs/previews/spring-scroll.gif) | ![仙女棒](docs/previews/spring-sparkler.gif) | ![敲锣迎春](docs/previews/spring-gong.gif) |

</details>

<details>
<summary><strong>端午</strong></summary>

| 龙舟擂鼓 | 奋力划桨 | 拆粽子 |
| :---: | :---: | :---: |
| ![龙舟擂鼓](docs/previews/dragon-boat.gif) | ![奋力划桨](docs/previews/boat-paddle.gif) | ![拆粽子](docs/previews/boat-zongzi.gif) |

| 闻香囊 | 立蛋挑战 | 系五彩绳 |
| :---: | :---: | :---: |
| ![闻香囊](docs/previews/boat-pouch.gif) | ![立蛋挑战](docs/previews/boat-egg.gif) | ![系五彩绳](docs/previews/boat-thread.gif) |

</details>

<details>
<summary><strong>中秋</strong></summary>

| 和玉兔分月饼 | 提兔灯 | 玉兔捣糍粑 |
| :---: | :---: | :---: |
| ![和玉兔分月饼](docs/previews/mid-autumn.gif) | ![提兔灯](docs/previews/moon-lantern.gif) | ![玉兔捣糍粑](docs/previews/moon-pestle.gif) |

| 望远镜赏月 | 压月饼 | 抱月入眠 |
| :---: | :---: | :---: |
| ![望远镜赏月](docs/previews/moon-telescope.gif) | ![压月饼](docs/previews/moon-bake.gif) | ![抱月入眠](docs/previews/moon-cloud.gif) |

</details>

### 万圣节

拿南瓜桶收糖、盖上幽灵布探头、披风鞠躬、戴帽挥扫帚、逗黑猫玩毛线。五组绒质动作各约 8–9 秒，保留 75% 播放速度。

![五组万圣节动作](docs/previews/halloween.gif)

右键 → **动作 → 节日**，可分别点播；也会加入自动轮播。Mac、Windows、DSH 界面内使用同一套时间轴。DSH 用户更新插件后需重启 DSH 并刷新页面。

## 怎么互动

| 操作 | 效果 |
| :--- | :--- |
| 单击 | 弹跳；睡觉时唤醒 |
| 双击 | 开心反应 |
| 按住拖动 | 移动桌宠，松手后自然下落 |
| 按住甩出 | 抛物线飞行，屏幕边缘反弹、落地弹跳 |
| 右键 | 和 Comi 说话、点播动作、切换自动轮播、系统通知、选择跟踪来源、睡觉、退出 |
| Control + 点击（Mac） | 打开菜单 |
| 固定在当前位置（Mac） | 停止漫游，保留原地动画 |

右键菜单里还可以切换界面语言（跟随系统 / 简体中文 / English，立即生效并记住选择）、打开 GitHub 仓库。

手动选择睡觉后会保持睡眠，点击即可唤醒。Mac 沿桌面底边漫游；其他应用窗口顶边行走和随机台词气泡目前仅 Windows 支持；Mac 支持编码助手状态气泡。Linux 暂未支持。

## 更多玩法

- 在 **陪伴** 里选择系统通知的时机，或暂停自动轮播。工作中会交替打板和思考，等你确认超过 30 秒会有点不耐烦。「额度不足」只供手动表演。
- 用[本机控制接口](docs/API.md)让可米说话、表演或报告状态，无需监听端口。
- 启动时会检查 GitHub 最新版本。可在 **关于与更新** 中关闭。上次位置会保存在本机。

可米的原型是 [comfy-agent](https://github.com/IvenKooLab/comfy-agent) 的图标，名字里的 Com 就来自那里。1.x 时她叫 Iven，2.0 起改名 Comi。[旧版升级说明](docs/releases/v2.0.0.md)

## 从源码构建

**从源码运行**（体验最新动作）：

```bash
# macOS：双击 start-mac.command，或
zsh tools/build_macos.sh   # 首次构建需要 Apple 命令行工具（xcode-select --install）
open build/ComiPet.app

# Windows：Python 3.8+（自带 tkinter）
python pet.py
```

打包发布版（对应 release 里的安装包）：

```bash
# Windows：先安装 PyInstaller
pip install pyinstaller
tools\build_exe.bat

# macOS
zsh tools/build_macos.sh
```

运行时无需第三方 Python 包。开发/构建期依赖（素材导出与质检）单独放在 `requirements-dev.txt`：

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python3 -m unittest discover -s tests     # 装完后 7 项构建期测试不再跳过
```

素材导出、GIF 生成和验证方法见[维护说明](docs/COMI_V2_MIGRATION.md)。

## 第一次启动

首次启动时，她会在可见且没有宿主提醒占用时弹出玩法提示：**单击跳一下、拖我走、甩出去会飞、右键有菜单**。固定位置启动也会显示，隐藏或忙碌时会延后。这条提示只出现一次；之后可以查看[互动表](#怎么互动)。

## 参与贡献

欢迎提 issue 和 PR——**改代码前请先看 [CONTRIBUTING.md](CONTRIBUTING.md)** 里的自测清单和三条硬约束（角色不改、运行时零依赖、不做网络上传）。想给 Comi 加新动作，见[素材配方](docs/ASSET_RECIPE.md)。

## 致谢

感谢 [dsh-pet](https://github.com/PC2005-cloud/dsh-pet) 提供的动作编排和日常小动作灵感。

## License

[MIT](LICENSE) · Comi 角色素材由 AI 生成，归 IvenKooLab 所有。
