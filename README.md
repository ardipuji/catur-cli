<div align="center">

# ♟️ CATUR CLI

**Terminal chess with style-driven bots, six-digit online duels, and a fully local pure-Python review and Machine Learning engine—no external engine or account required.**

[![PyPI](https://img.shields.io/pypi/v/catur-cli?color=2e8b57&label=PyPI)](https://pypi.org/project/catur-cli/)
[![Python](https://img.shields.io/pypi/pyversions/catur-cli?color=3776ab)](https://pypi.org/project/catur-cli/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/ardipuji/catur-cli/blob/main/LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Termux-4b5563)](#-installation)

</div>

---

### 📸 Preview

<div align="center">

**Home menu** — choose a game mode, theme, and piece icons.

[![Catur CLI home menu](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/menu.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/menu.png)

**Bot mode** — board, move history, and game status.

[![Catur CLI bot mode](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/gameplay.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/gameplay.png)

**Review summary** — evaluation graph, accuracy, and move-classification icons.

[![Catur CLI review summary](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/review-summary.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/review-summary.png)

**Move review** — move labels, evaluation bar, accuracy, and move ideas.

[![Catur CLI move review](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/review-brilliant.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/review-brilliant.png)

</div>

> 🖼️ Screenshots are rendered from the actual TUI. The **Brilliant** label in the review example uses the Opera Game position for illustration.

---

### ✨ Key Features

| | Feature | Description |
| :-: | --- | --- |
| 🤖 | **3 bot levels** | Easy/Casual, Medium/Classic, Hard/Tactical — with separate opening books for White and Black. |
| ♟️ | **Complete chess rules** | Castling, en passant, promotion, check, checkmate, and stalemate. |
| 🌐 | **Online 1 vs 1** | Six-digit rooms via Firebase, host plays White, guest plays Black, 3/5/10-minute clocks. |
| 🔍 | **Game review** | Brilliant, Great, Best, Excellent, Good, Book, Inaccuracy, Mistake, and Blunder labels with colored icons; evaluation bar, accuracy, move ideas, and suggestion arrows. |
| 🧠 | **Machine Learning** | Learns from bot and online games in pure Python — no NumPy or scikit-learn. |
| ⚡ | **Headless training** | `--train` runs bot-vs-bot games to enrich the training data. |
| 🎨 | **Responsive TUI** | Adapts to terminal size, includes a mini mode for narrow screens, and supports mouse and touchscreens. |
| 🌐 | **Bilingual UI** | English (default) and Bahasa Indonesia, switchable from the bottom-right menu next to `?` or with `L`. |
| 🔄 | **Automatic updates** | Update/Cancel/Restart popup when a new release is available on PyPI. |

---

### 🚀 Installation

```bash
python -m pip install --upgrade pip
pip install catur-cli
```

To upgrade an existing installation and bypass a stale pip cache:

```bash
python -m pip install --upgrade --no-cache-dir catur-cli
```

The `catur` command is available as an alias for `catur-cli`.

#### 📱 Android / Termux

```bash
pkg update && pkg upgrade
pkg install python
pip install --upgrade pip
pip install catur-cli
```

> 💡 If the board is clipped, reduce the terminal font size to at least **36 columns** wide. The app automatically switches to mini mode.

---

### 🎮 Running

```bash
catur-cli
```

The main menu contains bot mode, create online room, join room, theme/icon settings, and exit.

- **Desktop** — click a menu item to select it, then press `Enter` or click **Start**.
- **Touchscreen** — a single tap continues directly to the selected mode.
- **Language** — use the language button at the bottom-right next to `?` (or press `L`) to switch between English (default) and Bahasa Indonesia. The choice is saved automatically.

---

### 🤖 Bot Mode

Choose a difficulty level and then a piece color: White, Black, or random. If you choose Black, the bot moves first and the board is automatically flipped. The bot uses an opening book for each level and color, then selects the best move with weighted scoring and tactical plans such as attacking the king, pressuring pieces, controlling the center, or simplifying the position.

---

### 🌐 Online Mode

No database configuration is needed—just connect to the internet.

1. The host creates a room and shares the six-digit code.
2. The guest enters that code.
3. The host plays White; the guest plays Black.
4. Moves sync automatically while both devices are online.

> Undo and rematch are disabled in online mode. Leaving during a game counts as a resignation.

---

### 🔍 Game Review

After a game ends, press `R` or click **Review**. The app rates every move and shows:

- an evaluation bar and accuracy for both players;
- the quality of each move, along with ideas and suggestions for the best move;
- a summary of blunders, mistakes, and inaccuracies;
- green arrows for the best move on suboptimal moves (Inaccuracy, Mistake, Blunder).

Review runs entirely on the built-in Python engine without external programs. The time budget adapts to game length so it stays lightweight on slower devices.

---

### ⚡ Bot vs Bot Training

```bash
catur-cli --train 5 --level 1 --max-ply 40
catur-cli --train 120 --level mix --max-ply 120 --epoch 2 --seed 42
catur-cli --train 200 --level 2 --max-ply 120 --sync
```

| Option | Description |
| --- | --- |
| `count` | Number of games (default `20`) |
| `--level` | `1`, `2`, `3`, `mix`, or `1,2` |
| `--max-ply` | Maximum half-moves per game (default `200`) |
| `--epoch` | SGD epochs per game (default `2`) |
| `--seed` | Random seed for reproducible results |
| `--sync` | Upload training data and model to Firebase after training |

Stop with `Ctrl+C`; models from completed games are still saved.

---

### 🎛️ Controls

| Action | Keyboard | Mouse / touch |
| --- | --- | --- |
| Select menu item | Arrow keys, then `Enter` | Click to select, `Enter` / **Start** |
| Select piece / move | `Enter` / `Space` | Click a square |
| Cancel selection | `Esc` | Click the same piece |
| Undo / redo (local) | `U` / `R` | **Undo** / **Redo** buttons |
| Review after game ends | `R` | **Review** button |
| Play again | `N` | **Play again** button |
| Theme / icons | `T` / `I` | **Theme** / **Icons** buttons |
| Language (English / Indonesian) | `L` | Language button next to `?` |
| Shortcuts / menu / quit | `?` / `M` / `Q` | Corresponding buttons |

**Inside review:** arrow keys or `A`/`D` step through moves, `HOME`/`END` or `R`/`E` jump to the start/end, `T`/`I` switch themes/icons, and `M`/`Q`/`Esc` exits.

---

### 🔄 Automatic Updates

When entering the main menu, the app checks PyPI for the latest `catur-cli` release.

- **Update** — downloads and installs the new version with a progress bar, then **Restart** relaunches the app.
- **Cancel** — closes the popup and does not offer that version again.

The updater runs pip with `--no-cache-dir` and verifies the installed version after updating. If a manual upgrade still reports an older version, bypass the pip cache with:

```bash
python -m pip install --upgrade --no-cache-dir catur-cli
```

Disable automatic checks with `CATUR_CLI_NO_UPDATE=1`.

---

### 🔐 Data & Privacy

Local data is stored in `~/.catur-cli` (can be moved with `CATUR_CLI_HOME`): player name, language preference, skipped versions, ML model, and training history.

- Update checks only request release metadata from PyPI.
- When online, room data and player names are sent to Firebase.
- Online mode uses anonymous Firebase authentication. The Firebase UID is the player identity.
- The Firebase API key is a public project identifier, not an authentication secret. The default project API key is embedded in obfuscated form in the package so all users and rebuilds from source still connect to the same Firebase project without triggering GitHub secret scanners. For testing, the value can be overridden with `CATUR_FIREBASE_API_KEY`.
- Access tokens are stored via the system keyring when available, or in a local file with restricted permissions.
- Uploaded training data is anonymous: game ID, timestamp, mode, level, result, UCI moves, and opening information.

| Environment Variable | Purpose |
| --- | --- |
| `CATUR_NAMA` | Initial player name |
| `CATUR_CLI_HOME` | Local data folder location |
| `CATUR_FIREBASE_API_KEY` | Overrides the default public Firebase API key (optional, for testing) |
| `CATUR_CLI_NO_UPDATE=1` | Disables automatic update checks |
| `CATUR_CLI_TOUCH=1` | Forces touch mode |

---

### 🛠️ Tech Stack

- **Python 3.9+** — terminal TUI without GUI dependencies.
- **Firebase Realtime Database** — syncs online rooms and training data.
- **requests** — HTTP communication with Firebase and PyPI.
- **Pure Python** — chess engine, review, and Machine Learning are written without external numerical libraries.

---

### 📝 Changelog

See [CHANGELOG.md](https://github.com/ardipuji/catur-cli/blob/main/CHANGELOG.md) for the full list of changes.

**v2.4.21** — Added a bilingual UI (English default, Indonesian option) and hardened updates against stale pip caches.

**v2.4.20** — Fixed README screenshot rendering on GitHub/PyPI, cleaned up optional imports, and obfuscated the public Firebase API key in the source.

---

### 📄 License

[MIT License](https://github.com/ardipuji/catur-cli/blob/main/LICENSE) © 2026 ARDI

---

<div align="center">

**Have fun playing!** ♟️

</div>
