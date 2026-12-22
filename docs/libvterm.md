# Termore · libvterm proof of concept

Termore is the early macOS proof of concept for [Font-Aware Cell Widths for Terminals](../README.md). It runs independently of the Kitty fork used to evaluate the [draft RFC](PROPOSAL.md). It uses AppKit, Core Text, a local zsh session and a modified libvterm. It still uses the original Simple Icons Fit face.

![Termore's grid inspector showing the AMD wordmark across seven columns](preview.png)

## Run

On macOS 14 or later with Xcode or Command Line Tools, run `make run` from the workspace root. `make` builds and ad hoc signs `build/Termore.app`. Run `make test` from a graphical login session for the buffer, rendering, selection and PTY tests. The tests write `build/preview.png`. No network connection is needed for this application.

Press **⌘G** to show the grid and run the following command.

```sh
printf 'A\uEA76B\n'
```

Click inside AMD to inspect all seven cells. **⌘C** copies one U+EA76. **⌘O** opens a local OTF or TTF in a new window. Menlo handles ASCII and the chosen face gets priority for other characters before system fallback. **⌘N** opens another window with the original font. Each session starts zsh with `-f -i`.

## Implementation

- [Glyphs.m](../Sources/Glyphs.m) caches Core Text lines and takes the larger of advance and visible width. It divides by the Menlo cell width, rounds up and centers the visible outline. At 20 pt, AMD measures about 83.83 pt against a 12.04 pt cell. A glyph wider than a whole row scales down.
- [state.c](../Vendor/libvterm/src/state.c) calls a width callback before wrapping or inserting. A heuristic handles common zsh relative cursor movements during bracketed paste mode on the main screen. Programs with their own width calculations may still disagree.
- [screen.c](../Vendor/libvterm/src/screen.c) uses continuation cells and clears a whole glyph when it is partially overwritten. [Terminal.m](../Sources/Terminal.m) expands selections and skips continuations on copy. [TerminalView.m](../Sources/TerminalView.m) draws the grid and inspector. [Shell.m](../Sources/Shell.m) manages the PTY.
- [Tests](../Tests/main.m) cover cursor reports, insertion, overwrite, wrapping, narrowing, reverse selection, clipboard text and ink centering. Narrowing a window clears glyphs clipped by the right edge. Complex emoji, contextual ligatures and bidirectional text have limited support.

The vendored [libvterm 0.3.3 snapshot](https://github.com/neovim/libvterm/tree/934bc2fbf21800ac3458a499df8820ca5fb45fd3) retains its [MIT license](../Vendor/libvterm/LICENSE). Changes are confined to `include/vterm.h`, `src/vterm_internal.h`, `src/state.c` and `src/screen.c`. Build against the included headers and sources because `VTermScreenCell.width` was widened from char to int.
