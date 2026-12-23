# Contributing to Font-Aware Cell Widths for Terminals

Use the [Ratatui browser demo](docs/WEB.md#ratatui-in-webassembly) to work on measured widths in a graphical renderer. The [native example](docs/RATATUI.md#ratatui-in-stock-kitty) requests explicit widths with OSC 66. The [Kitty proposal](docs/PROPOSAL.md) covers terminal-side measurement and the experimental width query.

Follow the [license for the component](README.md#license) you change. Keep the GPL-3.0-only Kitty changes in the fork and its patches. Include the source and applicable notices when adding fonts, music or other third-party assets.

## Ratatui

Install stable Rust with Cargo. Run the following commands from the repository root. The example starts in plain text so it also works in terminals without OSC 66.

```sh
cargo test --manifest-path ratatui/Cargo.toml --locked --all-targets
cargo run --manifest-path ratatui/Cargo.toml --locked --example icons
```

On macOS or Linux, run `./demo.command --ratatui` with stock Kitty installed. Set `KITTY_BIN` to select a build. The launcher builds the example under `build/ratatui`, opens a separate Kitty window with the bundled font, and passes `--osc66` to the example. If you already have [the font and symbol map](https://github.com/LitoMore/terminal-font-provided-cell-widths#try-it-in-kitty) configured, you can append `-- --osc66` to the Cargo run command. Use the arrow keys to change icons and **Q** to exit.

The [Rust crate](ratatui/src/lib.rs) holds the widget and sample row. The browser uses a single scalar and a measured span. The native path encodes explicit widths as OSC 66. Keep the [native application](ratatui/examples/icons.rs) and [WebAssembly adapter](web/src/tui.rs) on that shared implementation. Both Cargo manifests have a lockfile. After changing shared dependencies, check both builds and run the [web tests](#build-the-web-and-offline-editions). The web build gathers third-party notices from the locked Cargo sources.

The checked-in `ratatui/code7.ttf` is the eight-icon subset from [Font-Provided Cell Widths at 08f923c](https://github.com/LitoMore/terminal-font-provided-cell-widths/tree/08f923c6df596b279730671a04f08a49744e4d29). To regenerate it, run `npm --prefix web run assets` in that checkout and copy `build/web-fonts/code.ttf` to `ratatui/code7.ttf` here. Check the sample code points, font advances and launcher mapping together. The web build automatically includes the same code points from Simple Icons Fit. Neither build requires the companion checkout.

## Build and run

To develop the web demos locally, skip to the [WebAssembly Playground](#webassembly-playground-and-github-pages). To run the Kitty prototype, use the platform instructions below, then [prepare the patched checkout](#inspect-or-reproduce-the-fork). A stock Kitty installation does not include the proposed settings.

### macOS

Install Xcode Command Line Tools, [Go](https://go.dev/doc/install) and Python 3. The demo uses the system Menlo font and zsh. The native reference run used Apple silicon. Continue with the [fork setup](#inspect-or-reproduce-the-fork).

### Linux

Use a graphical Linux session with OpenGL and a UTF-8 locale. Install [Go](https://go.dev/doc/install) for the pinned [Kitty revision](https://github.com/kovidgoyal/kitty/blob/2db6238af56fe81f1bc26cc5df39a92b97ebeb17/go.mod) (Go 1.27 or newer). On Ubuntu or Debian, install the compiler, X11 development libraries and demo dependencies below. For other distributions see [Kitty's build guide](https://sw.kovidgoyal.net/kitty/build/).

```sh
sudo apt update
sudo apt install git build-essential pkg-config python3 bash xz-utils fonts-dejavu-core \
  libdbus-1-dev libxcursor-dev libxrandr-dev libxi-dev libxinerama-dev \
  libgl1-mesa-dev libxkbcommon-x11-dev libfontconfig-dev libx11-xcb-dev libfribidi-dev
```

Continue with the [fork setup](#inspect-or-reproduce-the-fork). Start with `./demo.command --original` to check FreeType measurement using Simple Icons Fit. The launcher selects DejaVu Sans Mono and opens Bash without profile or startup files. The [gallery](docs/GALLERY.md#geometry-and-portability) is sensitive to the cell aspect ratio.

### Windows with WSL 2

For the terminal prototype, follow [Microsoft's WSL GUI guide](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gui-apps). Use Windows 11 or Windows 10 build 19044 or newer with a WSL 2 distribution, WSLg and a current graphics driver. In PowerShell, `wsl.exe --list --verbose` shows the WSL version for each distribution.

Open the Linux distribution, check out this repository under your Linux home directory and follow the [Linux instructions](#linux) there. Run all native commands inside WSL. The Kitty window runs the Linux build through WSLg. For a browser-only demo, [use PowerShell directly](#windows-powershell) without installing WSL.

### Launch the demo

After [setting up the fork](#inspect-or-reproduce-the-fork), run these commands from the project root in a Unix shell.

```sh
./demo.command --query
./demo.command --original
./demo.command
./demo.command --catalog
./demo.command --gallery
```

Each command opens a separate window. Type `exit` to leave the specimen shell or press **Q** to close the gallery or query demo. The launcher builds Kitty if the executable is missing. Use `make kitty-build` after editing C sources. The demo registers fonts for the current process, loads [kitty.conf](demo/kitty.conf) and prints [the specimen](demo/specimen.py) in an 82-column window.

## Verify

The [Tests workflow](.github/workflows/tests.yml) checks pull requests and pushes to `main`. Changes confined to root Markdown files and `docs/` skip CI. Run **Tests** manually to exercise all four suites without publishing.

| Suite | Runners | Local command |
| --- | --- | --- |
| Glyph Width Query client | Ubuntu, macOS | `python3 Tests/test_glyph_width.py` |
| Patched Kitty | Ubuntu, macOS | `make kitty-test` |
| libvterm example | macOS | `make all test` |
| WebAssembly Playground | Ubuntu | [Build and test both editions](#build-the-web-and-offline-editions) |

Each Kitty job checks out the [pinned revision and applies both patches](#inspect-or-reproduce-the-fork) before building. The live window check and full upstream suite remain separate local checks.

Update [the file filters](scripts/select_tests.py) when adding a build input. Run `python3 -m unittest Tests.test_select_tests` to check which suites and deployment triggers apply.

### Kitty regression tests

```sh
make kitty-test
(cd kitty && ./test.py)
```

The first command builds the fork, runs Kitty's measurement, vertical placement and query regressions, then runs [the integration checks](demo/check.py). On Linux and WSL these check the specimen fonts, selection, wrapping, centering and OSC 66 without assuming Menlo's pixel widths. On macOS they also check the exact Menlo reference measurements and the gallery. The second command runs the full upstream suite.

The macOS run completed 9,419 tests with three failures. Two Fira Code font-selection cases and the Go D-Bus activation test also failed on an independent, unchanged checkout of the same base revision. Native type checking reports three existing Linux CPU affinity references on macOS. Linux-targeted static checking passed. Runtime testing on Linux and WSLg remains open.

## Glyph Width Query checks

Run `make query-test` after building the fork. It runs the [pseudoterminal client tests](Tests/test_glyph_width.py), the in-tree query regression and a [live window test](Tests/query_window.py). The last step needs a graphical session. It opens two minimized windows in sequence with private control sockets. The first verifies nine advances, the OSC 66 override and the editing controls. The second sets a simulated multiplexer environment to verify local fallback. The test closes each instance even on failure. Use `python3 Tests/query_window.py --capture` to also regenerate [the screenshot](docs/query.png).

For a non-graphical run, use `python3 Tests/test_glyph_width.py` on a POSIX host and `(cd kitty && ./test.py glyph_width_query)` with the built fork. The latter checks the screen, selection, cursor and history around a real DCS request, including rejection and resize cases. The normal integration checks also compare queried and rendered spans when the extension is present.

## Gallery checks

On macOS, `make kitty-test` checks the five page shortcuts, Tab wraparound, both sample projects and the placement of the right prompts. It also checks the actual screen and sprite output for every Ornament Grid and Starfall Mono glyph, 75 border widths in all four styles, and 15 table widths at 72, 96 and 144 dpi. It checks monochrome glyph masks, engine and core hit boundaries, movement speeds and both outcomes of the game. For all three engine states, the screen tests compare incremental updates with a full redraw and verify that replacing the six engine glyphs leaves adjacent characters intact. These tests run without opening interactive windows.

Run `python3 demo/capture.py` after building to regenerate the [eight screenshots](docs/GALLERY.md) in a graphical macOS session. The script starts one minimized demo with a temporary local control socket, sends keys to verify each page, and shuts down its own instance even on failure. It writes to `docs/powerlevel10k.png`, `docs/borders.png`, `docs/circuit.png`, `docs/agents.png`, `docs/game.png`, `docs/game-grid.png`, `docs/engine-offline.png` and `docs/player.png`. Manual gallery launches have no control socket enabled by the script.

## Inspect or reproduce the fork

When sharing an exported patch, include the accompanying `build/kitty-LICENSE` file. The [checked-in copy](patches/kitty-LICENSE) accompanies the review patches.

Apply the [base patch](patches/terminal-font-aware-cell-widths.patch) first and the [query patch](patches/04-glyph-width-query.patch) second. Skip the two query commands for a base-only review. The archived color experiment is independent. Run these commands from the project root in a fresh checkout. The first build downloads dependencies.

```sh
git clone https://github.com/kovidgoyal/kitty.git kitty
git -C kitty switch -c feature/auto-glyph-width 2db6238af56fe81f1bc26cc5df39a92b97ebeb17
git -C kitty apply --check ../patches/terminal-font-aware-cell-widths.patch
git -C kitty apply ../patches/terminal-font-aware-cell-widths.patch
git -C kitty apply --check ../patches/04-glyph-width-query.patch
git -C kitty apply ../patches/04-glyph-width-query.patch
make kitty-build
```

[Launch the demo](#launch-the-demo) or [run the tests](#verify). If the base patch is already present, apply only the query patch and rebuild.

`make query-patch` exports all tracked changes beyond the reviewed base to `build/04-glyph-width-query.patch` using a temporary Git index. Inspect the diff for unrelated edits before replacing the snapshot. `make kitty-patch` exports the whole tracked fork against HEAD to `build/terminal-font-aware-cell-widths.patch`. That export includes the query when present. Keep the checked-in base and query snapshots separate.

The [proposal](docs/PROPOSAL.md) explains the cell layout, configuration and compatibility questions. Keep changes specific to the demo outside the fork.

## Rebuild the fonts

The generated fonts are included. To regenerate them with [uv](https://docs.astral.sh/uv/), run the following commands from the root. Only the Grid and Starfall generators need the extra `fonts` dependency group.

```sh
uv run --locked python font/build.py
uv run --locked python font/build_icons.py
uv run --locked --group fonts python font/build_grid.py
```

Ornament Mono and Ornament Grid use original outlines. The Grid generator uses Shapely to combine and clip the drawings in `font/engraving.py` and `font/neon.py` before writing TrueType contours. The same build uses `font/starfall.py` to flatten the artwork into hatched TrueType outlines for Starfall Mono. The demo itself loads the generated fonts directly. Simple Icons Caps and Simple Icons Grid are unofficial subsets derived from the bundled [simple-icons-font 16.41.0](https://www.npmjs.com/package/simple-icons-font/v/16.41.0) Fit face. See the [license](Resources/SimpleIcons-LICENSE.md) and [disclaimer](Resources/DISCLAIMER.md). The generator checks the glyph names because another release can map these code points differently. The input font may produce a harmless warning about two extra bytes in its post table.

The native gallery also includes [Prompt Symbols](font/PromptSymbols-Regular.ttf). To rebuild this five-icon subset, download the [Font Awesome 4.7.0 webfont](https://github.com/FortAwesome/Font-Awesome/tree/v4.7.0/fonts) and run the generator. It checks the input digest and scales the outlines uniformly to one em high.

```sh
mkdir -p build
curl -fsSL https://raw.githubusercontent.com/FortAwesome/Font-Awesome/v4.7.0/fonts/fontawesome-webfont.ttf -o build/fontawesome-webfont.ttf
uv run --locked python font/build_prompt.py
```

For the preserved AppKit application and its independent test suite, see [the libvterm notes](docs/libvterm.md).

## WebAssembly Playground and GitHub Pages

The [WebAssembly Playground](docs/WEB.md) builds independently of the Kitty checkout. Install [Node.js 24 or newer](https://nodejs.org/), [stable Rust with rustup](https://rustup.rs/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). The npm scripts use uv to select Python 3.13 or newer and install the dependencies pinned in `uv.lock`. No manual environment activation is needed.

Run the following commands from the repository root. Open the local URL printed by Vite. Stop the server with **Ctrl+C**.

### Windows PowerShell

Use `npm.cmd` to run the Windows command shim even when PowerShell scripts are restricted.

```powershell
rustup target add wasm32-unknown-unknown
npm.cmd --prefix web ci
npm.cmd --prefix web run dev
```

### Linux and macOS

```sh
rustup target add wasm32-unknown-unknown
npm --prefix web ci
npm --prefix web run dev
```

### Build the web and offline editions

The first two steps for your platform are only needed for setup. To build and test both editions from the project root, run the following commands. In PowerShell use `npm.cmd` in place of `npm`.

```sh
npm --prefix web run build
npm --prefix web test
npm --prefix web run offline
```

The [reusable workflow](.github/workflows/pages.yml) builds and tests the playground on Ubuntu. A publishing run also saves the [offline HTML artifact](docs/WEB.md#open-the-offline-playground) and deploys the tested site without rebuilding it.

From the `web/` directory, the scripts work as follows.

- `npm run dev` prepares the WebAssembly module and launches Vite. Browser code and styles support hot updates. After editing the Rust, font or native layout sources, run `npm run assets` again.
- `npm run build` writes the deployable site to `build/pages/` at the workspace root. Use `npm run preview` to serve it locally. The [Vite configuration](web/vite.config.js) uses relative paths for project subdirectories. JavaScript, CSS, Wasm, audio, layout data and notices use [hashed asset filenames](https://vite.dev/guide/assets.html). Publish the entire directory together. The entry document keeps its name, so an existing tab needs a reload to see an update.
- `npm test` checks measured widths, centering, explicit sizing, border layouts, game state against Python and production asset references.
- `npm run offline` packages the prepared assets in `build/offline/index.html`. Pages serves the separate `build/pages/` directory.
- The Grid font has 32,768-unit advances on its 64-column glyphs. FontTools may warn about these unsigned widths while subsetting. The outline tests verify the resulting spans.

### Deploy to GitHub Pages

On a push to `main`, **Tests** requests publication only when a file listed in [`SITE`](scripts/select_tests.py) changes. This includes site assets, build dependencies, shared gallery inputs, embedded fonts, bundled notices and the Pages workflow itself. Pull requests and changes confined to `web/tests/` can run the web checks without deploying.

Editing `web/music.py` alone skips the web build. Regenerating and pushing the tracks under `web/site/music/` triggers it.

To republish without a source change, run [Publish WebAssembly Playground](https://github.com/LitoMore/terminal-font-aware-cell-widths/actions/workflows/pages.yml) manually from `main`. The repository uses **GitHub Actions** as its Pages source.

## Rebuild the Sideband tracks

The playground includes three pre-rendered MP3 files and their fixed-band spectrum data under `web/site/music/`. The normal Vite build uses them directly. To edit the music, change the scores in [web/music.py](web/music.py). Install FFmpeg with the libmp3lame encoder and run these commands from the root.

```sh
uv run web/music.py
npm --prefix web run build
npm --prefix web test
```

The script declares its NumPy dependency inline. Keep the track order and file names in [player.js](web/site/player.js) in sync with the scores.

## Local artifacts

On macOS or Linux, run `make package` from the project root after the one-time playground setup. In Windows PowerShell, [build and test both editions](#build-the-web-and-offline-editions), then run `uv run --locked python scripts/package.py` from the root. Both paths create three local files without publishing them.

| Artifact | Contents |
| --- | --- |
| `build/terminal-font-aware-cell-widths.html` | Standalone WebAssembly Playground with embedded assets |
| `build/terminal-font-aware-cell-widths-pages.zip` | Static site with `index.html` at the archive root |
| `build/terminal-font-aware-cell-widths.zip` | Source tree, draft RFC, demos and review patches under `terminal-font-aware-cell-widths/` |

The source archive excludes the upstream checkout, installed dependencies and compiled applications. Follow the [fork setup](#inspect-or-reproduce-the-fork) after extraction to build Kitty.

The first two review snapshots reproduce the combined patch when applied in order to the pinned revision. `patches/01-auto-width.patch` adds baseline measurement and `patches/02-vertical-alignment.patch` adds per-range vertical placement. The snapshots stay fixed when you run `make kitty-patch`.

The [color example](docs/GALLERY.md#optional-color-example) is an archived macOS experiment. Its separate `patches/03-coretext-color.patch` adds support for COLR layers in the aligned rendering path. The default checkout and combined patch omit this change. The archive retains the original color font and screenshot. To rebuild that font independently, run the following command from the project root.

```sh
PYTHONPATH=font uv run --locked --group fonts python -c 'from build_grid import ROOT, Tile; from starfall import build_color_example; build_color_example(Tile, ROOT)'
```
