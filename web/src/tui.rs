//! Compute the glyph's span before layout. Canvas consumes ordinary Unicode cells.
use ratatui_cell_widths::{specimen, Icon, Mode, FONT, SAMPLES};
use ratatui_core::{
    buffer::{Buffer, CellWidth},
    layout::Rect,
};
use std::{cell::RefCell, num::NonZeroU16};
use ttf_parser::Face;

// A and B surround an icon of up to 64 columns. Keep the backing row stable
// across resizes so that shrinking a span can clear the old B.
const ROW: Rect = Rect::new(0, 0, 66, 1);
struct Frame {
    row: Buffer,
    changed: [bool; ROW.width as usize],
}
thread_local! {
    static PREVIOUS: RefCell<Frame> = RefCell::new(Frame{
        row: Buffer::empty(ROW), changed: [false; ROW.width as usize],
    });
}

#[no_mangle]
pub extern "C" fn code_outline(cp: u32) -> bool {
    super::trace(cp, Face::parse(FONT, 0).ok())
}

#[no_mangle]
pub extern "C" fn tui_count() -> usize {
    SAMPLES.len()
}

#[no_mangle]
pub extern "C" fn tui_sample(index: usize, field: u32) -> usize {
    let Some(icon) = Icon::sample(index) else {
        return 0;
    };
    match field {
        0 => icon.glyph() as usize,
        1 => icon.advance() as usize,
        2 => icon.step() as usize,
        3 => icon.name().as_ptr() as usize,
        4 => icon.name().len(),
        _ => 0,
    }
}

fn measured(icon: Icon, font: u32, size: u16, cell: u16) -> Option<u16> {
    let face = match font {
        0 => super::face(icon.glyph() as u32)?,
        1 => Face::parse(FONT, 0).ok()?,
        _ => return None,
    };
    let bounds = face.glyph_bounding_box(face.glyph_index(icon.glyph())?)?;
    let units = f64::from(bounds.x_max) - f64::from(bounds.x_min);
    let ink = units * f64::from(size) / f64::from(face.units_per_em());
    Some(super::columns(ink, f64::from(cell), 0) as u16)
}

/// Return the number of addressable cells, or zero for invalid input.
#[no_mangle]
pub extern "C" fn tui_frame(index: usize, mode: u32, font: u32, size: u16, cell: u16) -> u16 {
    let Some(icon) = Icon::sample(index) else {
        return 0;
    };
    if size == 0 || cell == 0 {
        return 0;
    }
    let mark = match mode {
        0 => {
            let Some(width) = measured(icon, font, size, cell).and_then(NonZeroU16::new) else {
                return 0;
            };
            icon.graphical(width)
        }
        1 => icon.graphical(NonZeroU16::new(icon.width(Mode::Recommended)).unwrap()),
        2 => icon.graphical(NonZeroU16::new(icon.width(Mode::TwoCells)).unwrap()),
        3 => icon.widget(Mode::Text),
        _ => return 0,
    };
    let mut next = Buffer::empty(ROW);
    specimen(mark, ROW, &mut next);
    PREVIOUS.with_borrow_mut(|Frame { row, changed }| {
        changed.fill(false);
        for (x, _, _) in row.diff_iter(&next) {
            changed[x as usize] = true;
        }
        *row = next;
    });
    ROW.width
}

/// The browser copies each UTF-8 symbol before the next call to tui_frame.
#[no_mangle]
pub extern "C" fn tui_cell(x: u16, field: u32) -> usize {
    PREVIOUS.with_borrow(|frame| {
        let Some(cell) = frame.row.cell((x, 0)) else {
            return 0;
        };
        match field {
            0 => cell.symbol().as_ptr() as usize,
            1 => cell.symbol().len(),
            2 => cell.cell_width() as usize,
            3 => frame.changed[x as usize] as usize,
            _ => 0,
        }
    })
}
