#import "Terminal.h"

@implementation Terminal {
    NSMutableArray<NSData *> *_history;
    BOOL _alternate;
}

static void outputBytes(const char *bytes, size_t length, void *context) {
    Terminal *term = (__bridge Terminal *)context;
    if (term.output) term.output([NSData dataWithBytes:bytes length:length]);
}

static int propertyChanged(VTermProp prop, VTermValue *value, void *context) {
    Terminal *term = (__bridge Terminal *)context;
    if (prop == VTERM_PROP_CURSORVISIBLE) term.cursorVisible = value->boolean;
    if (prop == VTERM_PROP_ALTSCREEN) {
        term->_alternate = value->boolean;
        term.offset = 0;
    }
    return 1;
}

static int pushLine(int cols, const VTermScreenCell *cells, void *context) {
    Terminal *term = (__bridge Terminal *)context;
    [term->_history addObject:[NSData dataWithBytes:cells length:cols * sizeof(*cells)]];
    if (term->_history.count > 2000) [term->_history removeObjectAtIndex:0];
    if (term.offset) term.offset = MIN(term.historyCount, term.offset + 1);
    return 1;
}

static int clearHistory(void *context) {
    Terminal *term = (__bridge Terminal *)context;
    [term->_history removeAllObjects];
    term.offset = 0;
    return 1;
}

- (instancetype)initWithFonts:(Glyphs *)fonts rows:(int)rows cols:(int)cols {
    if (!(self = [super init])) return nil;
    _fonts = fonts;
    _rows = rows;
    _cols = cols;
    _history = [NSMutableArray new];
    _vt = vterm_new(rows, cols);
    vterm_set_utf8(_vt, 1);
    _screen = vterm_obtain_screen(_vt);
    vterm_screen_enable_altscreen(_screen, 1);
    static const VTermScreenCallbacks callbacks = {
        .settermprop = propertyChanged, .sb_pushline = pushLine, .sb_clear = clearHistory
    };
    vterm_screen_set_callbacks(_screen, &callbacks, (__bridge void *)self);
    vterm_output_set_callback(_vt, outputBytes, (__bridge void *)self);
    VTermState *state = vterm_obtain_state(_vt);
    vterm_state_set_glyph_width(state, MeasureGlyph, (__bridge void *)fonts);
    const unsigned palette[] = {
        0x151820, 0xff897a, 0x7be3b3, 0xffcc80, 0x8bbcff, 0xc6a3ff, 0x71dce0, 0xe4e8ef
    };
    for (int i = 0; i < 8; i++) {
        VTermColor c;
        vterm_color_rgb(&c, palette[i] >> 16, palette[i] >> 8, palette[i]);
        vterm_state_set_palette_color(state, i, &c);
    }
    vterm_screen_reset(_screen, 1);
    _cursorVisible = YES;
    return self;
}

- (void)dealloc { vterm_free(_vt); }

- (int)historyCount { return _alternate ? 0 : (int)_history.count; }

- (void)feed:(NSData *)data {
    vterm_input_write(_vt, data.bytes, data.length);
    vterm_screen_flush_damage(_screen);
}

- (void)resizeRows:(int)rows cols:(int)cols {
    _rows = rows;
    _cols = cols;
    _offset = 0;
    vterm_set_size(_vt, rows, cols);
}

- (VTermPos)cursor {
    VTermPos pos;
    vterm_state_get_cursorpos(vterm_obtain_state(_vt), &pos);
    return pos;
}

- (VTermScreenCell)cell:(int)index {
    VTermPos pos = {index / _cols - _offset, index % _cols};
    VTermScreenCell cell = {.width = 1};
    if (pos.row >= 0) vterm_screen_get_cell(_screen, pos, &cell);
    else {
        cell.bg.type = VTERM_COLOR_DEFAULT_BG;
        NSData *line = _history[self.historyCount + pos.row];
        if ((pos.col + 1) * sizeof(cell) <= line.length)
            cell = ((const VTermScreenCell *)line.bytes)[pos.col];
    }
    return cell;
}

- (int)lead:(int)index {
    while (index % _cols && [self cell:index].chars[0] == UINT32_MAX) index--;
    return index;
}

- (NSRange)selectionFrom:(int)start to:(int)end {
    int first = [self lead:MIN(start, end)];
    int last = [self lead:MAX(start, end)];
    int width = MIN([self cell:last].width, _cols - last % _cols);
    return NSMakeRange(first, last + width - first);
}

- (NSString *)textIn:(NSRange)range {
    NSMutableString *text = [NSMutableString new];
    int blanks = 0;
    for (int i = (int)range.location; i < NSMaxRange(range); i++) {
        if (i != range.location && i % _cols == 0) {
            int row = i / _cols - _offset;
            if (row < 0 || !vterm_state_get_lineinfo(vterm_obtain_state(_vt), row)->continuation)
                [text appendString:@"\n"];
            blanks = 0;
        }
        VTermScreenCell cell = [self cell:i];
        if (cell.chars[0] == UINT32_MAX) continue;
        if (!cell.chars[0]) { blanks++; continue; }
        for (int j = 0; j < blanks; j++) [text appendString:@" "];
        blanks = 0;
        [text appendString:CellText(cell.chars)];
    }
    return text;
}

- (void)showSamples:(NSArray<NSString *> *)samples {
    NSMutableString *s = [NSMutableString stringWithString:
        @"\033[32mlibvterm\033[0m  \033[38;2;141;154;174m/  glyph widths\033[0m\r\n\r\n"
         "GLYPH           UNICODE     WIDTH     CELLS     INLINE\r\n"];
    int colors[] = {37, 36, 34, 35, 32, 33, 31};
    int i = 0;
    for (NSString *sample in samples) {
        Glyph *g = [_fonts glyph:sample];
        int color = colors[i++ % 7];
        NSString *display = g.cells <= 15 ? sample : @"…";
        [s appendFormat:@"\033[%dm%@\033[0m\033[17G\033[38;2;153;166;185mU+%04X"
                         "\033[29G%5.2f\033[39G\033[%dm%3d\033[0m\033[49GA\033[%dm%@\033[0mB\r\n",
                         color, display, [sample characterAtIndex:0], g.width / _fonts.cellWidth,
                         color, g.cells, color, sample];
    }
    [s appendString:@"\r\n"];
    [self feed:[s dataUsingEncoding:NSUTF8StringEncoding]];
}
@end
