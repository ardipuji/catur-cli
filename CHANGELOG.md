# Changelog

All notable changes to this project are documented in this file.

## [2.5.0] - 2027-01-01

### Features

- Redesigned the main menu into three game modes in order: Play Bot, Online 1v1, and Play with Coach, with all labels available in English and Indonesian.
- Added a bot selection gallery with named bots and Elo ratings; bot strength and playing style scale with Elo. The gallery supports keyboard and mouse-wheel scrolling and shows a scrollbar when not all bots fit.
- Added an Online 1v1 lobby choice for creating or joining a room before the existing online flow.
- Added Coach mode with Easy / Balanced / Challenging (Mudah / Setara / Menantang) difficulty, automatic move commentary, and an on-demand `[C]` / Coach button for the coach's opinion and suggestions. Coach feedback appears in a full-width readable strip across layouts.
- Simplified the interface: the redundant THEME menu row and in-game/review theme buttons were removed (theme stays on the main menu via button or `T`), and game buttons/panels were tidied.
- The main menu action button changes from Start to Quit when Quit is selected, and quitting via the Quit option, the `Q` shortcut, or the bottom-bar Quit button asks for confirmation first.

## [2.4.21] - 2026-12-30

### Features

- Added a bilingual UI setting with English as the default and Indonesian as an option. The language can be changed from the bottom-right menu next to `?`, with the `L` shortcut, or through the language button on narrow layouts. The choice is saved in `~/.catur-cli/config.json`.
- Translated user-facing screens, gameplay messages, online room flows, game review, CLI help/status output, and update popups for both languages.

### Fixes

- Fixed the in-app updater getting stuck on an older version because of a stale pip HTTP cache. The updater now installs with `--no-cache-dir` and verifies the installed version after pip finishes.
- Improved Firebase Rules/access-denied error detection so cloud sync reports the correct message in both languages.

## [2.4.20] - 2026-12-30

### Fixes

- README screenshot images now use absolute URLs to the `main` branch so they render on both GitHub and PyPI.
- Optional `keyring` and `requests` imports were cleaned up to avoid editor warnings.
- Translated the README and changelog to English.
- Reworked the README tagline and package description to emphasize the project's own strengths instead of comparing it with other platforms.

### Security

- The default public Firebase API key is obfuscated inside the package and is no longer stored in the local configuration file or a dedicated build mechanism. The value can be overridden with the `CATUR_FIREBASE_API_KEY` environment variable for testing.

## [2.4.19] - 2026-12-25

### Fixes & Security

- Joining an online room now uses an atomic multi-path PATCH without reading the room contents first. Guests can no longer see the board before joining, and concurrent joins by two guests are rejected by the Rules.
- Realtime Database Security Rules were tightened:
  - Player identity and name cannot be changed after the room is created.
  - Only the player whose turn it is may send moves.
  - Guests may only write the permitted join fields; the board state, history, and White's identity cannot be manipulated when joining.
  - The opponent's clock cannot be modified, and the moving player's remaining time cannot be increased.
  - `waktu/jalan_sejak` must be close to server time on join/move, and timeout claims must wait until the turn time has actually expired.
  - The winner on resignation/timeout and changes after the game ends are validated.
- `menyerah_online()` syncs the latest room data first so it still succeeds even if the opponent's move has not yet been picked up by polling.
- The default Firebase API key is no longer written directly in the source.
- Cleaned up code comments, test/build artifacts, and internal files from the repository.

## [2.4.18] - 2026-12-24

### Security

- Anonymous Firebase authentication. The Firebase UID is the online player identity.
- Access tokens are stored via the system keyring when available. If unavailable, they are stored in a local file with restricted permissions.
- Added the default Firebase API key for anonymous authentication.
- New `--check-firebase` command to test authentication, writes, reads, and model sync.
- Realtime Database Security Rules were rewritten:
  - Rooms can only be created by authenticated users.
  - Rooms can only be read and modified by their members.
  - Room data is validated for type, size, and revision increments.
  - Training data can only be written by the owner's `uid`.
  - The global model is read-only. Writing the global model from clients is disabled.
- Authentication failures do not interfere with local and offline modes.

## [2.4.17]

- Previous release. See the commit history for details.
