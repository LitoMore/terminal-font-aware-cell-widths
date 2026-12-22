#import "Terminal.h"

@interface TerminalView : NSView <NSTextInputClient>
@property(nonatomic, readonly) Terminal *terminal;
@property(nonatomic, readonly) NSRange selection;
- (instancetype)initWithFrame:(NSRect)frame fonts:(Glyphs *)fonts samples:(NSArray *)samples;
- (void)startShell;
@end
