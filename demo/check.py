"""Integration checks using the real parser, bundled faces and kitty's sprite renderer."""

import itertools
import sys
from array import array
from pathlib import Path
from unittest import TestCase

from kitty.config import load_config
from kitty.fast_data_types import (
    Screen,
    add_font_file,
    create_test_font_group,
    set_options,
    sprite_idx_to_pos,
    test_render_line,
)
from kitty.fonts.render import set_font_family, setup_for_testing
from kitty_tests.base import parse_bytes

root = Path(__file__).resolve().parents[1]
amd = "\uea76"
# kitty +launch runs optimized Python, which removes bare assert statements.
test = TestCase()


def screen(text, cols=100):
    s = Screen(None, 4, cols)
    parse_bytes(s, text.encode())
    return s


def sprite_position(index, cw, ch):
    # The test limit is in pixels. Convert it to atlas slots as fonts.c does.
    # A 64-column character can straddle two different rows of the atlas.
    size = setup_for_testing.xnum
    return sprite_idx_to_pos(
        index, min(65535, size // cw), min(65535, size // (ch + 1))
    )


def ink_bounds(sprites, line, start, count, cw, ch):
    xs, ys = set(), set()
    for i in range(count):
        key = sprite_position(line.sprite_at(start + i), cw, ch)
        for j, pixel in enumerate(array("I", sprites[key])[: cw * ch]):
            if pixel & 255:
                xs.add(i * cw + j % cw)
                ys.add(j // cw)
    return min(xs), max(xs), min(ys), max(ys)


def check(sprites, cw, ch, cp, compare_caps=False):
    glyph = chr(cp)
    s = screen(f"H{glyph}B")
    line = s.line(0)
    n = line.width(1)
    if hasattr(s, "glyph_width"):
        test.assertEqual(s.glyph_width(glyph), n)
    test.assertTrue(1 < n <= 64)
    test.assertEqual(s.cursor.x, n + 2)
    test.assertEqual(line.width(n + 1), 1)
    test.assertEqual(str(line), f"H{glyph}B")
    test.assertTrue(all(line.width(i) == 0 for i in range(2, n + 1)))
    for x, y in ((n // 2, n // 2 + 1), (n, 1)):
        s.start_selection(x, 0, False, 0, x < y)
        s.update_selection(y, 0, x > y)
        test.assertEqual(sum(s.current_selections()), n)
        for ansi in (False, True):
            test.assertEqual("".join(s.text_for_selection(ansi, False)), glyph)
    test_render_line(line)
    left, xmax, top, bottom = ink_bounds(sprites, line, 1, n, cw, ch)
    right = n * cw - xmax - 1
    test.assertLessEqual(abs(left - right), 1)
    if n < 64:
        test.assertGreaterEqual(xmax - left + 1, (n - 1) * cw)
    if compare_caps:
        _, _, h_top, h_bottom = ink_bounds(sprites, line, 0, 1, cw, ch)
        test.assertAlmostEqual(top, h_top, delta=1)
        test.assertAlmostEqual(bottom, h_bottom, delta=1)
    wrapped = screen("abc" + glyph + "!", n + 2)
    test.assertEqual((wrapped.cursor.x, wrapped.cursor.y), (n + 1, 1))
    test.assertEqual(str(wrapped.line(1)), glyph + "!")
    test.assertEqual(str(wrapped.line(0)), "abc")
    test.assertEqual(screen(glyph * 2 + "X", 150).cursor.x, 2 * n + 1)
    s.cursor_position(1, n)
    s.draw("x")
    test.assertNotIn(glyph, str(s.line(0)))
    print(
        f"U+{cp:04X}  {n:2d} cells   padding {left:2d}/{right:2d} px   rows {top}-{bottom}"
    )
    return n


def edge(sprites, line, y, cw):
    result = []
    for x in range(line.width(0)):
        key = sprite_idx_to_pos(
            line.sprite_at(x), setup_for_testing.xnum, setup_for_testing.ynum
        )
        result.extend(p & 255 for p in array("I", sprites[key])[y * cw : (y + 1) * cw])
    return result


def check_tiles(sprites, cw, ch):
    # These aliases share glyph IDs. Mixing modes also exercises the sprite cache.
    for first in (0xE110, 0xE113, 0xE116):
        text = [chr(first + i) for i in (0, 1, 2)]
        s = screen("\r\n".join(text))
        lines = [s.linebuf.create_line_copy(i) for i in range(3)]
        n = lines[0].width(0)
        for i, line in enumerate(lines):
            test.assertEqual(line.width(0), n)
            test.assertEqual(str(line), text[i])
            test_render_line(line)
        test.assertEqual((s.cursor.x, s.cursor.y), (n, 2))
        s.start_selection(0, 0, False, 0, True)
        s.update_selection(n - 1, 2, False)
        test.assertEqual("".join(s.text_for_selection(False, False)), "\n".join(text))
        if first == 0xE116:
            test.assertEqual(n, (87 * ch + 10 * cw - 1) // (10 * cw))
            for a, b in itertools.pairwise(lines):
                last = edge(sprites, a, ch - 1, cw)
                test.assertEqual(max(last), 255)
                test.assertEqual(last, edge(sprites, b, 0, cw))
            # Top and bottom intentionally stop short of the outer edge.
            test.assertFalse(any(edge(sprites, lines[0], 0, cw)))
            test.assertFalse(any(edge(sprites, lines[2], ch - 1, cw)))
            print(f"Frame: {n} columns, both joins match pixel for pixel")
        elif first == 0xE113:
            for line in lines:
                _, _, top, bottom = ink_bounds(sprites, line, 0, n, cw, ch)
                test.assertLessEqual(abs(top - (ch - 1 - bottom)), 1)
    for cp in range(0xE120, 0xE124):
        s = screen(chr(cp))
        line = s.line(0)
        test_render_line(line)
        _, _, top, bottom = ink_bounds(sprites, line, 0, line.width(0), cw, ch)
        if cp >= 0xE122:
            test.assertEqual((top, bottom), (0, ch - 1))
        else:
            test.assertGreater(top, 0)
            test.assertLessEqual(abs(top - (ch - 1 - bottom)), 1)
    test.assertEqual(screen("\033]66;w=3;\ue117\a").cursor.x, 3)


def configure(*overrides):
    opts = load_config(str(root / "demo/kitty.conf"), overrides=overrides)
    set_options(opts)
    set_font_family(opts)
    cw, ch, _ = create_test_font_group(18, 144, 144)
    print(f"Cell {cw} x {ch} px", *overrides)
    return cw, ch


for font in (
    "Resources/SimpleIcons-Fit.otf",
    "font/SimpleIconsCaps-Regular.ttf",
    "font/SimpleIconsGrid-Regular.ttf",
    "font/OrnamentMono-Regular.ttf",
):
    add_font_file(str(root / font))

if sys.platform.startswith("linux"):
    # Keep the macOS pixel reference below independent of FreeType hinting.
    with setup_for_testing("DejaVu Sans Mono", 18, 144) as (sprites, _, _):
        test.assertEqual(screen(amd).cursor.x, 1)
        cw, ch = configure(
            "font_family DejaVu Sans Mono",
            "symbol_map U+EA76,U+EA7A Simple Icons Fit",
        )
        n = check(sprites, cw, ch, ord(amd))
        test.assertEqual(screen("A" + amd + "B").cursor.x, n + 2)
        test.assertEqual(screen("A\033]66;w=3;" + amd + "\aB").cursor.x, 5)
        test.assertGreater(check(sprites, cw, ch, 0xEA7A), 7)
        check(sprites, cw, ch, 0xEE86)
        for cp in (0xE104, 0xE117):
            check(sprites, cw, ch, cp)
    print("Linux specimen checks passed")
    sys.exit(0)

with setup_for_testing("Menlo", 18, 144) as (sprites, _, _):
    test.assertEqual(screen(amd).cursor.x, 1)
    cw, ch = configure()
    n = check(sprites, cw, ch, ord(amd), True)
    # 6258 design units at 36 pixels per em gives 110.00390625 px.
    test.assertEqual(n, 6)
    test.assertEqual(check(sprites, cw, ch, 0xEA7A, True), 13)
    test.assertEqual(check(sprites, cw, ch, 0xEE86), 5)
    test.assertEqual(screen("via \033]66;w=2;\uee86\a v").cursor.x, 8)
    test.assertEqual(screen("via \uee86 v").cursor.x, 11)
    for cp in range(0xE100, 0xE109):
        check(sprites, cw, ch, cp)
    test.assertEqual(screen("A\033]66;w=3;" + amd + "\aB").cursor.x, 5)
    test.assertEqual(screen("\033]66;w=3:s=2;" + amd + "\a").cursor.x, 6)
    test.assertEqual(screen("é" + amd + "!").cursor.x, n + 2)
    test.assertEqual(screen(amd + "\u0301B").cursor.x, n + 1)
    test.assertEqual(screen("\ue109").cursor.x, 1)
    test.assertEqual(screen(amd, 4).cursor.x, 4)
    test.assertEqual(screen(amd + "B", n).cursor.y, 1)
    check_tiles(sprites, cw, ch)
    for cp in range(0xE116, 0xE119):
        check(sprites, cw, ch, cp)
    for cp, expected in ((0xE120, 7), (0xE121, 17), (0xE122, 10), (0xE123, 23)):
        test.assertEqual(check(sprites, cw, ch, cp), expected)
    for height in ("100%", "150%"):
        cw, ch = configure("modify_font cell_height " + height)
        check_tiles(sprites, cw, ch)
    original = "symbol_map U+EA76,U+EA7A Simple Icons Fit"
    cw, ch = configure(original)
    test.assertEqual(check(sprites, cw, ch, ord(amd)), 7)
    test.assertEqual(screen("A" + amd + "B").cursor.x, 9)
    test.assertEqual(screen("A\033]66;w=3;" + amd + "\aB").cursor.x, 5)
    inserted = screen("AB\r\033[C\033[4h" + amd)
    test.assertEqual(str(inserted.line(0)), "A" + amd + "B")
    test.assertEqual(inserted.cursor.x, 8)
    test.assertEqual(check(sprites, cw, ch, 0xEA7A), 17)
    cw, ch = configure(original, "modify_font cell_width 50%")
    test.assertEqual(check(sprites, cw, ch, 0xE108), 64)
    test.assertEqual(check(sprites, cw, ch, ord(amd)), 14)


def check_gallery():
    sys.path.insert(0, str(root / "demo"))
    from gallery import (
        CHARS,
        ENGINE_ROWS,
        GRID,
        PAGES,
        PROMPT_WIDTHS,
        STYLES,
        Gallery,
        Starfall,
        carrier_row,
        join,
        scroll,
        table_stops,
    )

    add_font_file(str(root / "font/OrnamentGrid-Regular.ttf"))
    add_font_file(str(root / "font/StarfallMono-Regular.ttf"))
    add_font_file(str(root / "font/PromptSymbols-Regular.ttf"))
    test.assertEqual(PAGES, ("powerlevel10k", "borders", "agents", "game", "player"))
    app = Gallery("gallery")
    for name in PAGES:
        test.assertEqual(app.name, name)
        app.key("\t")
    test.assertEqual(app.name, PAGES[0])
    for index in range(len(PAGES), 0, -1):
        app.key(str(index))
        test.assertEqual(app.name, PAGES[index - 1])
        test.assertIn(f" {index}  {app.name.capitalize()} ", app.draw(84, 27))
    for dpi in (72, 96, 144):
        with setup_for_testing("Menlo", 18, dpi) as (sprites, _, _):
            opts = load_config(str(root / "demo/gallery.conf"))
            set_options(opts)
            set_font_family(opts)
            cw, ch, _ = create_test_font_group(18, dpi, dpi)
            test.assertEqual(ch, cw * 2)
            for char, n in PROMPT_WIDTHS.items():
                test.assertEqual(screen(char).cursor.x, n, f"{ord(char):04X} at {dpi}")
            app = Gallery("powerlevel10k")
            for project, symbol, span in (
                ("~/src", "\uf07c", 3),
                ("~/api", "\uee86", 5),
            ):
                board = Screen(None, 27, 84)
                parse_bytes(board, app.draw(84, 27).encode())
                for y in (5, 13, 21):
                    line = board.line(y)
                    test.assertIn(project, str(line))
                    test.assertIn("16:23:42", str(line))
                    x = next(i for i in range(84) if line[i] == symbol)
                    test.assertEqual(line.width(x), span)
                test.assertEqual(board.line(13)[81], "╮")
                test.assertEqual(board.line(21)[80], "╮")
                app.key("t")
            edges = {}
            for name, (cp, n) in GRID.items():
                s = screen(chr(cp))
                test.assertEqual(s.cursor.x, n, name)
                if hasattr(s, "glyph_width"):
                    test.assertEqual(s.glyph_width(chr(cp)), n, name)
                line = s.line(0)
                test_render_line(line)
                left, right, _, _ = ink_bounds(sprites, line, 0, n, cw, ch)
                test.assertEqual((left, right), (0, n * cw - 1), name)
                if name in ("core7", "falcon2", "engine0r7Box", "engine2r8"):
                    # The renderer should supply a foreground mask, never a palette.
                    opaque = set()
                    for x in range(n):
                        key = sprite_position(line.sprite_at(x), cw, ch)
                        opaque.update(
                            px
                            for px in array("I", sprites[key])[: cw * ch]
                            if px & 255 == 255
                        )
                    test.assertEqual(opaque, {0xFFFFFFFF}, name)
                ends = []
                for x in (0, n - 1):
                    key = sprite_position(line.sprite_at(x), cw, ch)
                    alpha = array("I", sprites[key])
                    ends.append(
                        {
                            y
                            for y in range(ch)
                            if alpha[y * cw + (0 if not ends else cw - 1)] & 255
                        }
                    )
                edges[name] = ends
            for prefix, height in (
                ("rose", 5),
                ("dragon", 12),
                ("candy", 5),
                ("circuit", 5),
                ("mech", 12),
                ("falcon", 4),
                ("falconHit", 4),
            ):
                text = [CHARS[f"{prefix}{i}"] for i in range(height)]
                span = GRID[f"{prefix}0"][1]
                s = Screen(None, height, span)
                parse_bytes(s, "\r\n".join(text).encode())
                for row, glyph in enumerate(text):
                    test.assertEqual(s.line(row).width(0), span)
                    test.assertEqual(str(s.line(row)), glyph)
                s.start_selection(0, 0, False, 0, True)
                s.update_selection(span - 1, height - 1, False)
                test.assertEqual(
                    "".join(s.text_for_selection(False, False)), "\n".join(text)
                )
            for n in range(4, 79):
                for style in STYLES:
                    parts = scroll(n, style)
                    if style != "Modular":
                        test.assertEqual(len(parts), 1 if n <= 64 else 2)
                    for a, b in itertools.pairwise(parts):
                        test.assertTrue(edges[a][1] & edges[b][0], (a, b, n))
                    border = join(parts)
                    s = screen(border + "!", n)
                    test.assertEqual((s.cursor.x, s.cursor.y), (1, 1), n)
                    test.assertEqual(str(s.line(0)), border)
                    s.start_selection(0, 0, False, 0, True)
                    s.update_selection(n - 1, 0, False)
                    test.assertEqual(
                        "".join(s.text_for_selection(False, False)), border
                    )
            for state in range(3):
                for row in range(12):
                    parts = carrier_row(row, state)
                    expected = (
                        [64]
                        if row < 3
                        else (
                            [4, 10, 17, 19, 14] if row in ENGINE_ROWS else [31, 19, 14]
                        )
                    )
                    test.assertEqual([GRID[k][1] for k in parts], expected)
                    text = join(parts)
                    line = screen(text + "!", 64)
                    test.assertEqual(str(line.line(0)), text)
                    test.assertEqual((line.cursor.x, line.cursor.y), (1, 1))
                    if row in ENGINE_ROWS:
                        line.start_selection(4, 0, False, 0, True)
                        line.update_selection(13, 0, False)
                        test.assertEqual(
                            "".join(line.text_for_selection(False, False)),
                            CHARS[parts[1]],
                        )
            # Replacing a 10-column glyph must not clear either neighboring part.
            for grid in (False, True):
                app = Gallery("game")
                board = Screen(None, 27, 84)
                if grid:
                    app.key("g")
                else:
                    app.game.phase = "run"
                boss_chars = {
                    CHARS[part + ("Box" if grid else "")]
                    for state in range(3)
                    for r in range(12)
                    for part in carrier_row(r, state)
                }
                for state in range(3):
                    if state:
                        if grid:
                            app.key("e")
                        else:
                            app.game.shots = [(app.game.boss - 23, 16)]
                            app.tick()
                    delta = app.draw(84, 27, incremental=True)
                    parse_bytes(board, delta.encode())
                    if state:
                        test.assertNotIn("\033[2J", delta)
                        test.assertNotIn(
                            CHARS["carrier0Box" if grid else "carrier0"], delta
                        )
                        changed = [c for c in delta if c in boss_chars]
                        test.assertEqual(
                            changed,
                            [
                                CHARS[f"engine{state}r{r}" + ("Box" if grid else "")]
                                for r in ENGINE_ROWS
                            ],
                        )
                    for row in range(12):
                        line = board.line((3 if grid else 4) + row)
                        x = 10
                        for part in carrier_row(row, state):
                            name = part + ("Box" if grid else "")
                            test.assertEqual(line[x], CHARS[name], name)
                            test.assertEqual(line.width(x), GRID[part][1])
                            x += GRID[part][1]
                        test.assertEqual(x, 74)
                    full = Screen(None, 27, 84)
                    parse_bytes(full, app.draw(84, 27).encode())
                    test.assertEqual(
                        [str(board.line(r)) for r in range(27)],
                        [str(full.line(r)) for r in range(27)],
                    )
                    # The previous comparison requested a fresh frame.
                    app.draw(84, 27, incremental=True)
                if grid:
                    app.key("g")
                    test.assertEqual(app.game.engine, 0)
            app = Gallery("agents")
            for n in range(64, 79):
                app.span = n
                s = Screen(None, 27, 84)
                parse_bytes(s, app.draw(84, 27).encode())
                x = table_stops(n)[-1]
                for y, name in ((5, "ne"), (7, "east"), (15, "se")):
                    test.assertEqual(s.line(y)[x], CHARS[name])
            print(
                f"Grid at {dpi} dpi: {len(GRID)} glyphs, 4 styles at 75 border widths and 15 table widths OK"
            )
    app = Gallery("borders")
    for style in (*STYLES, STYLES[0]):
        test.assertIn(style, app.draw(84, 27))
        app.key("t")
    app = Gallery("game")
    test.assertIn(CHARS["carrier0"], app.draw(84, 27))
    test.assertIn(CHARS["falcon0"], app.draw(84, 27))
    for damage, distance in enumerate((2, 1, 0)):
        vessel = Starfall()
        vessel.phase = "run"
        vessel.engine = damage
        for _ in range(6):
            vessel.tick()
        test.assertEqual(vessel.boss, 42 + distance)
    for offset in (-29, -28, -23, -19, -18, 0, 3, 4, 8, 12, 13):
        app.key("r")
        app.game.boss = 48
        app.game.phase = "run"
        app.game.shots = [(48 + offset, 16)]
        app.tick()
        hit = 4 <= offset <= 12
        test.assertEqual(app.game.hp, 7 if hit else 8)
        engine_hit = -28 <= offset <= -19
        test.assertEqual(app.game.engine, int(engine_hit))
        test.assertIn(
            "CORE HIT"
            if hit
            else "ENGINE  DAMAGED"
            if engine_hit
            else "ARMOR DEFLECTED",
            app.draw(84, 27),
        )
        test.assertIn(CHARS["flash7" if hit else "core7"], app.draw(84, 27))
    app.key("r")
    app.key("b")
    app.key("r")
    test.assertIn(CHARS["dragon0"], app.draw(84, 27))
    app.key("b")
    app.key(" ")
    before = app.draw(84, 27)
    app.key("g")
    test.assertIsNone(app.period())
    app.tick()
    app.key("r")
    app.key("g")
    test.assertEqual(app.draw(84, 27), before)
    test.assertIsNotNone(app.period())
    for _ in range(140):
        app.tick()
    test.assertEqual(app.game.phase, "lost")
    app.key("r")
    for _ in range(150):
        if app.game.phase == "win":
            break
        if app.game.target != app.game.player:
            app.key("left" if app.game.target < app.game.player else "right")
        app.key(" ")
        app.tick()
    test.assertEqual(app.game.phase, "win")
    app.key("5")
    app.key(" ")
    app.tick()
    test.assertEqual(app.pos, 90)


check_gallery()
print("OK")
