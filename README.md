# Font-Aware Cell Widths for Terminals

How much room does one character need? With Simple Icons Fit at 36 px and a 22 px cell, the AMG wordmark spans 17 columns. The next letter needs to start in the right place even when the font or the grid changes.

**[Try Ratatui in your browser](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui)** · [Explore the Kitty prototype](https://litomore.github.io/terminal-font-aware-cell-widths/#width) · [Read the draft RFC](docs/PROPOSAL.md)

| Implementation | How the width is chosen | Try it |
| --- | --- | --- |
| [Ratatui + WebAssembly](#ratatui-widget) | Rust measures the selected font before layout. Canvas draws the Unicode character across the allocated cells. | [Font-Aware demo](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui) |
| [Kitty prototype](#kitty-prototype) | A patched terminal measures the glyph on output. Applications can query the result. | `./demo.command --query` after [building the fork](CONTRIBUTING.md#inspect-or-reproduce-the-fork) |
| [Ratatui + OSC 66](#ratatui-in-stock-kitty) | The application reads a suggested width from Code 7 and sends an explicit cell count. | `./demo.command --ratatui` with stock Kitty and Rust |

## Ratatui widget

[Open the playground](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui). In **Font-Aware**, the widget places A in column 1, AMG in columns 2–18 and B in column 19. Switch to Go. B moves to column 7, and a dot under column 19 marks the space that clears the old B. Choose **Redraw** and the dots disappear because the row is unchanged.

[![Ratatui in WebAssembly. A single AMG character occupies 17 cells. B starts in column 19.](docs/ratatui-web.png)](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui)

Try the same AMG character with **Simple Icons Code 7**. At the default settings the outline occupies six cells. Switch to **Font-Provided** and the font’s advance suggests seven. **Fixed · 2** puts the icon in two cells. **Plain text** spells out the three letters.

Both strategies use the same [Ratatui widget](ratatui/src/lib.rs). The [WebAssembly adapter](web/src/tui.rs) chooses the width before layout. Canvas reads the character and width directly from the buffer, so the browser can display up to 64 columns per icon without OSC 66.

## Ratatui in stock Kitty

On macOS or Linux with Rust and Kitty installed, run this from the repository root.

```sh
./demo.command --ratatui
```

The [native example](ratatui/examples/icons.rs) uses the same widget with the [Font-Provided](https://github.com/LitoMore/terminal-font-provided-cell-widths) strategy. Crossterm sends [OSC 66](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/) for one to seven columns on a single row. The launcher registers eight Code 7 icons for its own window. Use **←** and **→** to switch icons, **2** for two cells, **T** for plain text and **F** to restore the font’s suggestion. Press **Q** to quit.

**Why seven columns?** Code 7 suggests up to seven cells per icon. Independently, OSC 66 lets an application request up to seven columns for one glyph on a single row. A native Font-Aware mode could cap measured widths at seven and use the same protocol. This remains a proposal. [Compare the trade-offs and follow the AMG example](docs/RATATUI.md#why-seven-columns).

See [the native screenshot and integration guide](docs/RATATUI.md#ratatui-in-stock-kitty). The standalone Cargo example defaults to plain text.

## Kitty prototype

What if the terminal could allocate space for an ordinary character, even when the application sends no width? The [Kitty fork](#try-the-patched-kitty) explores automatic measurement for selected Unicode ranges. Its experimental [Glyph Width Query](#keep-application-layouts-aligned) lets applications ask about that allocation before writing.

### Motivation

I wanted to use [Simple Icons Font](https://github.com/simple-icons/simple-icons-font) in shell prompts like Starship and Powerlevel10k. Wide icons looked tiny next to the text. The Go logo, for example, is nearly three times as wide as it is tall. Fitting it into two terminal cells meant shrinking it to less than half its original height.

I made [Simple Icons Fit](https://github.com/simple-icons/simple-icons-font/pull/212) so each icon could use the full height of the font and keep its proportions. That's when I discovered that the terminal emulators I tried still reserved at most two cells per icon. Sometimes I could see the whole logo, but selecting it highlighted only two cells.

**What if the terminal measured the glyph and gave it as many cells as it needed?**

I patched Kitty to try it out. Both [sample prompts](docs/WEB.md#go-in-a-shell-prompt) use the same Go character from Simple Icons Fit (U+EE86) at the same font size.

![Two sample prompts in the Kitty prototype. In both Starship and Powerlevel10k styles, the same Go logo grows from two cells to five and the version moves three cells to the right.](docs/prompt.png)

In the first line of each pair, I forced the logo into two cells with OSC 66. In the second, Kitty measured it and reserved five. The version number and command moved three columns to the right. Selecting the logo now highlights all five cells, and copying it still gives me one character.

The difference is even easier to see with wider wordmarks like AMD and AMG.

![Width lab comparison at the same font size. AMD and AMG shrink to fit two cells on the left. Automatic measurement gives AMD seven cells and AMG seventeen on the right.](docs/wordmarks.png)

In [Width lab](https://litomore.github.io/terminal-font-aware-cell-widths/#width), select AMG and switch **OSC 66 width** from **2** to **Auto**. At the default settings, the same character goes from two cells to seventeen. Watch where the letter `B` lands.

### The proposal

The [proposal](docs/PROPOSAL.md#proposed-behavior) applies to grid-based terminals. The terminal measures selected glyphs in whole columns. An application can ask for those column counts before padding a table or editing a line. The two sides need to agree on the count even when they use different text libraries.

For example, print `A`, the Simple Icons Fit AMD wordmark (U+EA76), then `B`. In the prototype's reference setup, the wordmark needs seven cells. Kitty places `B` in column 9. Selecting any part of the wordmark copies one character.

In the Kitty prototype, `auto_glyph_width` lets users opt in specific Unicode ranges. Kitty measures the visible ink, rounds up to whole cells and centers the glyph in a single multicell span. Cursor movement, wrapping and selection use that span. The setting defaults to off. Explicit OSC 66 widths take priority.

I proposed this design in [kitty#11160](https://github.com/kovidgoyal/kitty/issues/11160). As [Kitty’s maintainer pointed out](https://github.com/kovidgoyal/kitty/issues/11160#issuecomment-7977884349), a program running over SSH may never see the terminal’s font. The [native Ratatui example](#ratatui-in-stock-kitty) handles that case by choosing a width before printing.

To explore the original design, see the [base patch](patches/terminal-font-aware-cell-widths.patch), the separate [query experiment](patches/04-glyph-width-query.patch), the [portability checklist](docs/PROPOSAL.md#implementing-this-in-another-terminal) and the [open questions](docs/PROPOSAL.md#compatibility-and-review-questions).

## Try the demo

Open the playground in your browser on Windows, Linux or macOS. No installation or local build is required. The playground runs Ratatui and simulates the Kitty proposal with real font outlines.

- [Ratatui](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui) — Measure eight icons and compare font suggestions, fixed widths and plain text in a live buffer.
- [Prompt](https://litomore.github.io/terminal-font-aware-cell-widths/#prompt) — Inspect six icons in Powerlevel10k’s Lean, Classic and Rainbow styles. Switch to `~/api` to see the Go logo, or select Starship to compare fixed and automatic widths.
- [Width lab](https://litomore.github.io/terminal-font-aware-cell-widths/#width) — Compare AMD and AMG, then set **OSC 66 width** to 3 to override the measured width.
- [Query](https://litomore.github.io/terminal-font-aware-cell-widths/#query) — Compare table alignment with local `wcwidth()` estimates and simulated query results.
- [Starfall](https://litomore.github.io/terminal-font-aware-cell-widths/#starfall) — Select an engine glyph and switch between **Online**, **Damaged** and **Offline**.

See the [playground guide](docs/WEB.md) for more demos and the [offline edition](docs/WEB.md#open-the-offline-playground). To test cursor movement, selection, copying and wrapping in a terminal, [try the patched Kitty](#try-the-patched-kitty).

## Keep application layouts aligned

If a line editor counts the Go logo as one cell and Kitty allocates five, the editor starts redrawing four cells too early. Writing inside the logo can erase it. The experimental **Glyph Width Query** lets the application ask Kitty how many columns to reserve before it writes.

![The left table drifts with local wcwidth estimates. The right table aligns using one batch of queried widths.](docs/query.png)

[Try the comparison in your browser](https://litomore.github.io/terminal-font-aware-cell-widths/#query). Select Go and choose **Redraw** to see where each method places the next character.

In Kitty, run `./demo.command --query` after [building the fork](CONTRIBUTING.md#inspect-or-reproduce-the-fork). Select Go with **8** or another glyph with **1–7**, then try **B** to move back, **D** to delete or **R** to redraw. **V** compares the reply with actual cursor advances in Kitty.

The [Python client](demo/glyph_width.py) sends one batch for these four characters.

```python
from demo.glyph_width import Terminal

terminal = Terminal()
widths = terminal.glyph_widths(["A", "中", "", ""])
print(terminal.status, widths)  # query [1, 2, 7, 17] in the Fit reference setup
```

Only applications that use the measurements benefit. Unsupported terminals fall back to local estimates. See the [protocol, fallback behavior and limits](docs/GLYPH_WIDTH_QUERY.md).

## What a single character can do

![Starfall glyph map showing five characters across an engine row and three interchangeable engine states](docs/game-grid.png)

**One box is one character.** The first three rows each use a single 64-column glyph. Through the engine, each row uses five characters spanning **4 + 10 + 17 + 19 + 14** columns. The six cyan characters form the left engine. A hit swaps those six characters while the surrounding armor stays in place.

Run `./demo.command --game` and press **G** to open the map. Press **E** to preview the three engine states. Press **G** again to return to the [game](docs/game.png), then fire twice at the left engine to stop the ship.

[Ornament Grid](font/OrnamentGrid-Regular.ttf) and [Starfall Mono](font/StarfallMono-Regular.ttf) provide the glyphs for the demos. In [Loom](https://litomore.github.io/terminal-font-aware-cell-widths/#loom), a 64-column border can be one character. In [Relay](https://litomore.github.io/terminal-font-aware-cell-widths/#agents), an activity chart spans ten columns. In [Sideband](https://litomore.github.io/terminal-font-aware-cell-widths/#player), each strip of the album cover spans 24 columns. Select any of them in the playground to inspect the code point and column range.

## Interactive gallery

Run `./demo.command --gallery` after [setting up the fork](CONTRIBUTING.md#inspect-or-reproduce-the-fork). The gallery opens on Powerlevel10k. Press **T** to switch to a Go project. Use **Tab** to cycle through all five pages or jump directly with **1** for Powerlevel10k, **2** for borders, **3** for agents, **4** for Starfall and **5** for the player. Press **Q** to exit.

| [P10k styles](docs/GALLERY.md#1--powerlevel10k) | [Starfall](docs/GALLERY.md#4--starfall) |
| :---: | :---: |
| ![Powerlevel10k Lean, Classic and Rainbow prompts with automatic icon widths in Kitty](docs/powerlevel10k.png) | ![A fighter facing Sun Eater in Starfall](docs/game.png) |
| [Candy Orbit](docs/GALLERY.md#candy-orbit) | [Power Bus](docs/GALLERY.md#power-bus) |
| ![Pink ribbons, heart charms and a winged heart](docs/borders.png) | ![Circuit board traces and a hexagonal power core](docs/circuit.png) |
| [Agent console](docs/GALLERY.md#3--relay) | [Player console](docs/GALLERY.md#5--sideband) |
| ![Agent task table](docs/agents.png) | ![Silent music player with album art and a track list](docs/player.png) |

See the [gallery guide](docs/GALLERY.md) for controls, [cell geometry](docs/GALLERY.md#geometry-and-portability) and how the prompts use measured widths.

## Try the patched Kitty

| Platform | Run the patched terminal |
| --- | --- |
| Windows | [Linux Kitty through WSL 2 and WSLg](CONTRIBUTING.md#windows-with-wsl-2) · experimental |
| Linux | [Linux build with FreeType](CONTRIBUTING.md#linux) · experimental |
| macOS | [macOS build with Core Text](CONTRIBUTING.md#macos) · tested on Apple silicon |

After the [first build](CONTRIBUTING.md#build-and-run), run `./demo.command --original` from this directory to try Simple Icons Fit. Omit `--original` to compare the cap-height variant. The demo opens a separate Kitty window with Menlo and zsh on macOS or DejaVu Sans Mono and Bash on Linux and WSL. Symbol fonts are private to the demo process. Your installed fonts and Kitty configuration stay unchanged.

The captions and the **CELLS** column show the difference between cursor positions reported by the terminal before and after printing each glyph. Drag across the middle of a divider, copy it and paste it into a text editor. The highlight covers the divider and the clipboard contains a single Unicode character.

Try these commands in the demo shell.

```sh
printf 'A\uEA76B\n'
printf '\033]66;w=3;\uEA76\a\n'
printf '\uE104\n'
printf '%78s\uEA76!\n' ''
```

The first command prints AMD between two letters. The second requests exactly three cells using [OSC 66](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/). The third draws a laurel divider. In the initial 82-column window, the last command leaves four columns free so the whole wordmark wraps to the next line.

## Compare vertical placement

![Kitty comparing baseline, centered and full-height wordmarks and three-row frames](docs/alignment.png)

The three columns keep the 120% cell height. Each frame uses the same three outlines at different code points so that the modes can be compared in one window. The counts below are macOS reference measurements. Font metrics and display scaling can change them on other systems.

| Mode | Placement | Frame glyphs | Columns per row |
| --- | --- | --- | ---: |
| `baseline` | Retain the normal text baseline | U+E110–U+E112 | 15 |
| `center` | Center the ink vertically at normal size | U+E113–U+E115 | 15 |
| `fill` | Scale the font's ascent-to-descent region to the line height | U+E116–U+E118 | 20 |

Print a connected frame with this command. Repeat the middle glyph on its own row to extend the frame.

```sh
printf '\uE116\n\uE117\n\uE118\n'
```

The wordmarks illustrate two font designs. The baseline column uses the cap-height subset by default. Center and fill share the same full-em outlines from [Simple Icons Grid](font/SimpleIconsGrid-Regular.ttf). AMD occupies 7 and 10 columns in these two modes, AMG occupies 17 and 23. The center and fill columns use private aliases so all three modes can appear together. To print the original AMG code point in the demo, run `printf '\uEA7A\n'`. The difference between baseline and center includes a change of font. The frame isolates the placement setting.

Use the following settings to reproduce the frame comparison in the fork with Ornament Mono available.

```conf
symbol_map U+E110-U+E118 Ornament Mono
auto_glyph_width U+E110-U+E118
glyph_vertical_alignment U+E110-U+E112 baseline
glyph_vertical_alignment U+E113-U+E115 center
glyph_vertical_alignment U+E116-U+E118 fill
```

Only characters enabled by `auto_glyph_width` use the placement setting. The default is `baseline`. Fill scales both axes together before rounding up to columns. It keeps intentional blank space inside the design region. Seamless joins require matching rail positions and widths, with the outlines reaching the ascent and descent at each join. If the window or the 64-column limit forces a smaller scale, the joins may separate.

## Compare the baseline fonts

| Launch | Face | AMD U+EA76 | AMG U+EA7A |
| --- | --- | ---: | ---: |
| `./demo.command` | [Simple Icons Caps](font/SimpleIconsCaps-Regular.ttf) | 6 | 13 |
| `./demo.command --original` | [Simple Icons Fit](Resources/SimpleIcons-Fit.otf) | 7 | 17 |

These are measurements on macOS with 18 pt Menlo at 144 dpi and 22-pixel cells. They can change with the font, cell width or display. Both modes honor the three-cell OSC 66 request.

The original marks start at the baseline and rise a full em. Menlo's capital H rises 1493/2048 em. [Simple Icons Caps](font/build_icons.py) scales both axes uniformly to match that height and baseline. It contains only the two demo marks, preserves their code points and includes no Menlo outlines. The new AMD outline measures just over five cells here, so it gets six.

## Ornament Mono

[Ornament Mono](font/OrnamentMono-Regular.ttf) is a decorative font drawn for this project. Each divider is one outline design with its own advance. [The source](font/build.py) builds nine dividers and the three sections of the frame from paths. Run `./demo.command --catalog` to see the [full divider catalog](docs/kitty.png).

| Code point | Design | Cells in the catalog |
| --- | --- | ---: |
| U+E100 | Facet | 4 |
| U+E101 | Polaris | 7 |
| U+E102 | Lattice | 11 |
| U+E103 | Orbit | 15 |
| U+E104 | Laurel | 19 |
| U+E105 | Pulse | 24 |
| U+E106 | Marquee | 29 |
| U+E107 | Braid | 35 |
| U+E108 | Horizon | 47 |

## Use the setting

The fork disables automatic measurement by default. In [the demo configuration](demo/kitty.conf), `symbol_map` selects a face and `auto_glyph_width` enables measurement for individual code points or inclusive ranges.

```conf
symbol_map U+EA76,U+EA7A Simple Icons Caps
symbol_map U+E100-U+E108 Ornament Mono
auto_glyph_width U+EA76,U+EA7A
auto_glyph_width U+E100-U+E108
```

The fork rounds visible width up to whole columns and centers the ink. A glyph measuring 6.3 cells takes seven. The limit is 64 cells or the terminal width, whichever is smaller. Only listed non-ASCII base characters are eligible. Keep ranges narrow. Programs that predict cursor positions independently can disagree with the display.

The [draft RFC](docs/PROPOSAL.md) discusses compatibility and the 64-column limit. An [earlier macOS example built with libvterm](docs/libvterm.md) shows how glyph measurement and selection work independently of Kitty.

## License

The [MIT License](LICENSE) covers the original code and documentation, including the WebAssembly Playground, the libvterm example, build tools and draft RFC, except where specified below.

| Component | Terms |
| --- | --- |
| Kitty prototype and all [Kitty patches](patches/) | [GPL-3.0-only](patches/kitty-LICENSE), following Kitty upstream |
| Ornament Mono, Ornament Grid, Starfall Mono and Starfall Color, including their original glyph artwork | [SIL Open Font License 1.1](font/OFL.txt) |
| [Prompt Symbols](font/PromptSymbols-Regular.ttf), a modified subset of [Font Awesome 4.7.0](https://fontawesome.com/v4/license/) by Dave Gandy | [SIL Open Font License 1.1](font/OFL.txt) · Copyright Dave Gandy 2016 |
| Simple Icons Fit and the unofficial Code 7, Caps and Grid subsets | [CC0 1.0](Resources/SimpleIcons-LICENSE.md). See the [brand and icon disclaimer](Resources/DISCLAIMER.md) for third-party rights. |
| Sideband compositions and recordings | [CC0 1.0](web/site/music/NOTICE.txt) |
| Bundled libraries | [libvterm](Vendor/libvterm/LICENSE) and [ttf-parser](web/ttf-parser-LICENSE.txt) retain their MIT notices. |

The playground includes the licenses for its code, Ratatui and its dependencies, fonts and music under **Notices**, including in the offline version.
