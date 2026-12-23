# Glyph Width Query

**Experimental protocol · v1 implemented in the local Kitty fork**

An application can ask how many cells an isolated character would occupy before reserving space for it. Both ends still count integer columns. The application sends Unicode scalar values and receives widths, with no font files, DPI calculation or fallback selection on the application side.

[Draft RFC](PROPOSAL.md#application-layout-and-glyph-width-query) · [Kitty patch](../patches/04-glyph-width-query.patch) · [Python client](../demo/glyph_width.py) · [Browser simulation](https://litomore.github.io/terminal-font-aware-cell-widths/#query)

## What other terminals can reuse

The [shared behavior](PROPOSAL.md#proposed-behavior) is a read-only question about a future write. Given a list of isolated scalars, return the same cell counts the terminal would allocate for them under the current settings. The caller can use those counts without knowing which font engine or screen representation produced them.

The [wire format](#wire-format) below describes the Kitty experiment. The `kitty-query-` prefix, the 64-item batch limit and the 64-cell maximum are local choices. Another implementation can test the same behavior through its own query facility. For one client to work across terminals without adapters, implementations would also need to agree on discovery, request and reply encoding, limits and error handling. No common protocol identifier has been assigned.

## Try the live comparison

After [building the fork with the query patch](../CONTRIBUTING.md#inspect-or-reproduce-the-fork), run `./demo.command --query` in a graphical session. The window uses Simple Icons Fit, Ornament Mono, Ornament Grid and Starfall Mono with the demo's opt-in ranges. It needs at least 84 columns and 25 rows.

![Local padding drifts right while queried padding lines up. Redrawing at the local offset erases AMD.](query.png)

Both tables print the same characters. To reserve 19 columns the application appends `19 - width` spaces before a vertical bar. It gets the left width from libc and the right width from the terminal. AMD takes seven cells here. With a local estimate of one, the extra six spaces push the bar six columns too far right.

Press **1–8** to select a row. Each edit starts from `A<glyph>END`. Try **8** for the Go logo from the [prompt demo](WEB.md#go-in-a-shell-prompt) or **3** for the AMD example below.

| Key | Operation | One-cell estimate | Seven-cell answer |
| --- | --- | --- | --- |
| **B** | Move left from the end with CUB | Four columns land inside AMD | Ten columns reach the first cell of AMD |
| **D** | Delete from the start of AMD with DCH | One column leaves a six-cell gap | Seven columns move END next to A |
| **R** | Redraw END using CHA | Writing NEW inside AMD erases the wordmark | NEW replaces just END |
| **V** | Verify using cursor position reports | Prints each sample on a scratch line | Compares actual advances with the batch and checks a three-cell OSC 66 override |
| **Space** | Refresh | Recomputes local widths | Sends a fresh batch |
| **Q** | Quit | Restores the previous screen and tty settings | |

The query itself has no drawing side effects. **V** deliberately prints characters for an independent check. It uses the alternate screen and clears its scratch line. The demo also refreshes on changes to the grid dimensions. Use **Space** after changing fonts or display scale if the dimensions stay the same.

## Why XTGETTCAP

| Mechanism | What it tells the application | Fit for preflight |
| --- | --- | --- |
| [Cursor position reports](https://vt100.net/docs/vt510-rm/CPR.html) | Current row and column | A difference requires an intervening write. Wrapping, scrolling and the pending-wrap state complicate the result. Restoring a cursor does not undo overwritten text. |
| [OSC 66](https://sw.kovidgoyal.net/kitty/text-sizing-protocol/) | The application sets geometry for a particular write | Useful when the application already knows the desired span. It does not return a measurement. |
| [Kitty terminal queries](https://sw.kovidgoyal.net/kitty/kittens/query_terminal/) | Existing keys expose properties such as the font name, size and DPI | These properties alone do not resolve the selected face, per-range settings and cell rounding. |
| [XTGETTCAP](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) | A DCS request carries a hex-encoded key and receives a keyed reply | Reuse Kitty's parser, response framing and `kitty-query-` namespace. One parameterized key holds a batch. |

A parameterized capability is experimental. The stock query kitten has a fixed list of keys and does not expose this operation. The prototype uses the underlying transport directly. No changes to the VT parser, CPR, OSC 66, terminfo database or remote-control permissions are needed.

## Wire format

Use 7-bit DCS (`ESC P`) and ST (`ESC \`). Here `hex` means two lowercase hex digits per ASCII byte. Brackets in the following table denote substitutions and are never sent.

| Message | Bytes |
| --- | --- |
| Request | `ESC P + q <hex(key)> ESC \` |
| Success | `ESC P 1 + r <hex(key)> = <hex(value)> ESC \` |
| Rejection in this fork | `ESC P 0 + r <hex(key)> ESC \` |

Spaces above separate fields for readability. The reply echoes the original encoded key. The decoded ASCII forms are as follows.

```text
probe    kitty-query-glyph_width
value    1

key      kitty-query-glyph_width:1:c0ffee00:41,4e2d,ea76,ea7a,e104,e2f4,e20c,e400
value    1,2,7,17,19,11,16,64
```

- The bare key probes the supported version. It says nothing about whether automatic width is enabled. A successful v1 measurement doubles as a capability check, avoiding a second round trip.
- The batch key contains version `1`, eight lowercase hex digits chosen by the caller and 1–64 comma-separated scalar values. Each scalar uses 1–6 lowercase hex digits without a prefix. The request identifier distinguishes delayed replies. It provides no authentication.
- The longest decoded key is 482 bytes. At most one width key per DCS is evaluated. Subsequent width keys in the same DCS are rejected. Ordinary XTGETTCAP keys retain their usual behavior.
- Return one unsigned decimal count from 0 to 64 per item, in order, including duplicates. An unkeyed negative XTGETTCAP response also triggers local fallback in the client. A validly encoded key with an unknown version, invalid arguments, C0/C1 controls, DEL, a surrogate, an out-of-range value or a character rejected by Kitty fails as a whole. No partial list is returned.
- The example values come from the macOS reference configuration. The same request can return different results in another window. A batch covers isolated characters, never a shaped run or a sequence of edits.

## Measurement contract

Measure each scalar independently as if it started a fresh, empty row in the receiving screen's current character set and SGR style. Return the span of a new ordinary write, independent of the current horizontal position. A seven-cell glyph still reports seven with two columns left. Normal wrapping determines where it will be placed.

1. Preserve ordinary printable ASCII handling. For other characters use the same Unicode properties as the drawing loop.
2. Share `auto_width_for_char` with that loop. It checks eligibility and delegates to `measured_glyph_width`, including font selection, vertical placement and the current font group. A measured span is capped at the smaller of the window width and 64.
3. When measurement is unavailable or disabled, use Kitty's ordinary isolated-scalar rules. An unattached zero-width mark can have zero advance. A spacing mark can have its own width. An ordinary two-cell character discarded on a one-column screen returns zero. The result is not a prediction of ink overhang.
4. Return the values through the existing window callback. No character is drawn, no cursor or selection is moved, and no scrollback entry is created. Font lookup may warm internal caches.

For an explicit OSC 66 write, use the geometry the application requested. A query for U+EA76 can return seven while `OSC 66;w=3` occupies three, or six with scale two. CUB, CUF, CHA and DCH still count individual columns. Applications choose how many columns to move or delete.

## Python client

Run the following in an interactive POSIX process with this repository on the import path. The [reference implementation](../demo/glyph_width.py) uses only the standard library and the system C library.

```python
from demo.glyph_width import Terminal

terminal = Terminal(timeout=0.8)
widths = terminal.glyph_widths(["A", "中", "\uea76", "\uea7a"])
print(terminal.status, widths)
print(terminal.glyph_width("\uea76"))
```

`supports_glyph_width()` explicitly probes v1. The client deduplicates inputs within a call and restores order. It sends one request per 64 distinct scalars and validates the echoed key, count and range. The default wait is 350 ms per batch. Set it above the expected round-trip time on a slow link.

If either stream is not a tty, a multiplexer is detected, a reply times out, the terminal rejects the request or the keyed value is invalid, the entire call falls back to libc `wcwidth` under the current locale. Check `terminal.status == "query"` before relying on the result. A local value of −1 means the locale considers the character unprintable. The demo budgets at least one cell per fallback sample. A strict application can substitute plain text instead.

The synchronous client expects exclusive access to input and output on the same tty. It restores tty settings without flushing pending input. Consume `terminal.take_input()` to retrieve bytes read alongside a reply. An event-driven editor should route DCS replies through its own input parser, discard late replies by request ID and keep user input separate. Do not run a second tty reader alongside the editor.

## Consistency and limits

- **Layout lifetime.** Reuse results for one layout pass. Requery after resizing, zooming, moving displays, changing SGR style, reloading font settings or switching terminals. The client keeps no width cache across calls. A resize signal alone cannot detect every font change. A query and a later write are not atomic. Recompute and redraw after changes, retaining the actual spans of previously written cells until they are replaced.
- **SSH.** With an end-to-end PTY the remote application can measure the local terminal's fonts. Batching saves round trips. Neither SSH nor a terminal name guarantees support.
- **tmux and GNU screen.** The multiplexer owns another grid and may intercept or cache queries. The client skips common multiplexer environments by default. Passing an outer terminal's reply through cannot ensure agreement with the inner grid. Use `allow_mux=True` only to test a known end-to-end implementation.
- **Headless use.** This patch targets Kitty's graphical screen. The Go headless terminal and unrelated emulators do not gain this capability. A redirected process emits no query.
- **Scope.** Unmodified applications still use their own estimates. Combining sequences, ligatures, emoji variation selectors and contextual shaping can change the outcome after a base character. The API does not sum a string into a grapheme-aware width. Limit opt-in ranges accordingly.
- **Open questions.** A future design could add a layout generation identifier, application-scoped opt-in or automatic measurement for selected OSC 66 writes. None are enabled by this experiment. Upstream review should also consider font fingerprinting and the cost of repeated fallback searches.
