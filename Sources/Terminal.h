#import "Glyphs.h"

@interface Terminal : NSObject
@property(nonatomic, readonly) VTerm *vt;
@property(nonatomic, readonly) VTermScreen *screen;
@property(nonatomic, readonly) Glyphs *fonts;
@property(nonatomic, readonly) int rows, cols;
@property(nonatomic, readonly) VTermPos cursor;
@property(nonatomic) BOOL cursorVisible;
@property(nonatomic) int offset;
@property(nonatomic, readonly) int historyCount;
@property(nonatomic, copy) void (^output)(NSData *);
- (instancetype)initWithFonts:(Glyphs *)fonts rows:(int)rows cols:(int)cols;
- (void)resizeRows:(int)rows cols:(int)cols;
- (void)feed:(NSData *)data;
- (VTermScreenCell)cell:(int)index;
- (NSRange)selectionFrom:(int)start to:(int)end;
- (NSString *)textIn:(NSRange)range;
- (void)showSamples:(NSArray<NSString *> *)samples;
@end
