# Font-aware layout in Ratatui

[Run the widget in WebAssembly](https://litomore.github.io/terminal-font-aware-cell-widths/#ratatui). Both **Font-Aware** and **Font-Provided** choose a column count before the same [`Mark` widget](../ratatui/src/lib.rs) draws the icon. The layout uses that count to place the next character. Ratatui’s `ForcedWidth` uses it to keep buffer updates from overwriting the icon’s remaining cells.

## Compare the four modes

With AMG selected, set the size to 36 px and the cell width to 22 px. The first letter A occupies column 1.

| Mode | Width calculation | Columns occupied | B starts at |
| --- | --- | ---: | ---: |
| Font-Aware · Simple Icons Fit | Round 364.32 px ÷ 22 px up | 17 | 19 |
| Font-Aware · Simple Icons Code 7 | Round 126 px ÷ 22 px up | 6 | 8 |
| Font-Provided | Code 7 advance of 4,200 units ÷ 600 units per column | 7 | 9 |
| Fixed · 2 | Reserve two cells for the Code 7 outline | 2 | 4 |
| Plain text | Write the three ASCII letters AMG | 3 | 5 |

**Font-Aware** measures the horizontal extent of the glyph outline, excluding blank side bearings. The [WebAssembly adapter](../web/src/tui.rs) scales the outline to pixels before hinting. A native renderer can round differently. This approach gives wide logos room to keep their height, but changing the font, size or cell width can move the following text.

**Font-Provided** uses the horizontal advance recorded in Code 7. Each half em suggests one column in this particular font. That keeps the layout stable as the artwork changes size. The trade-off is that the application needs to know the font’s convention, and the reserved space can exceed the visible ink. With Code 7 selected, switch between the two modes to see B move by one column even though the font stays the same.

**Fixed · 2** scales the icon down when necessary. **Plain text** works without an icon font.

## Why seven columns?

There are two independent reasons for the number seven in the native demo.

| Layer | What sets the width? |
| --- | --- |
| Font | [Simple Icons Code 7](../ratatui/code7.ttf) assigns one to seven columns per icon. The sample loader checks that range. A different font could suggest more columns if the reader supported its convention. |
| Terminal | [Kitty’s OSC 66 specification](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/#the-escape-code) defines explicit widths `w=1` through `w=7`. With `w=0`, the terminal determines the width. A scale of `s=2` doubles the width but also takes two rows. |

The seven-column limit applies to either strategy when requesting an explicit width on one row. Ratatui can track wider spans. The browser demo uses Canvas and supports up to 64 columns per icon. The [patched Kitty prototype](PROPOSAL.md#beyond-seven-columns) can also allocate wider spans when it measures ordinary text internally. It leaves OSC 66 unchanged.

### Proposed Font-Aware mode for stock Kitty

The native example currently offers Font-Provided, Fixed · 2 and Plain text. An application with reliable font and cell measurements could also use Font-Aware with stock Kitty. For a positive ink width and cell width in pixels, calculate the span **before layout**.

```text
measured = ceil(ink_width / cell_width)
columns  = clamp(measured, 1, 7)
```

For Simple Icons Fit at the settings above, AMG measures 17 columns. Reserve seven, set `ForcedWidth` to seven and send the glyph with `w=7`. B then starts in column 9. Capping only the outgoing escape sequence would leave B in column 19 in the application’s layout. Fitting the wordmark into seven cells may shrink it. A six-column measurement would pass through unchanged.

The cap solves the protocol constraint. The application still needs the font face, rendering size and cell width to predict the visible result. As [Kitty’s maintainer pointed out](https://github.com/kovidgoyal/kitty/issues/11160#issuecomment-7977884349), a remote application may have no access to the display font. When both ends agree on Code 7, the application can use its suggested widths without knowing the terminal’s pixel dimensions. If the icon font or OSC 66 support is uncertain, use plain text.

## Follow a redraw

1. Select AMG and press **Reset** to restore Font-Aware, Simple Icons Fit, 36 px and 22 px cells.
2. Switch to Go. Ratatui writes the Go scalar at column 2, B at column 7 and a space at column 19. The dots mark those three writes.
3. Select **Redraw**. Comparing identical buffers produces no cell writes.
4. Select AMG, increase the font size to 60 px and reduce cell width to 10 px. B now starts in column 63. Switch to **Font-Provided** and the previous B is cleared.

The [WebAssembly adapter](../web/src/tui.rs) keeps a 66-cell row for A, a span of up to 64 cells and B. The preview shows the part containing the new row and any erased suffix. Canvas repaints when display settings change, even if the character and cell count stay the same. The dots reflect Ratatui’s buffer diff only.

## Ratatui in stock Kitty

Run `./demo.command --ratatui` with Rust and Kitty on macOS or Linux. The launcher registers [eight Code 7 icons](../ratatui/code7.ttf) for one window. This path uses OSC 66 to request an explicit width of one to seven cells. Only the graphical example supports the 17-cell single-row AMG.

![The native Ratatui example in stock Kitty. A single Go icon occupies five columns between A and B.](ratatui.png)

The native keys are **←** and **→** for the icon, **F** for the font’s recommendation, **2** for two cells, **T** for plain text and **Q** to exit.


## Use the widget

The local [ratatui-cell-widths crate](../ratatui/Cargo.toml) uses `ratatui-core` 0.1.2. From a sibling Rust crate, add the following dependencies.

```toml
[dependencies]
ratatui-cell-widths = { path = "../ratatui" }
ratatui-core = "=0.1.2"
```

For a graphical renderer, pass the measured span to `icon.graphical(width)` as a `NonZeroU16`. It stores one Unicode scalar with the specified width. Render that scalar using the same face and scale used for measurement. A standard terminal cannot infer this span from the scalar alone.

For a terminal, use `icon.widget(mode)` with a Code 7 width or plain text. Reserve the same width for the widget and the following text. This example uses zero-based coordinates inside a Ratatui buffer.

```rust
use ratatui_cell_widths::{Icon, Mode};
use ratatui_core::{buffer::Buffer, layout::Rect, widgets::Widget};

fn status(buf: &mut Buffer, area: Rect, icons_enabled: bool) {
    let go = Icon::sample(4).unwrap();
    let mode = if icons_enabled { Mode::Recommended } else { Mode::Text };
    let width = go.width(mode);
    if area.height > 0 && area.width > width {
        go.widget(mode).render(Rect::new(area.x, area.y, width, 1), buf);
        buf[(area.x + width, area.y)].set_char('B');
    }
}
```

Use a fresh frame and reserve the whole span. The widget skips a clipped icon. Ratatui’s [ForcedWidth](https://docs.rs/ratatui-core/0.1.2/ratatui_core/buffer/enum.CellDiffOption.html) keeps the diff from writing over the trailing cells. An ordinary span or paragraph still computes its own Unicode width. Putting an escape sequence in a paragraph can break wrapping and alignment.

## Terminal requirements

The example defaults to text when run directly. The Kitty launcher explicitly enables OSC 66. To enable it elsewhere, verify that the display uses the matching private-use font and that every terminal or multiplexer in the path handles explicit widths. [Kitty documents a cursor position probe](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/#detecting-if-the-terminal-supports-this-protocol) for that capability. The widget does not probe the terminal or detect the installed font. A terminal that ignores OSC 66 can discard the icon along with the sequence.

The [Code 7 subset](../ratatui/code7.ttf) comes from [Simple Icons Code 7 based on Simple Icons 16.41.0](https://github.com/LitoMore/terminal-font-provided-cell-widths/tree/08f923c6df596b279730671a04f08a49744e4d29). Code 7 scales very wide marks such as AMG down to fit when the font is built.

See [the WebAssembly guide](WEB.md#ratatui-in-webassembly) for browser behavior and [Contributing](../CONTRIBUTING.md#ratatui) for the builds and tests.
