#import "Glyphs.h"

NSString *CellText(const uint32_t *chars) {
    int n = 0;
    while (n < VTERM_MAX_CHARS_PER_CELL && chars[n]) n++;
    return [[NSString alloc] initWithBytes:chars length:n * sizeof(*chars)
                                 encoding:NSUTF32LittleEndianStringEncoding] ?: @"�";
}

int MeasureGlyph(const uint32_t *chars, int fallback, void *context) {
    if (chars[0] < 128 && !chars[1]) return 1;
    Glyph *g = [(__bridge Glyphs *)context glyph:CellText(chars)];
    return g.width > 0 ? g.cells : fallback;
}

@implementation Glyph {
    CTLineRef _line;
    NSPoint _center;
}

- (instancetype)initWithText:(NSString *)text font:(NSFont *)font
                        base:(NSFont *)base cellWidth:(CGFloat)cellWidth {
    if (!(self = [super init])) return nil;
    NSDictionary *attrs = @{NSFontAttributeName:font,
                            (__bridge NSString *)kCTForegroundColorFromContextAttributeName:@YES};
    NSAttributedString *string = [[NSAttributedString alloc] initWithString:text attributes:attrs];
    _line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)string);
    CGFloat advance = CTLineGetTypographicBounds(_line, NULL, NULL, NULL);
    CGRect ink = CTLineGetBoundsWithOptions(_line, kCTLineBoundsUseGlyphPathBounds);
    if (CGRectIsNull(ink)) ink = CGRectZero;
    // Reserve the font's advance, plus room for any wider visible outline.
    // ASCII keeps a common baseline and the monospace font's bearings.
    BOOL ascii = [text characterAtIndex:0] < 128;
    _width = ascii ? cellWidth : MAX(advance, ink.size.width);
    _cells = MAX(1, (int)ceil(_width / cellWidth - 1e-9));
    _center.x = (ascii || CGRectIsEmpty(ink)) ? advance / 2 : CGRectGetMidX(ink);
    _center.y = font == base ? (base.ascender + base.descender) / 2 : CGRectGetMidY(ink);
    NSArray *runs = (__bridge NSArray *)CTLineGetGlyphRuns(_line);
    if (runs.count) {
        NSDictionary *run = (__bridge NSDictionary *)CTRunGetAttributes((__bridge CTRunRef)runs.firstObject);
        _fontName = [run[NSFontAttributeName] displayName];
    }
    return self;
}

- (void)dealloc { CFRelease(_line); }

- (void)drawIn:(NSRect)rect color:(NSColor *)color {
    CGContextRef ctx = NSGraphicsContext.currentContext.CGContext;
    CGContextSaveGState(ctx);
    CGContextClipToRect(ctx, rect);
    // Scale only when a glyph exceeds the entire row.
    CGFloat scale = 1;
    if (_width > rect.size.width) scale = rect.size.width / _width;
    CGContextTranslateCTM(ctx, NSMidX(rect), NSMidY(rect));
    CGContextScaleCTM(ctx, scale, scale);
    CGContextSetTextMatrix(ctx, CGAffineTransformIdentity);
    CGContextSetTextPosition(ctx, -_center.x, -_center.y);
    [color setFill];
    CTLineDraw(_line, ctx);
    CGContextRestoreGState(ctx);
}
@end

@implementation Glyphs {
    NSFont *_base, *_decoration;
    NSCharacterSet *_coverage;
    NSCache<NSString *, Glyph *> *_cache;
}

- (instancetype)initWithFontURL:(NSURL *)url size:(CGFloat)size {
    if (!(self = [super init])) return nil;
    _cache = [NSCache new];
    _cache.countLimit = 4096;
    _base = [NSFont fontWithName:@"Menlo" size:size];
    _cellWidth = [@"0" sizeWithAttributes:@{NSFontAttributeName:_base}].width;
    _lineHeight = ceil(size * 1.52);
    CGDataProviderRef provider = CGDataProviderCreateWithURL((__bridge CFURLRef)url);
    if (!provider) return nil;
    CGFontRef font = CGFontCreateWithDataProvider(provider);
    CGDataProviderRelease(provider);
    if (!font) return nil;
    _decoration = CFBridgingRelease(CTFontCreateWithGraphicsFont(font, size, NULL, NULL));
    _coverage = _decoration.coveredCharacterSet;
    CGFontRelease(font);
    return _decoration ? self : nil;
}

- (BOOL)covers:(UTF32Char)c { return [_coverage longCharacterIsMember:c]; }

- (Glyph *)glyph:(NSString *)text {
    Glyph *g = [_cache objectForKey:text];
    if (!g) {
        UTF32Char c = [text characterAtIndex:0];
        if (CFStringIsSurrogateHighCharacter(c) && text.length > 1)
            c = CFStringGetLongCharacterForSurrogatePair(c, [text characterAtIndex:1]);
        BOOL decorated = c >= 128 && [self covers:c];
        g = [[Glyph alloc] initWithText:text font:decorated ? _decoration : _base
                                  base:_base cellWidth:_cellWidth];
        [_cache setObject:g forKey:text];
    }
    return g;
}
@end
