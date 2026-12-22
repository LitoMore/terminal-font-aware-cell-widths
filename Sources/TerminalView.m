#import "TerminalView.h"
#import "Shell.h"

static const CGFloat inset = 24, footer = 132;

static NSColor *rgb(unsigned hex) {
    return [NSColor colorWithSRGBRed:(hex >> 16) / 255. green:((hex >> 8) & 255) / 255.
                                blue:(hex & 255) / 255. alpha:1];
}

static void fill(NSRect rect, unsigned hex) {
    [rgb(hex) setFill];
    NSRectFill(rect);
}

static void label(NSString *text, CGFloat x, CGFloat y, CGFloat size, unsigned hex) {
    [text drawAtPoint:NSMakePoint(x, y) withAttributes:@{
        NSForegroundColorAttributeName:rgb(hex),
        NSFontAttributeName:[NSFont monospacedSystemFontOfSize:size weight:NSFontWeightMedium]
    }];
}

@implementation TerminalView {
    Shell *_shell;
    NSString *_inspected, *_marked;
    int _anchor;
    BOOL _grid;
    NSButton *_gridButton;
    CGFloat _scrollRemainder;
}

- (instancetype)initWithFrame:(NSRect)frame fonts:(Glyphs *)fonts samples:(NSArray *)samples {
    if (!(self = [super initWithFrame:frame])) return nil;
    self.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    _terminal = [[Terminal alloc] initWithFonts:fonts
        rows:(frame.size.height - footer - inset) / fonts.lineHeight
        cols:(frame.size.width - 2 * inset) / fonts.cellWidth];
    _inspected = samples[4];
    [_terminal showSamples:samples];
    _gridButton = [NSButton checkboxWithTitle:@"Grid   ⌘G" target:self action:@selector(toggleGrid:)];
    [_gridButton sizeToFit];
    [_gridButton setFrameOrigin:NSMakePoint(frame.size.width - 144, 34)];
    _gridButton.autoresizingMask = NSViewMinXMargin | NSViewMaxYMargin;
    [self addSubview:_gridButton];
    NSButton *copy = [NSButton buttonWithTitle:@"Copy glyph" target:self action:@selector(copyGlyph:)];
    copy.frame = NSMakeRect(frame.size.width - 152, 66, 126, 32);
    copy.autoresizingMask = _gridButton.autoresizingMask;
    [self addSubview:copy];
    return self;
}

- (void)startShell {
    __weak TerminalView *weakSelf = self;
    _shell = [[Shell alloc] initWithRows:_terminal.rows cols:_terminal.cols receive:^(NSData *data) {
        TerminalView *view = weakSelf;
        if (!view) return;
        if (!data) {
            data = [@"\r\n[zsh exited]\r\n" dataUsingEncoding:NSUTF8StringEncoding];
            view->_shell = nil;
        }
        [view.terminal feed:data];
        view->_selection = NSMakeRange(0, 0);
        view.needsDisplay = YES;
    }];
    if (!_shell) [_terminal feed:[@"[forkpty failed]" dataUsingEncoding:NSUTF8StringEncoding]];
    _terminal.output = ^(NSData *data) { [weakSelf sendData:data]; };
}

- (void)sendData:(NSData *)data {
    _terminal.offset = 0;
    _selection = NSMakeRange(0, 0);
    [_shell send:data];
    self.needsDisplay = YES;
}

- (void)setFrameSize:(NSSize)size {
    [super setFrameSize:size];
    if (!_terminal) return;
    int cols = MAX(1, (int)((size.width - 2 * inset) / _terminal.fonts.cellWidth));
    int rows = MAX(1, (int)((size.height - footer - inset) / _terminal.fonts.lineHeight));
    if (cols == _terminal.cols && rows == _terminal.rows) return;
    [_terminal resizeRows:rows cols:cols];
    [_shell resizeRows:rows cols:cols];
    _selection = NSMakeRange(0, 0);
    self.needsDisplay = YES;
}

- (NSRect)rectForRow:(int)row col:(int)col width:(int)width {
    CGFloat w = _terminal.fonts.cellWidth, h = _terminal.fonts.lineHeight;
    return NSMakeRect(inset + col*w, NSHeight(self.bounds) - 16 - (row+1)*h, width*w, h);
}

- (NSColor *)color:(VTermColor)c {
    if (VTERM_COLOR_IS_DEFAULT_FG(&c)) return rgb(0xe1e6ee);
    if (VTERM_COLOR_IS_DEFAULT_BG(&c)) return rgb(0x10141b);
    vterm_screen_convert_color_to_rgb(_terminal.screen, &c);
    return rgb(c.rgb.red << 16 | c.rgb.green << 8 | c.rgb.blue);
}

- (void)drawRect:(NSRect)dirty {
    fill(self.bounds, 0x10141b);
    Glyphs *fonts = _terminal.fonts;
    int cols = _terminal.cols, rows = _terminal.rows;
    for (int row = 0; row < rows; row++) {
        for (int col = 0; col < cols;) {
            int index = row * cols + col;
            VTermScreenCell cell = [_terminal cell:index];
            int span = MIN(cols - col, MAX(1, cell.width));
            NSRect rect = [self rectForRow:row col:col width:span];
            col += span;
            if (cell.attrs.reverse || !VTERM_COLOR_IS_DEFAULT_BG(&cell.bg)) {
                [[self color:cell.attrs.reverse ? cell.fg : cell.bg] setFill];
                NSRectFill(rect);
            }
            if (NSLocationInRange(index, _selection)) fill(rect, 0x2d515d);
            if (!cell.chars[0] || cell.chars[0] == UINT32_MAX || cell.attrs.conceal) continue;
            NSColor *color = [self color:cell.attrs.reverse ? cell.bg : cell.fg];
            [[fonts glyph:CellText(cell.chars)] drawIn:rect color:color];
            if (cell.attrs.underline || cell.attrs.strike) {
                [color setFill];
                NSRectFill(NSMakeRect(rect.origin.x, rect.origin.y + (cell.attrs.strike ? NSHeight(rect)/2 : 2),
                                      NSWidth(rect), 1));
            }
        }
    }
    if (_grid) {
        [[rgb(0x9cabbf) colorWithAlphaComponent:0.22] setFill];
        for (int col = 0; col <= cols; col++)
            NSRectFillUsingOperation(NSMakeRect(inset + col*fonts.cellWidth, NSHeight(self.bounds) - 16 - rows*fonts.lineHeight,
                                                 0.7, rows*fonts.lineHeight), NSCompositingOperationSourceOver);
        for (int row = 0; row <= rows; row++)
            NSRectFillUsingOperation(NSMakeRect(inset, NSHeight(self.bounds) - 16 - row*fonts.lineHeight,
                                                 cols*fonts.cellWidth, 0.7), NSCompositingOperationSourceOver);
    }
    if (!_terminal.offset && _terminal.cursorVisible && _shell) {
        NSRect cursor = [self rectForRow:_terminal.cursor.row col:_terminal.cursor.col width:1];
        cursor.size.width = 2;
        fill(NSInsetRect(cursor, 0, 3), 0x7be3b3);
        if (_marked.length) label(_marked, cursor.origin.x+2, cursor.origin.y+3, 18, 0xffcc80);
    }
    [self drawInspector];
}

- (void)drawInspector {
    CGFloat width = NSWidth(self.bounds);
    fill(NSMakeRect(0, 0, width, footer), 0x191f29);
    fill(NSMakeRect(0, footer-1, width, 1), 0x303946);
    Glyphs *fonts = _terminal.fonts;
    Glyph *glyph = [fonts glyph:_inspected];
    CGFloat panel = MIN(380, width - 480);
    CGFloat step = MIN(40, (panel-24) / glyph.cells);
    CGFloat left = inset + (panel - step * glyph.cells) / 2;
    CGFloat zoom = step / fonts.cellWidth;
    for (int i = 0; i < glyph.cells; i++) {
        CGFloat x = left + i * step;
        fill(NSMakeRect(x, 37, step-1, 77), 0x213a3b);
        if (step >= 18) label([NSString stringWithFormat:@"%d", i+1], x + step/2 - (i<9 ? 4 : 7), 16, 11, 0x8fb5af);
    }
    CGContextRef ctx = NSGraphicsContext.currentContext.CGContext;
    CGContextSaveGState(ctx);
    CGContextTranslateCTM(ctx, left, 75);
    CGContextScaleCTM(ctx, zoom, zoom);
    [glyph drawIn:NSMakeRect(0, -fonts.lineHeight/2, glyph.cells*fonts.cellWidth, fonts.lineHeight)
            color:rgb(0x89efc1)];
    CGContextRestoreGState(ctx);
    CGFloat x = panel + 2*inset;
    uint32_t cp = 0;
    [[_inspected dataUsingEncoding:NSUTF32LittleEndianStringEncoding] getBytes:&cp length:sizeof(cp)];
    [NSGraphicsContext saveGraphicsState];
    NSRectClip(NSMakeRect(x, 0, width - x - 165, footer));
    label([NSString stringWithFormat:@"U+%04X   %@", cp, glyph.fontName], x, 92, 13, 0xa9b6c9);
    CGFloat units = glyph.width / fonts.cellWidth;
    label([NSString stringWithFormat:@"%.3f  →  %d cells", units, glyph.cells], x, 54, 22, 0xedf3fa);
    label([NSString stringWithFormat:@"%.2f / %.2f pt   ·   %.2f pt per side", glyph.width,
           fonts.cellWidth, (glyph.cells*fonts.cellWidth-glyph.width)/2], x, 25, 12, 0xa9b6c9);
    [NSGraphicsContext restoreGraphicsState];
}

- (void)toggleGrid:(id)sender {
    _grid = !_grid;
    _gridButton.state = _grid ? NSControlStateValueOn : NSControlStateValueOff;
    self.needsDisplay = YES;
}

- (int)indexAt:(NSEvent *)event {
    NSPoint p = [self convertPoint:event.locationInWindow fromView:nil];
    int x = floor((p.x-inset)/_terminal.fonts.cellWidth);
    int y = floor((NSHeight(self.bounds)-16-p.y)/_terminal.fonts.lineHeight);
    return MIN(_terminal.rows-1, MAX(0, y))*_terminal.cols + MIN(_terminal.cols-1, MAX(0, x));
}

- (void)mouseDown:(NSEvent *)event {
    [self.window makeFirstResponder:self];
    if ([self convertPoint:event.locationInWindow fromView:nil].y < footer) return;
    _anchor = [self indexAt:event];
    _selection = [_terminal selectionFrom:_anchor to:_anchor];
    VTermScreenCell cell = [_terminal cell:(int)_selection.location];
    if (cell.chars[0] > 32) _inspected = CellText(cell.chars);
    else _selection = NSMakeRange(0, 0);
    self.needsDisplay = YES;
}

- (void)mouseDragged:(NSEvent *)event {
    _selection = [_terminal selectionFrom:_anchor to:[self indexAt:event]];
    self.needsDisplay = YES;
}

- (void)scrollWheel:(NSEvent *)event {
    _scrollRemainder += event.scrollingDeltaY / (event.hasPreciseScrollingDeltas ? _terminal.fonts.lineHeight : 1);
    int delta = (int)_scrollRemainder;
    _scrollRemainder -= delta;
    if (!delta) return;
    int offset = _terminal.offset + delta;
    _terminal.offset = MAX(0, MIN(offset, _terminal.historyCount));
    _selection = NSMakeRange(0, 0);
    self.needsDisplay = YES;
}

- (void)copyText:(NSString *)text {
    [NSPasteboard.generalPasteboard clearContents];
    [NSPasteboard.generalPasteboard setString:text forType:NSPasteboardTypeString];
}

- (void)copyGlyph:(id)sender { [self copyText:_inspected]; }
- (void)copy:(id)sender {
    if (_selection.length) [self copyText:[_terminal textIn:_selection]];
}

- (void)paste:(id)sender {
    NSString *s = [NSPasteboard.generalPasteboard stringForType:NSPasteboardTypeString];
    if (!s.length) return;
    vterm_keyboard_start_paste(_terminal.vt);
    [self sendData:[s dataUsingEncoding:NSUTF8StringEncoding]];
    vterm_keyboard_end_paste(_terminal.vt);
}

- (BOOL)acceptsFirstResponder { return YES; }

- (void)keyDown:(NSEvent *)event {
    if (self.hasMarkedText) { [self interpretKeyEvents:@[event]]; return; }
    VTermKey key = VTERM_KEY_NONE;
    switch (event.keyCode) {
        case 36: case 76: key = VTERM_KEY_ENTER; break;
        case 48: key = VTERM_KEY_TAB; break;
        case 51: key = VTERM_KEY_BACKSPACE; break;
        case 53: key = VTERM_KEY_ESCAPE; break;
        case 117: key = VTERM_KEY_DEL; break;
        case 123: key = VTERM_KEY_LEFT; break;
        case 124: key = VTERM_KEY_RIGHT; break;
        case 125: key = VTERM_KEY_DOWN; break;
        case 126: key = VTERM_KEY_UP; break;
        case 115: key = VTERM_KEY_HOME; break;
        case 119: key = VTERM_KEY_END; break;
    }
    if (key) vterm_keyboard_key(_terminal.vt, key, VTERM_MOD_NONE);
    else if (event.modifierFlags & NSEventModifierFlagControl)
        [self sendData:[event.characters dataUsingEncoding:NSUTF8StringEncoding]];
    else [self interpretKeyEvents:@[event]];
}

static NSString *plain(id text) {
    return [text isKindOfClass:NSAttributedString.class] ? [text string] : text;
}

- (void)insertText:(id)text replacementRange:(NSRange)range {
    [self unmarkText];
    [self sendData:[plain(text) dataUsingEncoding:NSUTF8StringEncoding]];
}
- (void)insertText:(id)text { [self insertText:text replacementRange:NSMakeRange(NSNotFound, 0)]; }
- (void)setMarkedText:(id)text selectedRange:(NSRange)selection replacementRange:(NSRange)range {
    _marked = plain(text);
    self.needsDisplay = YES;
}
- (void)unmarkText { _marked = nil; self.needsDisplay = YES; }
- (BOOL)hasMarkedText { return _marked.length > 0; }
- (NSRange)markedRange { return NSMakeRange(self.hasMarkedText ? 0 : NSNotFound, _marked.length); }
- (NSRange)selectedRange { return NSMakeRange(_marked.length, 0); }
- (NSArray *)validAttributesForMarkedText { return @[]; }
- (NSAttributedString *)attributedSubstringForProposedRange:(NSRange)range actualRange:(NSRangePointer)actual { return nil; }
- (NSUInteger)characterIndexForPoint:(NSPoint)point { return NSNotFound; }
- (NSRect)firstRectForCharacterRange:(NSRange)range actualRange:(NSRangePointer)actual {
    NSRect cursor = [self rectForRow:_terminal.cursor.row col:_terminal.cursor.col width:1];
    return [self.window convertRectToScreen:[self convertRect:cursor toView:nil]];
}
@end
