#import <Cocoa/Cocoa.h>
#import <vterm.h>

@interface Glyph : NSObject
@property(nonatomic, readonly) CGFloat width;
@property(nonatomic, readonly) int cells;
@property(nonatomic, readonly) NSString *fontName;
- (void)drawIn:(NSRect)rect color:(NSColor *)color;
@end

@interface Glyphs : NSObject
@property(nonatomic, readonly) CGFloat cellWidth;
@property(nonatomic, readonly) CGFloat lineHeight;
- (instancetype)initWithFontURL:(NSURL *)url size:(CGFloat)size;
- (BOOL)covers:(UTF32Char)c;
- (Glyph *)glyph:(NSString *)text;
@end

NSString *CellText(const uint32_t *chars);
int MeasureGlyph(const uint32_t *chars, int fallback, void *context);
