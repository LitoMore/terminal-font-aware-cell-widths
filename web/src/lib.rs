//! WebAssembly Playground for the Font-Aware Cell Widths proposal.
use std::cell::RefCell;
use ttf_parser::{Face, OutlineBuilder, Rect};

#[cfg(target_arch = "wasm32")]
#[link(wasm_import_module = "canvas")]
extern "C" {
    fn draw(op: i32, x: f32, y: f32, x1: f32, y1: f32, x2: f32, y2: f32);
}
struct Pen;
impl Pen {
    fn send(op: i32, points: [f32; 6]) {
        #[cfg(target_arch = "wasm32")]
        unsafe {
            draw(
                op, points[0], points[1], points[2], points[3], points[4], points[5],
            );
        }
        #[cfg(not(target_arch = "wasm32"))]
        let _ = (op, points);
    }
}
impl OutlineBuilder for Pen {
    fn move_to(&mut self, x: f32, y: f32) {
        Self::send(0, [x, y, 0., 0., 0., 0.])
    }
    fn line_to(&mut self, x: f32, y: f32) {
        Self::send(1, [x, y, 0., 0., 0., 0.])
    }
    fn quad_to(&mut self, a: f32, b: f32, x: f32, y: f32) {
        Self::send(2, [a, b, x, y, 0., 0.])
    }
    fn curve_to(&mut self, a: f32, b: f32, c: f32, d: f32, x: f32, y: f32) {
        Self::send(3, [a, b, c, d, x, y])
    }
    fn close(&mut self) {
        Self::send(4, [0.; 6])
    }
}

fn face(cp: u32) -> Option<Face<'static>> {
    let data: &[u8] = match cp {
        0xe100..=0xe118 => include_bytes!("../../font/OrnamentMono-Regular.ttf"),
        0xe120..=0xe123 => include_bytes!("../../font/SimpleIconsGrid-Regular.ttf"),
        0xe200..=0xe3ff => include_bytes!("../../build/web-fonts/grid.ttf"),
        0xe400..=0xe49a => include_bytes!("../../font/StarfallMono-Regular.ttf"),
        0xf017 | 0xf07c | 0xf113 | 0xf126 | 0xf252 => {
            include_bytes!("../../build/web-fonts/prompt.ttf")
        }
        0xea76 | 0xea7a | 0xee86 | 0xf652 => include_bytes!("../../build/web-fonts/fit.otf"),
        _ => return None,
    };
    Face::parse(data, 0).ok()
}

#[derive(Default, Clone, Copy)]
struct Metrics {
    left: i16,
    right: i16,
    top: i16,
    bottom: i16,
    asc: i16,
    desc: i16,
    em: u16,
}
thread_local! {
    static INK:RefCell<Metrics>=RefCell::default();
    static GAME:RefCell<Game>=RefCell::default();
}

#[no_mangle]
pub extern "C" fn outline(cp: u32) -> bool {
    trace(cp, face(cp))
}

// The baseline specimen and Width lab use different faces at the same code points.
#[no_mangle]
pub extern "C" fn caps_outline(cp: u32) -> bool {
    trace(
        cp,
        Face::parse(include_bytes!("../../font/SimpleIconsCaps-Regular.ttf"), 0).ok(),
    )
}

fn trace(cp: u32, face: Option<Face<'static>>) -> bool {
    let Some(face) = face else { return false };
    let Some(id) = char::from_u32(cp).and_then(|c| face.glyph_index(c)) else {
        return false;
    };
    let Some(Rect {
        x_min,
        x_max,
        y_min,
        y_max,
    }) = face.outline_glyph(id, &mut Pen)
    else {
        return false;
    };
    INK.set(Metrics {
        left: x_min,
        right: x_max,
        top: y_max,
        bottom: y_min,
        asc: face.ascender(),
        desc: face.descender(),
        em: face.units_per_em(),
    });
    true
}
#[no_mangle]
pub extern "C" fn metric(i: usize) -> i32 {
    INK.with_borrow(|m| match i {
        0 => m.left as i32,
        1 => m.right as i32,
        2 => m.top as i32,
        3 => m.bottom as i32,
        4 => m.asc as i32,
        5 => m.desc as i32,
        _ => m.em as i32,
    })
}
// Measure visible ink before rounding. The em size and cell width are in CSS px.
#[no_mangle]
pub extern "C" fn columns(ink: f64, cell: f64, explicit: u32) -> u32 {
    if explicit != 0 {
        return explicit.min(64);
    }
    if cell <= 0.0 || ink <= 0.0 {
        return 1;
    }
    (ink / cell).ceil().clamp(1., 64.) as u32
}
#[no_mangle]
pub extern "C" fn inset(ink: f64, cell: f64, cols: u32) -> f64 {
    ((cols as f64 * cell - ink) / 2.).max(0.)
}

#[derive(Clone, Copy, PartialEq)]
enum Phase {
    Ready,
    Running,
    Paused,
    Won,
    Lost,
}
struct Game {
    player: i32,
    boss: i32,
    dir: i32,
    engine: i32,
    hp: i32,
    lives: i32,
    tick: i32,
    cooldown: i32,
    flash: i32,
    blocked: i32,
    hit: i32,
    shots: Vec<(i32, i32)>,
    drops: Vec<(i32, i32)>,
    phase: Phase,
    dragon: bool,
}
impl Default for Game {
    fn default() -> Self {
        Self {
            player: 42,
            boss: 42,
            dir: 1,
            engine: 0,
            hp: 8,
            lives: 3,
            tick: 0,
            cooldown: 0,
            flash: 0,
            blocked: 0,
            hit: 0,
            shots: Vec::new(),
            drops: Vec::new(),
            phase: Phase::Ready,
            dragon: false,
        }
    }
}
impl Game {
    fn input(&mut self, key: i32) {
        use Phase::*;
        if key == 5 {
            self.dragon = !self.dragon;
            self.blocked = 0;
            self.flash = 0;
            return;
        }
        if key == 4 || (key == 2 && matches!(self.phase, Won | Lost)) {
            *self = Self {
                dragon: self.dragon,
                ..Self::default()
            };
        }
        if key == 3 {
            self.phase = match self.phase {
                Running => Paused,
                Paused => Running,
                other => other,
            };
        }
        if !matches!(self.phase, Ready | Running) {
            return;
        }
        match key {
            -1 | 1 => self.player = (self.player + 2 * key).clamp(8, 75),
            2 if self.cooldown == 0 => {
                self.phase = Running;
                self.shots.push((self.player, 19));
                self.cooldown = 3;
            }
            _ => {}
        }
    }
    fn step(&mut self) {
        if self.phase != Phase::Running {
            return;
        }
        self.tick += 1;
        for timer in [
            &mut self.cooldown,
            &mut self.flash,
            &mut self.blocked,
            &mut self.hit,
        ] {
            *timer = (*timer - 1).max(0);
        }
        let speed = if self.dragon { 0 } else { self.engine };
        if speed < 2 && self.tick % (3 * (1 + speed)) == 0 {
            self.boss += self.dir;
            if matches!(self.boss, 34 | 50) {
                self.dir *= -1;
            }
        }
        let target = self.boss + if self.dragon { 0 } else { 8 };
        self.shots.retain_mut(|(x, y)| {
            if *y > 16 {
                *y -= 1;
                return true;
            }
            let offset = *x - self.boss;
            if (*x - target).abs() <= if self.dragon { 5 } else { 4 } {
                self.hp = (self.hp - 1).max(0);
                self.flash = 2;
            } else if !self.dragon && self.engine < 2 && (-28..=-19).contains(&offset) {
                self.engine += 1;
                self.blocked = 0;
            } else if !self.dragon && offset.abs() <= 29 {
                self.blocked = 3;
            }
            false
        });
        if self.tick % 12 == 0 {
            for x in [self.boss - 10, self.player, self.boss + 10] {
                self.drops.push((x, 16));
            }
        }
        if self.tick % 2 == 0 {
            self.drops.retain_mut(|(x, y)| {
                if *y < 19 {
                    *y += 1;
                    return true;
                }
                if (*x - self.player).abs() <= 4 && self.hit == 0 {
                    self.lives -= 1;
                    self.hit = 6;
                }
                false
            });
        }
        if self.hp == 0 {
            self.phase = Phase::Won
        } else if self.lives == 0 {
            self.phase = Phase::Lost
        }
    }
}
#[no_mangle]
pub extern "C" fn input(key: i32) {
    GAME.with_borrow_mut(|g| g.input(key))
}
#[no_mangle]
pub extern "C" fn tick() {
    GAME.with_borrow_mut(Game::step)
}
#[no_mangle]
pub extern "C" fn state(i: usize) -> i32 {
    GAME.with_borrow(|g| {
        let fields = [
            g.player,
            g.boss,
            g.engine,
            g.hp,
            g.lives,
            g.flash,
            g.blocked,
            g.hit,
            g.phase as i32,
            g.dragon as i32,
            g.shots.len() as i32,
            g.drops.len() as i32,
        ];
        if i < fields.len() {
            return fields[i];
        }
        let j = i - fields.len();
        let Some((x, y)) = g.shots.iter().chain(&g.drops).nth(j / 2) else {
            return -1;
        };
        if j.is_multiple_of(2) {
            *x
        } else {
            *y
        }
    })
}
