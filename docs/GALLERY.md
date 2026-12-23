# Interactive gallery

Run `./demo.command --gallery` after [setting up the patched Kitty](../CONTRIBUTING.md#inspect-or-reproduce-the-fork). Press **1** through **5** to jump to a page, **Tab** to cycle through all five pages and **Q** to quit. Each screen uses Unicode text, color and cursor positioning. The screenshots below were captured in Kitty.

## 1 · Powerlevel10k

![Lean, Classic and Rainbow prompts in the first page of the native gallery](powerlevel10k.png)

Run `./demo.command --powerlevel10k` to open this page directly. The three styles follow the [Powerlevel10k README cover](https://raw.githubusercontent.com/romkatv/powerlevel10k-media/master/prompt-styles-high-contrast.png). The gallery draws sample prompts using the terminal's text font. You can try them without installing the theme or changing your shell configuration.

Press **T** to switch from `~/src` to the sample Go project in `~/api`. Watch the version appear on the right in all three styles. The readout below the prompts switches from the folder to the Go logo. In the reference setup the folder occupies three cells and Go occupies five. Selecting either icon copies one character.

On entry and resize, the gallery asks Kitty for all seven icon widths in one [Glyph Width Query](GLYPH_WIDTH_QUERY.md). It uses the reply to position the right prompt and fill the space between the two sides. If the query is unavailable, it uses the reference widths for 22 × 44 px cells at a 36 px font size. Results can differ on other grids.

The folder, GitHub, branch, hourglass and clock come from [Prompt Symbols](../font/PromptSymbols-Regular.ttf), five Font Awesome outlines scaled to one em high. Ubuntu and Go use [Simple Icons Fit](../Resources/SimpleIcons-Fit.otf). For a fixed-width comparison, try [Prompt in the browser](https://litomore.github.io/terminal-font-aware-cell-widths/#prompt) or run `./demo.command --prompt`.

## 2 · Loom

Run `./demo.command --borders`. Press **−** or **+** to change the live border one column at a time, from 4 through 78 columns.

Press **T** to cycle through four styles at the current width. The colored strip under the live border shows the character boundaries.

### Candy Orbit

![Borders of 11, 23, 64, 65 and 66 columns and a diagram of the 65-column assembly](borders.png)

Loom opens in the **Candy** style with a pink and lavender winged heart, ribbons and dangling charms. Watch the central heart as you switch between 64 and 65 columns.

### Power Bus

![Power Bus with branching circuit traces and cyan and green borders](circuit.png)

Press **T** once from Candy Orbit to see the **Circuit** style. Parallel traces run through a hexagonal power core.

### How the borders fit together

The next two styles share a rose window. **Gothic** pairs it with a scrolling vine. **Modular** builds the border from reusable end caps, mirrored pieces and a jewel.

Each large ornament is a continuous drawing cut into five horizontal bands. Each band spans 64 columns and copies as one character. For the first three styles the smaller borders use a dedicated glyph at each width from 4 through 64. For 65 through 78 columns, two halves meet inside the central motif.

| Columns | Candy, Circuit or Gothic | Modular |
| ---: | --- | --- |
| 11 | 11 | 1 + 9 + 1 |
| 23 | 23 | 1 + 8 + 5 + 8 + 1 |
| 64 | 64 | 1 + 16 + 8 + 4 + 6 + 4 + 8 + 16 + 1 |
| 65 | 32 + 33 | 1 + 16 + 8 + 4 + 7 + 4 + 8 + 16 + 1 |
| 66 | 33 + 33 | 1 + 16 + 8 + 4 + 8 + 4 + 8 + 16 + 1 |

Select the entire 65-column border and copy it. Candy yields U+E32A and U+E32D, Circuit yields U+E377 and U+E37A, and Gothic yields U+E2C8 and U+E2C9. Modular yields nine characters. Paste into a viewer using the same font and settings to preserve the appearance. The two approaches illustrate a trade-off between the number of glyphs in the font and the number of characters an application needs to emit.

## 3 · Relay

![An agent task table with custom corners, junctions, icons, traces and a progress indicator](agents.png)

Run `./demo.command --agents`. Use **↑** and **↓** to inspect a different agent. Use **−** and **+** to resize the table from 64 to 78 columns. The program distributes the extra space across columns, then assembles each horizontal rule between its junctions. Each activity chart occupies ten columns and copies as one character. The tasks and metrics are illustrative data.

## 4 · Starfall

![A fighter facing Sun Eater with a turbine on the left and a diamond-shaped reactor on the right](game.png)

Run `./demo.command --game`. Use **←** and **→** to steer and **Space** to launch and fire. Hit the left engine once to halve the ship's speed. Hit it again to stop the ship. The engine is optional. To win, land eight hits on the bright diamond to the right before losing three lives.

Press **P** to pause, **R** to reset or **B** to swap Sun Eater for the Bone Wyrm. Switching pages suspends the fight.

### Read the glyph map

Press **G** to pause and inspect Sun Eater. Press **E** to preview the engine states. Press **G** again to resume with the original damage and position.

![Each box contains one character. The six cyan boxes mark the engine. Three engines below show the normal, damaged and offline glyphs.](game-grid.png)

Each box spans one character. The number on the right counts the characters in that row. The whole ship occupies 64 columns by 12 rows and uses 42 characters before line breaks.

| Rows | Widths in columns | Characters per row |
| --- | --- | ---: |
| 01–03 | 64 | 1 |
| 04–05 and 12 | 31 + 19 + 14 | 3 |
| 06–11 | 4 + **10** + 17 + 19 + 14 | 5 |

The map uses outlined variants of the game characters. The three samples below the ship use the original engine characters. Select a single horizontal strip in a sample to copy its code point. For example, the engine in row 09 changes from U+E47D to U+E489 to U+E495. Each version occupies columns 5–14 of the ship.

![The disabled engine after two hits with the reactor still at full health](engine-offline.png)

When the ship stays in place, changing the engine writes six new characters into those columns. The rim, hull, reactor and wing keep their existing characters. Moving the ship or resizing the terminal triggers a full redraw. The [generator](../font/starfall.py) uses diagonal hatching and a single foreground color per glyph.

### Optional color example

![Earlier multicolor rendering of the same boss and fighter](game-color.png)

This earlier macOS experiment uses [Starfall Color](../font/StarfallColor-Regular.ttf). Its OpenType COLR v0 table specifies the layers and CPAL sets their colors. In the core, cell 42 of row 8 contains red, pale gold and white pixels. This earlier version uses a single character for each complete row. The default gallery uses Starfall Mono and leaves the color font unloaded.

## 5 · Sideband

![A silent player mockup with a sunset cover, a waveform and a track list](player.png)

Run `./demo.command --player`. Use **↑** and **↓** to choose a track, **←** and **→** to seek ten seconds, and **Space** to start or stop the preview clock. This is a silent interface demo with synthetic waveforms. The album cover consists of twelve stacked 24-column glyphs. Each row uses one foreground and one background color. Reusable two-column samples form the waveform, and the playhead splits a 48-column rule into two variable lengths.

## Geometry and portability

[Ornament Grid](../font/OrnamentGrid-Regular.ttf) contains 492 original glyphs, including 100 waveform transitions for the web player. [Starfall Mono](../font/StarfallMono-Regular.ttf) adds 134 characters for the game and its glyph map. The [generator](../font/build_grid.py) also writes a [map of code points and intended spans](../demo/grid.json). The [gallery](../demo/gallery.py) uses this map to plan layout. Kitty measures the actual font independently.

The gallery needs an 84 × 27 terminal with cells twice as tall as they are wide. Each design column is 512 units wide and one row is 1024 units tall. With this ratio, full-height placement makes a 16-column glyph exactly 16 cells wide.

On macOS the [gallery configuration](../demo/gallery.conf) uses 18 pt Menlo and a 107% cell height. The tested sizes are 11 × 22, 15 × 30 and 22 × 44 pixels. The ordinary specimen retains its separate configuration.

On Linux and WSL the launcher starts with DejaVu Sans Mono at 100% cell height. Font hinting and display scaling can change the ratio. If the artwork separates or overlaps, adjust the height for that window. For example, a 15 × 28 pixel cell needs two more pixels of height. Run `./demo.command --gallery -o 'modify_font cell_height 2px'` to get 15 × 30 cells. The [browser gallery](https://litomore.github.io/terminal-font-aware-cell-widths/#starfall) uses a fixed reference grid on all platforms.
