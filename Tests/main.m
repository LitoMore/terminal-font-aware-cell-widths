#import "TerminalView.h"
#include <assert.h>

static void feed(Terminal *term, NSString *text) {
    [term feed:[text dataUsingEncoding:NSUTF8StringEncoding]];
}

static NSString *screenText(Terminal *term) {
    return [term textIn:NSMakeRange(0, term.rows * term.cols)];
}

// Check the actual ink at 8x resolution, independently of the width callback.
static void checkCentering(Glyphs *fonts, NSString *sample) {
    Glyph *g = [fonts glyph:sample];
    CGFloat width = g.cells * fonts.cellWidth;
    int pixels = (int)ceil(width * 8);
    NSBitmapImageRep *rep = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:pixels pixelsHigh:256 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
        isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithBitmapImageRep:rep];
    CGContextScaleCTM(NSGraphicsContext.currentContext.CGContext, 8, 8);
    [g drawIn:NSMakeRect(0, 0, width, 32) color:NSColor.whiteColor];
    [NSGraphicsContext restoreGraphicsState];
    int first = pixels, last = -1;
    for (int y = 0; y < 256; y++) {
        unsigned char *row = rep.bitmapData + y * rep.bytesPerRow;
        for (int x = 0; x < pixels; x++) {
            if (row[x*4+3] < 64) continue;
            first = MIN(first, x);
            last = MAX(last, x);
        }
    }
    assert(last > first && abs(first - (pixels-1-last)) <= 2);
}

static void checkModel(Glyphs *fonts) {
    Glyph *amd = [fonts glyph:@""];
    printf("Menlo %.5f pt, AMD %.5f pt, %.5f cells -> %d\n",
           fonts.cellWidth, amd.width, amd.width/fonts.cellWidth, amd.cells);
    assert(amd.cells == 7);
    assert([fonts glyph:@"A"].cells == 1);
    assert([fonts glyph:@"中"].cells == 2);
    assert([fonts glyph:@"😊"].cells == 2);
    assert([fonts glyph:@"\uF44F"].cells == 11);
    checkCentering(fonts, @"");
    checkCentering(fonts, @"\uEFAB");

    Terminal *term = [[Terminal alloc] initWithFonts:fonts rows:4 cols:18];
    feed(term, @"AB");
    assert(term.cursor.col == 9 && [term cell:1].width == 7);
    __block NSString *reply;
    term.output = ^(NSData *data) { reply = [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding]; };
    feed(term, @"\033[6n");
    assert([reply isEqual:@"\033[1;10R"]);
    assert([term cell:8].chars[0] == 'B');
    for (int i = 1; i <= 7; i++) {
        NSRange range = [term selectionFrom:i to:i];
        assert(NSEqualRanges(range, NSMakeRange(1, 7)));
        assert([[term textIn:range] isEqual:@""]);
    }
    assert([[term textIn:[term selectionFrom:8 to:3]] isEqual:@"B"]);
    feed(term, @"\033[5GX");
    assert([[term textIn:NSMakeRange(0, 9)] isEqual:@"A   X   B"]);
    feed(term, @"\rAB\033[4G\033[K");
    assert([[term textIn:NSMakeRange(0, 18)] isEqual:@"A"]);
    feed(term, @"\rAB\033[2G\033[4h\033[4l");
    assert([[term textIn:NSMakeRange(0, 18)] isEqual:@"AB"]);
    assert([term cell:15].chars[0] == 'B');
    feed(term, @"\r\033[2K0123456789ab!");
    assert(term.cursor.row == 1 && term.cursor.col == 8);
    assert([[term textIn:NSMakeRange(0, 26)] isEqual:@"0123456789ab!"]);
    feed(term, @"\r\033[2K");
    [term resizeRows:4 cols:5];
    assert(![term cell:5].chars[0]);
    feed(term, @"\rX");
    assert([term cell:5].width == 5);
    assert(term.cursor.col == 1);
    [term resizeRows:4 cols:24];
    feed(term, @"\033[H\033[2Je");
    feed(term, @"\u0301中😊");
    assert(term.cursor.col == 5);
    assert([[term textIn:NSMakeRange(0,5)] isEqual:@"e\u0301中😊"]);
    feed(term, @"\033[H\033[2K\033[?2004hAB\b\b");
    assert(term.cursor.col == 1);
    feed(term, @"\033[1C");
    assert(term.cursor.col == 8);
    feed(term, @"\b \b");
    assert(term.cursor.col == 1 && ![term cell:2].chars[0]);
}

static void waitFor(BOOL (^condition)(void)) {
    NSDate *until = [NSDate dateWithTimeIntervalSinceNow:4];
    while (!condition() && until.timeIntervalSinceNow > 0)
        [NSRunLoop.mainRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.03]];
    assert(condition());
}

static void checkShell(Glyphs *fonts) {
    NSRect rect = NSMakeRect(0, 0, 952, 602);
    NSWindow *window = [[NSWindow alloc] initWithContentRect:rect styleMask:NSWindowStyleMaskTitled
                                                    backing:NSBackingStoreBuffered defer:NO];
    window.releasedWhenClosed = NO;
    TerminalView *view = [[TerminalView alloc] initWithFrame:rect fonts:fonts
        samples:@[@"A", @"\u754C", @"\uED1E", @"\uEFAB", @"\uEA76", @"\uF44F", @"\uEB8D"]];
    window.contentView = view;
    [view startShell];
    Terminal *term = view.terminal;
    waitFor(^BOOL{ return [screenText(term) containsString:@"❯"]; });
    NSEvent *event = [NSEvent mouseEventWithType:NSEventTypeLeftMouseDown
        location:NSMakePoint(24+4.5*fonts.cellWidth, NSHeight(rect)-16-7.5*fonts.lineHeight)
        modifierFlags:0 timestamp:0 windowNumber:window.windowNumber context:nil eventNumber:0 clickCount:1 pressure:1];
    [view mouseDown:event];
    assert(view.selection.length == 7);
    assert([[term textIn:view.selection] isEqual:@""]);
    NSBitmapImageRep *rep = [view bitmapImageRepForCachingDisplayInRect:rect];
    [view cacheDisplayInRect:rect toBitmapImageRep:rep];
    [[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@"build/preview.png" atomically:YES];
    int start = term.cursor.col;
    [view insertText:@"" replacementRange:NSMakeRange(NSNotFound, 0)];
    waitFor(^BOOL{ return term.cursor.col == start + 7; });
    vterm_keyboard_key(term.vt, VTERM_KEY_BACKSPACE, VTERM_MOD_NONE);
    waitFor(^BOOL{ return term.cursor.col == start; });
    [view insertText:@"printf 'L\\uEA76R\\n'\r" replacementRange:NSMakeRange(NSNotFound, 0)];
    waitFor(^BOOL{ return [screenText(term) containsString:@"LR"]; });
    printf("%s\n", screenText(term).UTF8String);
    [view insertText:@"exit\r" replacementRange:NSMakeRange(NSNotFound, 0)];
    waitFor(^BOOL{ return [screenText(term) containsString:@"[zsh exited]"]; });
    [window close];
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSApp.appearance = [NSAppearance appearanceNamed:NSAppearanceNameDarkAqua];
        NSURL *url = [NSURL fileURLWithPath:@"Resources/SimpleIcons-Fit.otf"];
        Glyphs *fonts = [[Glyphs alloc] initWithFontURL:url size:20];
        checkModel(fonts);
        checkShell(fonts);
        puts("OK");
    }
    return 0;
}
