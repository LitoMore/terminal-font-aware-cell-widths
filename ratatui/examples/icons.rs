//! Run with --osc66 only when the terminal and font are configured for Code 7.
use ratatui_cell_widths::{specimen, Icon, Mode, SAMPLES};
use ratatui_core::{style::Color, terminal::Terminal};
use ratatui_crossterm::{
    crossterm::{
        event::{read, Event, KeyCode, KeyEventKind, KeyModifiers},
        execute,
        terminal::{disable_raw_mode, enable_raw_mode, EnterAlternateScreen, LeaveAlternateScreen},
    },
    CrosstermBackend,
};
use std::io::{self, stdout, IsTerminal};

struct Restore;
impl Drop for Restore {
    fn drop(&mut self) {
        let _ = disable_raw_mode();
        let _ = execute!(stdout(), LeaveAlternateScreen);
    }
}

fn main() -> io::Result<()> {
    if !stdout().is_terminal() || !io::stdin().is_terminal() {
        return Err(io::Error::other("Run the demo in an interactive terminal"));
    }
    let enabled = std::env::args().any(|arg| arg == "--osc66");
    let mut mode = if enabled {
        Mode::Recommended
    } else {
        Mode::Text
    };
    let mut index = 4;
    enable_raw_mode()?;
    let _restore = Restore;
    execute!(stdout(), EnterAlternateScreen)?;
    let mut terminal = Terminal::new(CrosstermBackend::new(stdout()))?;
    loop {
        let icon = Icon::sample(index).unwrap();
        terminal.draw(|frame| {
            let area = frame.area();
            let buf = frame.buffer_mut();
            if area.is_empty() {
                return;
            }
            if area.width < 13 || area.height < 10 {
                buf.set_string(0, 0, "Resize or Q", Color::Yellow);
                return;
            }
            let width = icon.width(mode);
            let info = format!(
                "{}   {} cells   B in column {}",
                icon.name(),
                width,
                width + 2
            );
            let detail = if mode == Mode::Text {
                "Plain text".to_owned()
            } else {
                format!("U+{:04X}   OSC 66 w={width}", icon.glyph() as u32)
            };
            let hint = if enabled {
                "F Font width   2 Two cells   T Text"
            } else {
                "Text only. Launch with --osc66 for icons."
            };
            buf.set_string(0, 0, "Ratatui / Simple Icons Code 7", Color::Cyan);
            buf.set_string(0, 2, "123456789012", Color::DarkGray);
            specimen(
                icon.widget(mode),
                ratatui_core::layout::Rect::new(0, 3, area.width, 1),
                buf,
            );
            buf.set_string(0, 5, info, Color::Yellow);
            buf.set_string(0, 6, detail, Color::DarkGray);
            buf.set_string(0, 8, hint, Color::White);
            buf.set_string(0, 9, "Left / Right   Change icon     Q Quit", Color::White);
        })?;
        if let Event::Key(key) = read()? {
            if key.kind == KeyEventKind::Release {
                continue;
            }
            match key.code {
                KeyCode::Esc | KeyCode::Char('q' | 'Q') => break,
                KeyCode::Char('c') if key.modifiers.contains(KeyModifiers::CONTROL) => break,
                KeyCode::Left => index = (index + SAMPLES.len() - 1) % SAMPLES.len(),
                KeyCode::Right => index = (index + 1) % SAMPLES.len(),
                KeyCode::Char('f' | 'F') if enabled => mode = Mode::Recommended,
                KeyCode::Char('2') if enabled => mode = Mode::TwoCells,
                KeyCode::Char('t' | 'T') => mode = Mode::Text,
                _ => {}
            }
        }
    }
    Ok(())
}
