//! A one-row Ratatui widget shared by the terminal and WebAssembly demos.
use ratatui_core::{
    buffer::{Buffer, CellDiffOption},
    layout::Rect,
    style::Color,
    widgets::Widget,
};
use std::num::NonZeroU16;
use ttf_parser::Face;

pub const FONT: &[u8] = include_bytes!("../code7.ttf");

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mode {
    Recommended,
    TwoCells,
    Text,
}

#[derive(Clone, Copy, Debug)]
pub struct Icon {
    name: &'static str,
    glyph: char,
    advance: u16,
    step: u16,
}

pub const SAMPLES: [(&str, char); 8] = [
    ("Bluetooth", '\u{eb77}'),
    ("GitHub", '\u{ee68}'),
    ("Android", '\u{ea81}'),
    ("Arduino", '\u{eadb}'),
    ("Go", '\u{ee86}'),
    ("Audi", '\u{eafd}'),
    ("AMD", '\u{ea76}'),
    ("AMG", '\u{ea7a}'),
];

impl Icon {
    pub fn name(self) -> &'static str {
        self.name
    }
    pub fn glyph(self) -> char {
        self.glyph
    }
    pub fn advance(self) -> u16 {
        self.advance
    }
    pub fn step(self) -> u16 {
        self.step
    }

    pub fn sample(index: usize) -> Option<Self> {
        let &(name, glyph) = SAMPLES.get(index)?;
        let face = Face::parse(FONT, 0).ok()?;
        let advance = face.glyph_hor_advance(face.glyph_index(glyph)?)?;
        // Half an em per column is a convention of Simple Icons Code 7.
        let step = face.units_per_em() / 2;
        if step == 0 || advance % step != 0 || !(1..=7).contains(&(advance / step)) {
            return None;
        }
        Some(Self {
            name,
            glyph,
            advance,
            step,
        })
    }

    pub fn width(self, mode: Mode) -> u16 {
        match mode {
            Mode::Recommended => self.advance / self.step,
            Mode::TwoCells => 2,
            Mode::Text => self.name.len() as u16, // All sample labels are ASCII.
        }
    }

    /// A terminal widget. Only the two Code 7 modes emit OSC 66.
    pub fn widget(self, mode: Mode) -> Mark {
        Mark {
            icon: self,
            width: self.width(mode),
            output: if mode == Mode::Text {
                Output::Text
            } else {
                Output::Osc66
            },
        }
    }

    /// A graphical renderer can position the actual scalar using the cell span.
    /// It must use the same font and scale that determined this width.
    pub fn graphical(self, width: NonZeroU16) -> Mark {
        Mark {
            icon: self,
            width: width.get(),
            output: Output::Glyph,
        }
    }
}

#[derive(Clone, Copy)]
enum Output {
    Text,
    Glyph,
    Osc66,
}

#[derive(Clone, Copy)]
pub struct Mark {
    icon: Icon,
    width: u16,
    output: Output,
}

impl Widget for Mark {
    fn render(self, area: Rect, buf: &mut Buffer) {
        let width = self.width;
        if area.height == 0 || area.width < width {
            return;
        }
        let span = Rect::new(area.x, area.y, width, 1);
        if buf.area.intersection(span) != span {
            return;
        }
        for x in span.left()..span.right() {
            buf[(x, area.y)].reset();
        }
        let cell = &mut buf[(area.x, area.y)];
        match self.output {
            Output::Text => {
                buf.set_string(area.x, area.y, self.icon.name, Color::Cyan);
                return;
            }
            Output::Glyph => cell.set_char(self.icon.glyph),
            Output::Osc66 => cell.set_symbol(&format!("\x1b]66;w={width};{}\x07", self.icon.glyph)),
        }
        .set_fg(Color::Cyan)
        .set_diff_option(CellDiffOption::ForcedWidth(NonZeroU16::new(width).unwrap()));
    }
}

/// Place B explicitly. ForcedWidth controls the diff, not ordinary string layout.
pub fn specimen(mark: Mark, area: Rect, buf: &mut Buffer) {
    let width = mark.width;
    if area.width.saturating_sub(2) < width
        || area.height == 0
        || buf.area.intersection(area) != area
    {
        return;
    }
    buf[(area.x, area.y)].set_char('A');
    mark.render(Rect::new(area.x + 1, area.y, width, 1), buf);
    buf[(area.x + 1 + width, area.y)]
        .set_char('B')
        .set_fg(Color::Yellow);
}

#[cfg(test)]
mod tests {
    use super::*;
    use ratatui_core::backend::Backend;
    use ratatui_crossterm::CrosstermBackend;

    fn row(index: usize, mode: Mode) -> Buffer {
        let mut buf = Buffer::empty(Rect::new(0, 0, 12, 1));
        specimen(
            Icon::sample(index).unwrap().widget(mode),
            buf.area,
            &mut buf,
        );
        buf
    }

    #[test]
    fn font_widths_and_crossterm_output() {
        let empty = Buffer::empty(Rect::new(0, 0, 12, 1));
        for (index, width) in [1, 2, 3, 4, 5, 6, 7, 7].into_iter().enumerate() {
            let icon = Icon::sample(index).unwrap();
            assert_eq!(icon.width(Mode::Recommended), width);
            let buf = row(index, Mode::Recommended);
            let updates = empty.diff(&buf);
            assert_eq!(
                updates.iter().map(|u| u.0).collect::<Vec<_>>(),
                [0, 1, width + 1]
            );
            let mut bytes = Vec::new();
            CrosstermBackend::new(&mut bytes)
                .draw(updates.into_iter())
                .unwrap();
            let code = format!("\x1b]66;w={width};{}\x07", icon.glyph);
            assert!(String::from_utf8(bytes).unwrap().contains(&code));
        }
    }

    #[test]
    fn graphical_cells_hold_one_scalar_even_past_the_osc66_limit() {
        use ratatui_core::buffer::CellWidth;
        let area = Rect::new(0, 0, 66, 1);
        let mut previous = Buffer::empty(area);
        for width in [17, 64, 5] {
            let mut next = Buffer::empty(area);
            let amg = Icon::sample(7)
                .unwrap()
                .graphical(NonZeroU16::new(width).unwrap());
            specimen(amg, area, &mut next);
            assert_eq!(next[(1, 0)].symbol(), "\u{ea7a}");
            assert_eq!(next[(1, 0)].cell_width(), width);
            assert_eq!(next[(1 + width, 0)].symbol(), "B");
            if width == 5 {
                assert_eq!(
                    previous.diff(&next).iter().map(|u| u.0).collect::<Vec<_>>(),
                    [1, 6, 65]
                );
            }
            previous = next;
        }
    }

    #[test]
    fn shrinking_clears_the_old_suffix() {
        let go = row(4, Mode::Recommended);
        let amd = row(6, Mode::Recommended);
        assert!(go.diff(&go).is_empty());
        assert_eq!(
            amd.diff(&go).iter().map(|u| u.0).collect::<Vec<_>>(),
            [1, 6, 8]
        );
        assert_eq!(go[(8, 0)].symbol(), " ");
        let text = row(4, Mode::Text);
        assert_eq!(text[(3, 0)].symbol(), "B");
        assert!(text.content.iter().all(|c| !c.symbol().contains('\x1b')));
    }

    #[test]
    fn widget_respects_the_viewport_and_never_splits_an_icon() {
        let mut buf = Buffer::empty(Rect::new(4, 2, 8, 2));
        let go = Icon::sample(4).unwrap().widget(Mode::Recommended);
        let before = buf.clone();
        go.render(Rect::new(4, 2, 4, 1), &mut buf);
        go.render(Rect::new(4, 2, 5, 0), &mut buf);
        go.render(Rect::new(8, 2, 5, 1), &mut buf);
        assert_eq!(buf, before);
        go.render(Rect::new(7, 3, 5, 1), &mut buf);
        assert_eq!(before.diff(&buf).len(), 1);
        assert_eq!(buf[(7, 3)].symbol(), "\x1b]66;w=5;\u{ee86}\x07");
    }
}
