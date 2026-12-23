# Font-Aware Cell Widths for Terminals

**Draft proposal · Kitty prototype** · [Kitty discussion](https://github.com/kovidgoyal/kitty/issues/11160) · [Kitty reference implementation](#kitty-reference-implementation) · [Interactive simulation](https://litomore.github.io/terminal-font-aware-cell-widths/#width)

This draft covers terminal-side measurement and a width query. The [Ratatui experiments](RATATUI.md) explore application-side measurement in WebAssembly and font-provided widths with OSC 66 in stock Kitty. The [proposed seven-column mode](RATATUI.md#proposed-font-aware-mode-for-stock-kitty) explains how an application with access to display metrics could send measured widths through the existing protocol.

How can a terminal and an application agree on the space a character occupies when its width depends on the display font?

Consider a wordmark whose ink spans 6.3 cells. The terminal reserves seven columns and centers the glyph. A table formatter needs just one number, seven, to place the next column. It can ask the terminal for that number even when it runs on another machine and has no access to the display font.

The proposal has two parts. **Font-aware allocation** lets the terminal assign an integer span to an eligible character. **Glyph Width Query** lets an application obtain that span before writing. The Kitty fork demonstrates both. The design leaves the choice of renderer, cell storage and query transport to implementers.

## Proposed behavior

### Allocate whole cells

1. Leave automatic measurement off by default. Let users opt in selected characters or ranges independently of font selection. Start with individual printable base characters, especially private-use symbols. Keep the terminal's existing rules for other text.
2. Resolve the face and style that would actually draw the character. Measure the horizontal extent of the visible ink at the intended rendering scale. Exclude blank side bearings. If the glyph, ink or display metrics are unavailable, follow the terminal's ordinary width policy.
3. For positive ink and cell widths, compute `min(grid_columns, implementation_limit, ceil(ink_width / cell_width))`. Use the same units for both measurements. Center the ink horizontally in the allocated span. If a limit reduces the span, fit the glyph inside it.
4. Place the entire span as one character. With wrapping enabled, move it to the next line if the remaining space is insufficient. Advance by its allocated width. Keep the span with the stored character so that selection, copying, deletion and overwrite agree on its boundaries. A selection inside the glyph copies its original text once.
5. Preserve explicit widths supplied by an application wherever supported. Preserve the meaning of column-based cursor motion. Moving left one column can still land inside a multi-column character.

### Application layout and Glyph Width Query

A query asks how many columns a new ordinary write would occupy at the start of an empty row, using the receiving terminal's current grid, style and font settings. The answer is independent of the space remaining on the current line. A batch returns one integer per input scalar in order. The query must leave the visible screen, cursor, selection and scrollback unchanged.

For a 19-column field, the application prints the glyph followed by `19 - width` spaces. A local estimate of one adds 18 spaces after a seven-cell wordmark, pushing the next column six places to the right. The queried value gives 12 spaces and puts the divider exactly at the field boundary.

Two terminals can legitimately return different widths for the same code point. The invariant is local to each terminal. Under unchanged conditions, its reply must equal the span it assigns on output. A character with a seven-cell span still reports seven when only four columns remain. The application accounts for wrapping separately.

Applications should detect support, bound the wait for a reply and fall back to local estimates or plain text if necessary. Reuse widths within one layout pass. Refresh them after changes to fonts, DPI, style, grid size or configuration. A query and a later write are separate operations. A multiplexer that maintains its own grid must account for the same spans. Unmodified applications can still disagree with the terminal.

### Implementing this in another terminal

| Area | Implementation check |
| --- | --- |
| Font resolution | Does the query use the same fallback face, scale, style and rounding as a write? |
| Screen storage | Can the screen represent an arbitrary supported span, locate its first cell from any covered column and recover the original scalar? |
| Editing | Do wrapping, partial selection, copying, deletion and redraw still work for a glyph wider than two cells? |
| Application API | Can a caller discover support, batch measurements and recognize unsupported or stale replies? |
| Verification | Under unchanged settings, compare a query with the advance on a fresh row with spare room. Repeat with measurement disabled, a different font, a narrow window and an explicit override if supported. |

A terminal can use its own data structures and configuration syntax. The experiment uses a Kitty-specific query key. Cross-terminal wire compatibility would require agreement on a shared identifier, versioning, limits and failure responses. This draft proposes behavior and provides one working implementation. It does not claim adoption by other terminals.

## Prior Art and Related Discussions

In [Kitty #1029](https://github.com/kovidgoyal/kitty/issues/1029#issuecomment-425067864), blueyed considered a font-aware `wcwidth` and [reported a glyph spanning four or five cells](https://github.com/kovidgoyal/kitty/issues/1029#issuecomment-425068089). Their [urxvt patch](https://github.com/kovidgoyal/kitty/issues/1029#issuecomment-425084680) used trailing spaces to make room for wide glyphs. Kitty can also draw a private-use symbol into a following space while advancing the cursor by one cell for the symbol, as [Discussion #6669](https://github.com/kovidgoyal/kitty/discussions/6669) explains. In the AMD example above, the next character is `B`, so there is no space to borrow.

The [maintainer's objection](https://github.com/kovidgoyal/kitty/issues/1029#issuecomment-425071657) applies to this prototype too. An application using a one-column width for U+EA76 predicts that `B` starts in column 3. Kitty puts it in column 9. A shell line editor that redraws from column 3 can overwrite the wordmark. Opting in for a narrow range limits which characters can cause this mismatch. Even a private-use-only policy cannot guarantee that applications and the terminal agree.

[Kitty's text sizing RFC](https://github.com/kovidgoyal/kitty/issues/8226) gives applications control over the width of each occurrence. The [Glyph Protocol discussion](https://github.com/kovidgoyal/kitty/issues/10872#issuecomment-6976005883) explains why that matters when the same icon appears in different layouts. [Santhosh Thottingal's experiment](https://thottingal.in/blog/2026/03/22/complex-scripts-in-terminal/) uses HarfBuzz to measure a shaped cluster's advance relative to the advance of `0`, rounds up and emits OSC 66. The Kitty prototype measures a single glyph's ink against the actual cell width when printing ordinary text. Explicit OSC 66 widths still take precedence.

## Kitty reference implementation

The prototype uses Kitty's Multicell representation and the opt-in `auto_glyph_width` configuration. The [query experiment](GLYPH_WIDTH_QUERY.md) reuses [Kitty's XTGETTCAP transport](https://sw.kovidgoyal.net/kitty/kittens/query_terminal/) with one parameterized key. Each request accepts up to 64 scalars. Separately, the current cell representation limits each measured glyph to 64 columns.

### Reproduce the wordmark example

In Simple Icons Fit 16.41.0, U+EA76 is the AMD wordmark. Print it between two letters.

```sh
printf 'A\uEA76B\n'
```

A terminal can allow extra ink to spill into blank cells, but that leaves the next letter, cursor and selection tied to the original character width. With Menlo at 18 pt, 144 dpi and a cell width of 22 pixels, this wordmark needs seven columns. In the prototype, A occupies column 1, AMD occupies columns 2 through 8, B occupies column 9 and a cursor position report returns column 10. A selection inside the wordmark covers all seven columns and copies U+EA76 once.

In the patched Kitty build, make Simple Icons Fit available and use these settings.

```conf
symbol_map U+EA76 Simple Icons Fit
auto_glyph_width U+EA76
```

Explicit [OSC 66](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/) writes retain their width, scaling and partial-draw behavior. For example, `printf '\033]66;w=3;\uEA76\a'` occupies three cells even when an ordinary write takes seven. A request with width three and scale two occupies six columns. Copy and ANSI extraction preserve the original character without synthesizing OSC 66 for automatically measured spans.

### Query results

| Input | Typical local estimate | Query and observed advance in the demo |
| --- | ---: | ---: |
| A | 1 | 1 |
| 中 | 2 | 2 |
| AMD, U+EA76 | 1 | 7 |
| AMG, U+EA7A | 1 | 17 |
| Candy border, U+E2F4 | 1 | 11 |
| Starfall hull, U+E400 | 1 | 64 |

The [live comparison](query.png) measures Simple Icons Fit with the gallery's 1:2 grid on macOS. The [client](../demo/glyph_width.py) makes one round trip for eight samples. Its results matched the cursor advances for all eight, including the 19-cell laurel and 16-cell rule. The explicit three-cell AMD override still advanced by three.

The [query patch](../patches/04-glyph-width-query.patch) factors the automatic-width decision out of the write loop. Both paths call the same function with the current screen, font group and style. The query returns the width of a new write on an empty row, without testing it by drawing. It neither reflows existing cells nor changes column-based cursor motion. Applications must discard stale measurements when display conditions change. No query can synchronize an unmodified editor or an intervening multiplexer by itself.

### Implementation

The prototype targets [Kitty 2db6238](https://github.com/kovidgoyal/kitty/tree/2db6238af56fe81f1bc26cc5df39a92b97ebeb17). The [base patch](../patches/terminal-font-aware-cell-widths.patch) implements automatic sizing and alignment. The [query patch](../patches/04-glyph-width-query.patch) applies on top. The font assets, launcher and specimen live outside both patches.

1. Coalesce ranges when loading font data. Keep the ASCII fast path intact. Stop a batched non-ASCII run only at a character that needs the scalar path.
2. Resolve the face with `font_for_cell` and use the backend's existing `get_glyph_width`. Pass a successful measurement directly to `handle_fixed_width_multicell_command`. No escape sequence is inserted into the input stream.
3. Use the existing multicell placement, wrap, overwrite, selection and continuation logic. Decode the span for width queries, shaping and cache keys. Give each measured glyph its own render run and alignment key so it cannot borrow neighboring spaces. Center the alpha bounds on the sprite canvas.
4. Keep the change local to the graphical screen. The headless Go terminal has no display font group. It continues to interpret the original text with its existing rules. A remote application that needs portable geometry can still supply explicit sizing.

### Beyond seven columns

The current three-bit width field fits 1 through 7. Increasing it also expands the horizontal offset field, which is derived from width and scale. Growing both by one bit would consume two more bits in a packed 12-byte CPUCell. Further increases put pressure on the style index. A side table would avoid that trade-off but would need lifetime and lookup rules across history, reflow and copies.

The prototype takes advantage of an invariant. A stored multicell character already has a positive resolved width, including when OSC 66 asks for natural width. The combination `is_multicell && width == 0` can therefore identify a measured character. It always has scale one and no fractional scale. Its two four-bit subscale fields store the low and high portions of the measured span. Helpers hide the tag and the renderer clears those fields when constructing the render run. The public OSC 66 width and the size of CPUCell stay unchanged.

The six-bit horizontal offset represents positions 0 through 63. The scratch line for split glyphs also holds 64 cells. Both constraints support a 64-column cap. Compile-time checks enforce the available storage. A larger cap would also need a wider offset and an audit of split rendering. The tag is an internal prototype choice that merits review wherever raw cell fields are accessed.

### Evidence

The demo uses live cursor position reports. The integration checks also inspect the parser, screen, selection text and rendered sprite pixels on macOS.

| Input at 144 dpi | Columns | Horizontal padding in pixels |
| --- | ---: | ---: |
| Simple Icons Fit U+EA76 | 7 | 1 / 2 |
| Simple Icons Caps U+EA76 | 6 | 10 / 11 |
| Simple Icons Fit U+EA7A (AMG) | 17 | 4 / 5 |
| Simple Icons Caps U+EA7A (AMG) | 13 | 10 / 10 |
| Simple Icons Grid U+E121 (AMG, center) | 17 | 4 / 4 |
| Simple Icons Grid U+E123 (AMG, fill) | 23 | 5 / 5 |
| Ornament Mono U+E108 (center) | 47 | 7 / 7 |
| Ornament Mono U+E108 at half cell width | 64 | 0 / 0 |

The Fit and Caps wordmark faces share code points. The Caps subset scales the original marks to Menlo's capital height. Its AMD glyph is 6258 design units wide at 2048 units per em. At 36 pixels per em that is 110.00390625 pixels, just over five 22-pixel cells. Strict ceiling explains the sixth cell.

The in-tree test uses an existing DejaVu Sans Mono fixture with a narrow grid. It exercises spans above seven without adding font assets to Kitty. External tests cover both wordmark faces, nine ornaments, reverse and partial selections, ANSI and plain copies, overwrite, wrapping, mixed text, explicit scaling and the cap.

### Vertical placement experiment

The first RFC can ship with baseline placement alone. A follow-up experiment adds `glyph_vertical_alignment` for measured characters. It defaults to the existing baseline. A centered single outline uses its ink midpoint. A full-height outline maps the font ascent and descent to the cell edges, including added line spacing. Its width uses the same uniform scale before rounding to columns. The window and 64-column cap can reduce that scale. Unsupported outlines and multi-glyph runs fall back to the ordinary renderer. Explicit OSC 66 sizing bypasses both policies.

The [comparison](alignment.png) uses aliases of the same three Ornament Mono glyphs. Their common horizontal span is 8.7 em and the design height is one em. At 22 pixels per cell, the full-height frame occupies 17, 20 and 25 columns with line heights of 41, 49 and 62 pixels. Both row joins have matching alpha values across the full width at each size. This test also checks that the crown and base retain their outside margins.

## Compatibility and review questions

### For terminal and application authors

- What discovery and invalidation mechanisms would allow one application to query different terminals reliably?
- How should a multiplexer handle clients with different fonts or window sizes attached to the same session?
- Should the first version accept only private-use ranges? How should users scope the setting when a multiplexer or remote application tracks its own grid?
- Should applications be able to opt in for the lifetime of a session, or request automatic allocation for specific OSC 66 writes? Both are future research directions.
- The first base character determines the span. Later variation selectors, complex emoji sequences, ligatures and contextual shaping may change the ink. Should the initial scope exclude more character classes?

### For Kitty maintainers

- Would Kitty accept opt-in allocation for selected symbols and a separately reviewable [XTGETTCAP query](GLYPH_WIDTH_QUERY.md#wire-format)? Should the reply carry a layout generation identifier?
- The prototype measures at write time. Before merging, benchmark repeated symbols and ordinary text with the feature off and on. Consider caching per font group, face, glyph and cell metrics if measurements dominate.
- Verify the FreeType backend on Linux, especially hinting, overhangs and color glyphs. Audit bidirectional text, split cells, scrollback reflow and font changes at different display scales.
- Is the zero-width tag acceptable, or should the first patch keep a seven-column cap and handle a wider representation in a separate review?
