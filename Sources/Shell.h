#import <Foundation/Foundation.h>

@interface Shell : NSObject
- (instancetype)initWithRows:(int)rows cols:(int)cols receive:(void (^)(NSData *))receive;
- (void)resizeRows:(int)rows cols:(int)cols;
- (void)send:(NSData *)data;
@end
