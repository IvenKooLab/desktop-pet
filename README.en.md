# Comi Pet

[简体中文](README.md) · English · [Changelog](CHANGELOG.md) · [Suggest a move](https://github.com/IvenKooLab/desktop-pet/issues/new?template=action.yml)

**Comi keeps an eye on coding tasks that need your approval. When you close your editor, she sticks around to play.**

[![Play with Comi as she unwraps a gift, wears a Santa hat, lights a tree and builds a snowman](docs/previews/christmas.gif)](https://ivenkoolab.github.io/desktop-pet/?lang=en#GIFT_BOX)

<p align="center">
  <strong><a href="https://ivenkoolab.github.io/desktop-pet/?lang=en#GIFT_BOX">Try in your browser</a> · <a href="https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/ComiPet-v2.4.0-macos-universal.zip">Download for macOS</a> · <a href="https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/ComiPet-v2.4.0-windows-x64.zip">Download for Windows</a></strong>
</p>

Toss Comi into the stars, [meet her black cat](https://ivenkoolab.github.io/desktop-pet/?lang=en#BLACK_CAT), [try a puzzle](https://ivenkoolab.github.io/desktop-pet/?lang=en#RUBIK) or [preview an approval request](https://ivenkoolab.github.io/desktop-pet/?lang=en#WAITING). Tap **Share** to send a link that plays the same move. The playground simulates task events. Real alerts require the desktop app.

## Bring Comi to your desktop

Unzip and launch. The standalone app needs no account, Python installation or model API.

| System | Getting started |
| --- | --- |
| macOS 13+, Apple Silicon or Intel | Open `ComiPet.app`. The app is ad-hoc signed and not notarized. If macOS blocks it, verify the source and check System Settings → Privacy & Security for opening options. |
| Windows x64 | Double-click `ComiPet.exe`. Drop Comi above a window and watch her land on its top edge. |

Direct downloads above are for [v2.4.0](docs/releases/v2.4.0.md) · [Checksums](https://github.com/IvenKooLab/desktop-pet/releases/download/v2.4.0/SHA256SUMS.txt) · [Latest release](https://github.com/IvenKooLab/desktop-pet/releases/latest)

Click to hop, double-click for a happy reaction, or flick and release to send her flying. Right-click → **Actions → Holidays** to pick a performance, or let her choose.

## My Comi · Companion panel

Right-click and open **My Comi · Companion panel**. Preview moves, save favorites, play them on the desktop or copy a link for moves available in the playground. Progress and favorites stay in your local `companion.json`.

- Choose a 25-minute, 50-minute or custom session under Focus & Health. Pause or stop it, set breaks and choose quiet hours.
- Track 20 achievements. Interactions, time together and completed focus sessions earn affection. All existing moves remain available.

These features are included in the v2.4.0 downloads. Update to try them.

## Let Comi watch a task

If DSH and ZCode are both busy, Comi prioritizes approval requests, then the most recent active session. Choose **Companion → Track Harness** to follow just one source. [Install an adapter](adapters/README.md)

### Try it from a terminal

Download and unpack the [source](https://github.com/IvenKooLab/desktop-pet/archive/refs/heads/main.zip). Start Comi with Host bridge enabled and tracking set to Automatic. Run this from the repository root with Python 3.8+. On Windows, replace both occurrences of `python3` with `python`.

```bash
python3 tools/comi_run.py --label "First hello" -- python3 -c "import time; time.sleep(6)"
```

Replace everything after `--` with your build or test command. Comi works alongside you, sighs with relief on success and flags failures. Output stays in the terminal. Only status and your optional label go to Comi. [Usage notes](docs/TERMINAL.md)

> The script ships with the source. The v2.4.0 downloads also let you select Terminal directly under Track Harness; the fix for concurrent notification labels is included in this release.

### Coding agents

![Comi following ZCode at work: the status bubble shows the source, task label and current step, with a "Following · ZCode" badge](docs/images/bridge-zcode-working.png)

### Choose a source

Right-click → **Companion → Track Harness**

- **Automatic · all connected sources:** receive events from every configured adapter, prioritizing approval requests and then the most recently active session.
- **One source:** show only that source’s status and notices, without interruptions from other agents.
- **Per-source state:** working, approval needed, idle, or no events received. Opening an agent app or selecting its name does not establish a connection; install its adapter first.

A badge identifies the source currently followed. In automatic mode, `+1` indicates another active source. A selected source without events is labeled accordingly, such as “Codex · No events”. One pet receives multiple sources, while the card displays one session at a time. Menu and label wording follows the app’s available language support.

### Integration availability

| Source | Connection | Current scope |
| :--- | :--- | :--- |
| [Google Antigravity](adapters/agent-hooks.md) | Hooks | Model activity, tools, tool errors and turn end |
| [TRAE CN](adapters/agent-hooks.md) | Hooks | Activity, tools, approval requests and turn end |
| [Doubao Work](adapters/agent-hooks.md) | Beta | Personal plugin installs, no live events observed on macOS client 2.38.20 |
| [ZCode](adapters/zcode/README.md) | Hooks | Work, tool activity, approvals and turn endings; optional task labels and reply summaries |
| [DSH / DeepSeek Harness](adapters/dsh/README.md) | Host plugin | Session and tool events, approvals and goal results; optional task labels |
| [Claude Code](adapters/claude-code/README.md) | Hooks | Adapter and event replay tests provided; validation in the actual client is still needed |
| [Cursor](adapters/cursor/README.md) | Hooks | Adapter and event replay tests provided; validation in the actual client is still needed |
| [OpenCode](adapters/opencode/README.md) | Server event stream | State adapter and mock server tests provided; validation in the actual client is still needed |
| [Codex](adapters/codex/README.md) | Separate App Server client | **Cannot currently follow your active Codex desktop session.** Verification covers a separate client’s handshake, thread listing and simulated events; this is not a ready-to-use desktop integration |

Install each adapter separately using the links above. See the [capability matrix](adapters/README.md) for details.

**About built-in pets:** The author also uses a custom pet with the Comi character design in the Codex desktop app. It runs separately from this standalone desktop application and is not included in its downloads. Its existence does not mean that the standalone Codex adapter can follow your active desktop session; the limitation above still applies.

### Local communication and optional text

Adapters send events through a local file inbox — no network, no extra model calls. State and tool names are sent by default. Task labels and reply summaries require a separate opt-in and are truncated; only when enabled is that text written to local event files and shown on your desktop. The pet does not approve permissions, send tasks or control the agent. Closing either side does not prevent the other from working normally.

See [docs/BRIDGE.md](docs/BRIDGE.md) for the protocol and developer notes.

### Talk to Comi

Right-click → **“Talk to Comi…”** and type a message; Comi answers with the model
configured in your DSH — a speech bubble, sometimes with a matching expression
animation, and the last 8 turns are remembered locally (delete
`~/.comi-pet/chat/memory.json` to reset). DSH must be running with its adapter
installed; when it is unreachable she says so instead of pretending to chat.
Your configured DSH model processes the chat, which may involve a remote provider.

## Two display modes

- **Desktop:** the native macOS / Windows pet runs independently of any coding agent.
- **Inside DSH:** install the [DSH adapter](adapters/dsh/README.md), then use the Comi entry in DSH to bring the pet into its interface, with dragging, action selection and status bubbles. The desktop app’s Display mode menu can also request the switch.

Both views coordinate to avoid showing two copies. The pet hides only after the DSH web page claims the display; if nothing claims it within about 6 seconds, the desktop pet stays and a hint appears, and if the DSH page closes or disconnects later, desktop display returns when the lease expires (about 60 seconds). Reload DSH when first enabling the frontend plugin. Embedded mode currently targets DSH only; other agents continue to drive the independent desktop pet through their adapters.

## A glimpse of her day

| Blink & look around | Wave, bounce & clapperboard | Wait, work & review |
| :---: | :---: | :---: |
| ![Idle and look around](docs/previews/idle-look.gif) | ![Interactive actions](docs/previews/reactions.gif) | ![Everyday actions](docs/previews/action-cycle.gif) |

### Little breaks

A stretch, a sleepy nod, then a few turns of a Rubik's cube. All three join automatic playback and can be selected from the right-click menu.

![Stretching, dozing and playing with a Rubik's cube](docs/previews/little-breaks.gif)

### Chinese festivals with Comi

Pick a festival to see six animated shorts. These GIFs are previews only and are not yet in the desktop menu.

<details open>
<summary><strong>Spring Festival</strong></summary>

| Lion dance | Lucky red envelope | Making dumplings |
| :---: | :---: | :---: |
| ![Lion dance](docs/previews/spring-festival.gif) | ![Lucky red envelope](docs/previews/spring-envelope.gif) | ![Making dumplings](docs/previews/spring-dumpling.gif) |

| Unrolling a blessing | Sparklers | New Year gong |
| :---: | :---: | :---: |
| ![Unrolling a blessing](docs/previews/spring-scroll.gif) | ![Sparklers](docs/previews/spring-sparkler.gif) | ![New Year gong](docs/previews/spring-gong.gif) |

</details>

<details>
<summary><strong>Dragon Boat Festival</strong></summary>

| Dragon boat drums | Paddling hard | Unwrapping zongzi |
| :---: | :---: | :---: |
| ![Dragon boat drums](docs/previews/dragon-boat.gif) | ![Paddling hard](docs/previews/boat-paddle.gif) | ![Unwrapping zongzi](docs/previews/boat-zongzi.gif) |

| Fragrant sachet | Balancing an egg | Five-color bracelet |
| :---: | :---: | :---: |
| ![Fragrant sachet](docs/previews/boat-pouch.gif) | ![Balancing an egg](docs/previews/boat-egg.gif) | ![Five-color bracelet](docs/previews/boat-thread.gif) |

</details>

<details>
<summary><strong>Mid-Autumn Festival</strong></summary>

| Sharing a mooncake | Rabbit lantern | Pounding sticky rice |
| :---: | :---: | :---: |
| ![Sharing a mooncake](docs/previews/mid-autumn.gif) | ![Rabbit lantern](docs/previews/moon-lantern.gif) | ![Pounding sticky rice](docs/previews/moon-pestle.gif) |

| Moon watching | Mooncake press | Moonlit nap |
| :---: | :---: | :---: |
| ![Moon watching](docs/previews/moon-telescope.gif) | ![Mooncake press](docs/previews/moon-bake.gif) | ![Moonlit nap](docs/previews/moon-cloud.gif) |

</details>

### Halloween

Collect candy in a pumpkin bucket, peek out from a ghost sheet, bow in a vampire cape, sweep with a witch hat, and play with a black cat and yarn. Five plush sprite performances, about 8–9 seconds each at the shared 75% playback speed.

![Five Halloween performances](docs/previews/halloween.gif)

Right-click → **Actions → Holidays** to play one, or let autoplay choose. macOS, Windows and the DSH overlay share the same timelines. After updating the DSH plugin, restart DSH and refresh its page.

## Interactions

| Input | Response |
| :--- | :--- |
| Click | Bounce; wake up when sleeping |
| Double-click | Happy reaction |
| Drag | Move the pet; release to fall naturally |
| Fling | Parabolic flight with screen-edge and ground bounces |
| Right-click | Talk to Comi, pick actions, toggle autoplay, system notifications, choose a tracked source, sleep or quit |
| Control + click (Mac) | Open the menu |
| Pin in place (Mac) | Stop roaming while in-place actions continue |

The right-click menu also switches the interface language (system default / 简体中文 / English, applied immediately and remembered) and opens the GitHub repository.

Manual sleep lasts until you click to wake her. Mac roaming follows the desktop floor; walking on application window tops and random dialogue bubbles currently require Windows. Mac supports coding-agent status bubbles. Linux is not supported yet.

## More ways to play

- Choose when to receive notifications or pause autoplay under **Companion**. Comi alternates between work and thought. After 30 seconds waiting for approval, she gets impatient. The low budget move is a manual performance only.
- Use the [local control API](docs/API.md) to show a message, play a move or read Comi’s state without opening a network port.
- Comi remembers her position locally. Turn off the GitHub release check at startup in **About & updates**.

Comi began as the icon for [comfy-agent](https://github.com/IvenKooLab/comfy-agent), which gave her the “Com” in her name. She was called Iven in 1.x and became Comi in 2.0. [Migration notes](docs/releases/v2.0.0.md)

## Build a packaged release

**Run from source** (for the latest actions):

```bash
# macOS: double-click start-mac.command, or
zsh tools/build_macos.sh   # first build needs Apple's command-line tools (xcode-select --install)
open build/ComiPet.app

# Windows: Python 3.8+ (tkinter included)
python pet.py
```

The archives published on the releases page:

```bash
# Windows: install PyInstaller first
pip install pyinstaller
tools\build_exe.bat

# macOS
zsh tools/build_macos.sh
```

No third-party Python packages are needed at runtime. See the [maintenance guide](docs/COMI_V2_MIGRATION.md) for asset export, preview generation and validation.

## First launch

On first launch, she shows a hint when visible and no harness notice is taking priority: **click to hop, drag to move, flick to throw, right-click for the menu**. It also appears when starting pinned in place, and waits while she is hidden or busy. It appears once; see the interaction table above if you want it again.

## Contributing

Issues and pull requests are welcome — **read [CONTRIBUTING.md](CONTRIBUTING.md) first**: it lists the tests to run and the three hard rules (the character stays as approved, the runtime stays dependency-free, nothing is uploaded). To add a brand-new animation, see the [asset recipe](docs/ASSET_RECIPE.md).

## Credits

Thanks to [dsh-pet](https://github.com/PC2005-cloud/dsh-pet) for animation-chain and everyday-action inspiration.

## License

[MIT](LICENSE) · AI-generated Comi character artwork belongs to IvenKooLab.
