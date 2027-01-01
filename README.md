<div align="center">

# ♟️ CATUR CLI

**Play chess in your terminal against style-driven Elo bots, a personal coach, or a friend online—with built-in game review and no external chess engine required.**

[![PyPI](https://img.shields.io/pypi/v/catur-cli?color=2e8b57&label=PyPI)](https://pypi.org/project/catur-cli/)
[![Python](https://img.shields.io/pypi/pyversions/catur-cli?color=3776ab)](https://pypi.org/project/catur-cli/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/ardipuji/catur-cli/blob/main/LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Termux-4b5563)](#-installation)

</div>

---

### 📸 Preview

<div align="center">

**Home menu**

[![Catur CLI home menu](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/menu.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/menu.png)

**Bot mode**

[![Catur CLI bot mode](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/gameplay.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/gameplay.png)

**Review summary**

[![Catur CLI review summary](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/review-summary.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/review-summary.png)

**Move review**

[![Catur CLI move review](https://raw.githubusercontent.com/ardipuji/catur-cli/main/docs/screenshots/review-brilliant.png)](https://github.com/ardipuji/catur-cli/blob/main/docs/screenshots/review-brilliant.png)

</div>

---

### ✨ Features

- **Bot gallery** — choose from 12 named bots with different styles and Elo ratings. Stronger bots play tougher chess.
- **Coach mode** — pick Easy, Balanced, or Challenging. The coach plays with you, comments on your moves automatically, and gives advice when you press `C`.
- **Online 1 vs 1** — create or join a room with a six-digit code. Host plays White, guest plays Black, with 3, 5, or 10-minute time controls.
- **Complete chess rules** — castling, en passant, promotion, check, checkmate, and stalemate.
- **Game review** — move classifications from Brilliant to Blunder, accuracy, evaluation bar, move ideas, and best-move arrows.
- **Responsive terminal UI** — adapts to your terminal size, including a compact layout for narrow screens, with mouse and touchscreen support.
- **Bilingual interface** — English and Bahasa Indonesia.
- **Automatic updates** — optional update prompt when a new release is available on PyPI.

---

### 🚀 Installation

```bash
pip install catur-cli
```

To upgrade an existing installation:

```bash
pip install --upgrade --no-cache-dir catur-cli
```

The `catur` command is available as an alias for `catur-cli`.

#### 📱 Android / Termux

```bash
pkg update && pkg upgrade
pkg install python
pip install --upgrade pip
pip install catur-cli
```

> If the board is clipped, reduce the terminal font size. The app switches to a compact layout automatically.

---

### 🎮 Running

```bash
catur-cli
```

The main menu has three modes—**Play Bot**, **Online 1v1**, and **Play with Coach**—plus a **Theme** button and **Quit**.

- **Desktop** — select an item with the arrow keys, then press `Enter` or click **Start**. The button changes to **Quit** when Quit is selected.
- **Touchscreen** — tap an item to open it directly.
- **Language** — click the language button next to `?` or press `L` to switch between English and Bahasa Indonesia.
- **Theme** — use the **Theme** button / bottom bar or press `T` on the main menu.

---

### ♟️ Game Modes

**Play Bot** — pick a bot from the gallery, then choose White, Black, or random. If you choose Black, the bot moves first and the board is flipped.

**Play with Coach** — choose a difficulty and color. The coach's comments appear in a readable strip below the board, and pressing `C` or clicking **COACH** asks for its opinion and a suggested move.

**Online 1 vs 1** — create a room and share the six-digit code, or join a friend's room. Moves sync automatically. Undo and rematch are disabled online; leaving during a game counts as a resignation.

---

### 🔍 Game Review

When a game ends, press `R` or click **Review** to see move ratings, accuracy for both players, key mistakes, move ideas, and best-move arrows. Review runs locally using the built-in engine.

---

### 🎛️ Controls

| Action | Keyboard | Mouse / touch |
| --- | --- | --- |
| Select menu item | Arrow keys, then `Enter` | Click, then **Start** / `Enter` |
| Select piece / move | `Enter` / `Space` | Click a square |
| Cancel selection | `Esc` | Click the same piece |
| Undo / redo (local) | `U` / `R` | **Undo** / **Redo** buttons |
| Review after game | `R` | **Review** button |
| Play again | `N` | **Play again** button |
| Ask the coach | `C` | **COACH** button |
| Theme (main menu) | `T` | **Theme** button / bottom bar |
| Language | `L` | Language button next to `?` |
| Shortcuts / menu / quit | `?` / `M` / `Q` | Corresponding buttons |
| Scroll bot gallery | Arrow keys / `W` `S` | Mouse wheel / scrollbar |

**Inside review:** `←`/`→` or `A`/`D` step through moves, `Home`/`End` or `R`/`E` jump to the start/end, and `M`/`Q`/`Esc` exits.

---

### 🔐 Data & Privacy

- Local data is stored in `~/.catur-cli` (change with `CATUR_CLI_HOME`).
- Online rooms and player names are stored in Firebase; no account is required.
- Update checks only fetch release information from PyPI.
- Disable update checks with `CATUR_CLI_NO_UPDATE=1`.

---

### 📝 Changelog

See [CHANGELOG.md](https://github.com/ardipuji/catur-cli/blob/main/CHANGELOG.md) for full release history.

**v2.5.0** — Added the three-mode main menu, Elo-rated bot gallery, Online 1v1 lobby, and Coach mode with move commentary and advice.

---

### 📄 License

[MIT License](https://github.com/ardipuji/catur-cli/blob/main/LICENSE) © 2026 ARDI

---

<div align="center">

**Have fun playing!** ♟️

</div>
