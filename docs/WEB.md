# WebAssembly Playground

[Open the playground](https://litomore.github.io/terminal-font-aware-cell-widths/) in your browser. No installation or local build is required. The browser runs a Ratatui widget in WebAssembly and simulates the [Kitty proposal](PROPOSAL.md) with real font outlines.

Open [Prompt](https://litomore.github.io/terminal-font-aware-cell-widths/#prompt) to see how six icons fit into three Powerlevel10k styles. Use [Width lab](https://litomore.github.io/terminal-font-aware-cell-widths/#width) to compare automatic measurement and explicit OSC 66 widths, then try [Query](https://litomore.github.io/terminal-font-aware-cell-widths/#query) to see how applications use the result. For use without a network connection, [download the offline edition](#open-the-offline-playground).

## Ratatui in WebAssembly

[The first tab](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui) opens on AMG in **Font-Aware** mode. Change the font, font size or cell width. Try **Font-Provided**, **Fixed · 2** and **Plain text** to compare the same icon. Select any of the eight icons or use the left and right arrow keys. **Reset** keeps the selected icon and restores the original measurement settings.

The numbered strip shows the [Rust widget’s](../ratatui/src/lib.rs) Ratatui buffer. One dot marks the start of each write. Switching from AMG to Go at the defaults also writes a space in column 19 to erase the old B. **Redraw** compares the row with itself. On small screens you can scroll long rows horizontally.

The [WebAssembly adapter](../web/src/tui.rs) measures the selected outline and exposes Unicode symbols, cell widths and changed columns. The [browser view](../web/site/ratatui.js) draws the row directly on Canvas. **Copy character** copies a single scalar. The comparison modes also offer **Copy terminal command** for Bash or Zsh. The icon commands require Code 7 and OSC 66 support. See [the native demo](RATATUI.md#ratatui-in-stock-kitty) to check terminal rendering and selection.

## Go in a shell prompt

[Prompt](https://litomore.github.io/terminal-font-aware-cell-widths/#prompt) opens on **Powerlevel10k** with **Auto** selected. Lean, Classic and Rainbow use the same six icons as the [native gallery](GALLERY.md). Select the folder in any style to see why it takes three cells. Try **1 cell** or **2 cells** to see how the icons shrink.

Switch to **~/api · Go** to replace the elapsed time with the Go version. With **Auto**, the logo takes five cells. Select it and choose **Copy character** to copy U+EE86.

Select **Starship** to keep the automatic result visible while changing the fixed width on the first line. At 36 px, the Go outline measures about 97 px across. Four 22 px cells are too narrow to show it at full size, so the second line reserves five.

Both samples use the same custom Go character. The [Starship Nerd Font preset](https://starship.rs/presets/nerd-font) uses a different Go character. The wide outline comes from [Simple Icons Fit](../Resources/SimpleIcons-Fit.otf). A font with a pre-shrunk icon may have little ink for the terminal to measure.

### Try it in Kitty

After [building the fork](../CONTRIBUTING.md#inspect-or-reproduce-the-fork), run `./demo.command --powerlevel10k` for the three styles above. Press **T** to switch projects. For a fixed-width comparison, run `./demo.command --prompt`. This demo prints both Go prompts without installing either theme. It measures each span from cursor position reports. Try selecting just the logo, then press **Q** to close the window. The demo uses these settings for Go.

```conf
symbol_map U+EE86 Simple Icons Fit
auto_glyph_width U+EE86
glyph_vertical_alignment U+EE86 center
```

To try a prompt engine, run `./demo.command --original` and use a Go project directory in the demo shell. For [Starship](https://starship.rs/config/#go), save this as a temporary TOML file and run `STARSHIP_CONFIG=/path/to/demo.toml starship module golang` to print the module once.

```toml
[golang]
symbol = "\uEE86 "
style = "cyan"
```

For [Powerlevel10k](https://github.com/romkatv/powerlevel10k/blob/v1.21.0/config/p10k-rainbow.zsh), enable `go_version` in the prompt elements of a test configuration and set its icon in the same configuration.

```zsh
typeset -g POWERLEVEL9K_GO_VERSION_VISUAL_IDENTIFIER_EXPANSION=$'\uEE86'
```

These settings select the character. They leave the shell's width calculation unchanged. An editor that counts one cell can overwrite the logo on redraw or wrap at the wrong column. In [Query](https://litomore.github.io/terminal-font-aware-cell-widths/#query), select **Go** and **Redraw** to see the difference. In Kitty, run `./demo.command --query` and press **8**, then **R**.

## Inspect a character

Click or tap a character to see its outline, Unicode code point, width and inclusive column range. Select **Copy character** to copy that single code point. Private-use characters need the matching font and terminal settings in the destination application.

The arrow keys move between characters and rows. The row strip lists the widths of visible characters in order, skipping spaces. Scroll the strip to reach the end of a long row. **Outlines** toggles the boxes around custom glyphs. On a phone, use **Zoom** to enlarge a scene, pan sideways and choose **Fit** to see the entire screen again.

## Player

![A single 24-column strip of the Sideband album cover selected in the browser](web-player.png)

In [Player](https://litomore.github.io/terminal-font-aware-cell-widths/#player), select any part of the sunset. Each of its twelve rows is one 24-column character. The spectrum uses 24 two-column glyphs. Each stays at a fixed position, with bass on the left and treble on the right. Try selecting the play button, the playhead or a letter in the track list. In **Glyph map**, selecting a control inspects its character.

Choose **Play music** to start the first track. Use the buttons in the scene, the controls below the canvas or the track list. Click the progress line below the spectrum or drag the slider to seek. With the canvas focused, press **Space** to pause or resume, **←** or **→** to seek five seconds and **↑** or **↓** to change tracks. Returning to **Glyph map** pauses at the current position. Inspect the marker or one of the rules on either side of it. Together they always occupy 48 columns.

![Sideband playing Tidal Light with the playhead between two runs of rule glyphs](web-music.png)

The browser and offline editions include *Tidal Light* (0:46), *Night Crossing* (0:35) and *Far From Shore* (0:56). The [synthesizer](../web/music.py) generates the music from original scores without external samples. It measures 25 fixed frequency bands from 40 Hz to 6 kHz at 24 frames per second. Each character connects two neighboring bands. Ten heights per band give 100 possible combinations. The browser uses the playback time to select a frame. Pausing freezes the spectrum, and seeking updates it immediately. The progress line alone shows how far the track has played. The [CC0 dedication](../web/site/music/NOTICE.txt) covers the music. The native terminal player remains a silent preview.

## Agents

In [Agents](https://litomore.github.io/terminal-font-aware-cell-widths/#agents), select an activity chart in Relay. Each chart spans ten columns. Compare it with the horizontal rules, junctions and individual progress marks. The console shows a sample release run with static data.

## Starfall

![The Starfall glyph map in the browser, with a ten-column engine character selected](web.png)

Select [Full scene](https://litomore.github.io/terminal-font-aware-cell-widths/#fleet) to inspect a frozen frame, including the fighter, missiles, score and both bosses. The fighter uses four 13-column characters. Select [Glyph map](https://litomore.github.io/terminal-font-aware-cell-widths/#starfall) for a closer look at Sun Eater.

Try row 9 on the left engine. **Online**, **Damaged** and **Offline** show U+E47D, U+E489 and U+E495. They all occupy columns 5 through 14. Press **E** to cycle through these previews. Previewing damage leaves the game state intact.

Select [Play game](https://litomore.github.io/terminal-font-aware-cell-widths/#play). Move with **A** and **D** or the arrow keys, and fire with **Space**. On a touch screen, use the buttons below the game. Two hits to the engine stop the ship. Eight shots to the diamond core win the fight. Press **P** to pause, **R** to reset or **B** to switch bosses. Press **G** to inspect Sun Eater. Returning to the game leaves a paused fight paused.

## Query

Choose [Query](https://litomore.github.io/terminal-font-aware-cell-widths/#query) to simulate the [Glyph Width Query](GLYPH_WIDTH_QUERY.md) on a 19-column field. The coral bar shows where a local estimate places the edge. The mint bar uses the measured width. Select a row, then choose **Move back**, **Delete** or **Redraw**. For AMD, compare the effect of budgeting one column with the seven returned by the simulation.

Expand **Simulated XTGETTCAP batch** for the decoded request and result, including a 64-column Starfall hull character. The simulation uses one and two columns for the ASCII and CJK controls and measures the private-use outlines in WebAssembly. It models a one-cell local estimate for those private-use characters. The browser sends no escape sequences. Run `./demo.command --query` in the [patched fork](../CONTRIBUTING.md#inspect-or-reproduce-the-fork) to exercise actual terminal I/O and libc `wcwidth`.

## Width lab

In [Width lab](https://litomore.github.io/terminal-font-aware-cell-widths/#width), choose Go, AMD, AMG or the laurel divider. Changing the cell width or font size updates the measured ink width, allocated columns and padding. The diagram uses fixed magnification. Scroll horizontally to see the end of a long sample. The yellow line marks the cursor after the wide character. With 22 px cells at 36 px, Simple Icons Fit U+EA76 takes seven columns. Set **OSC 66 width** to 3 to see how explicit sizing takes precedence.

## Borders

In [Borders](https://litomore.github.io/terminal-font-aware-cell-widths/#borders), drag the slider or press **−** and **+** to change the span. Both ornaments share a fixed 84-column grid. The lower border stays one row high. At 64 columns its ends line up with the ornament above. Odd widths leave one extra blank cell on the right. Press **T** to switch styles. At 65 columns Candy uses two characters and Modular uses nine. **Copy border** copies the complete string.

Select [Glyph map](https://litomore.github.io/terminal-font-aware-cell-widths/#loom) to inspect the five bands of the ornament and compare 11, 23, 64, 65 and 66 columns. Select either half of the 65-column Candy border to copy just that character.

## Specimens

[Alignment](https://litomore.github.io/terminal-font-aware-cell-widths/#specimens) compares baseline, center and fill at a simulated 36 px font size with 22 × 49 px cells. The wordmarks use Simple Icons Caps for baseline and Simple Icons Grid for center and fill. Width lab uses the original Fit font at the same AMD and AMG code points. The frame keeps the same outlines across all three modes. Select its middle band to compare 15, 15 and 20 columns.

[Dividers](https://litomore.github.io/terminal-font-aware-cell-widths/#dividers) shows all nine Ornament Mono dividers from Facet to Horizon. Each divider is a single character.

## Open the offline playground

The same standalone HTML works on Windows, Linux and macOS. It includes WebAssembly, fonts, music and license notices. You can disconnect from the network after downloading it.

1. Sign in to GitHub and open [Tests](https://github.com/LitoMore/terminal-font-aware-cell-widths/actions/workflows/tests.yml) for automatic releases or [Publish WebAssembly Playground](https://github.com/LitoMore/terminal-font-aware-cell-widths/actions/workflows/pages.yml) for manual releases.
2. Select a successful run with a **terminal-font-aware-cell-widths-offline** artifact. Download and extract the ZIP, then open `index.html` in a browser with WebAssembly enabled.
3. Select **Width lab** and compare AMD's measured width with an explicit three-column override.

If there is no artifact yet or it has expired, [run Vite locally](../CONTRIBUTING.md#webassembly-playground-and-github-pages) or [build the offline edition](../CONTRIBUTING.md#build-the-web-and-offline-editions). Open `build/offline/index.html` after building. The local review package calls this same file `terminal-font-aware-cell-widths.html`.

## Sharing the playground

All demos share a canonical URL and one preview card. The [page metadata](../web/site/index.html) is available before JavaScript runs. Vite copies the [preview image](../web/site/public/social-preview.png) and [sitemap](../web/site/public/sitemap.xml) directly into the Pages build. When replacing the image, update its dimensions and alternative text in the page metadata. The offline edition remains a single HTML file.

## What runs in the browser

The [Rust module](../web/src/lib.rs) reads actual font outlines, rounds ink widths up to whole columns, calculates the centering inset and runs the game. The [browser code](../web/site/font.js) draws the outlines on Canvas. At build time the [scene exporter](../web/scenes.py) records Unicode text, colors and positions from the native gallery. The [browser layout](../web/site/scenes.js) measures custom glyphs independently and uses the same boundaries for drawing and selection. Ordinary labels use the browser's monospace font at one column per character.

The [build script](../web/build.py) embeds five Prompt Symbols glyphs and a Simple Icons Fit subset containing Ubuntu and the eight icons shared with Code 7. The browser draws the slanted separators directly on Canvas.

The Kitty views simulate the terminal width policy. Width lab models explicit widths. The browser does not launch Kitty or a shell. Test font hinting, selection and terminal behavior in the corresponding native demo.

See [Contributing](../CONTRIBUTING.md#webassembly-playground-and-github-pages) for Vite development, static hosting and offline packaging.
