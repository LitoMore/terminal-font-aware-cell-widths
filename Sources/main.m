#import "TerminalView.h"
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>

@interface App : NSObject <NSApplicationDelegate>
@property(nonatomic, strong) NSMutableSet<NSWindow *> *windows;
@end

@implementation App

- (void)openSession:(NSURL *)url {
    NSURL *bundled = [NSBundle.mainBundle URLForResource:@"SimpleIcons-Fit" withExtension:@"otf"];
    Glyphs *fonts = [[Glyphs alloc] initWithFontURL:url ?: bundled size:20];
    if (!fonts) {
        NSAlert *alert = [NSAlert new];
        alert.messageText = @"Could not open this font";
        [alert runModal];
        return;
    }
    NSArray *samples = @[@"A", @"\u754C", @"\uED1E", @"\uEFAB", @"\uEA76", @"\uF44F", @"\uEB8D"];
    if (url) {
        NSMutableArray *custom = [NSMutableArray arrayWithObjects:@"A", @"\u754C", nil];
        for (int c = 0xe000; c <= 0xf8ff && custom.count < 7; c++) {
            if ([fonts covers:c]) [custom addObject:[NSString stringWithFormat:@"%C", (unichar)c]];
        }
        while (custom.count < 7) [custom addObject:samples[custom.count]];
        samples = custom;
    }
    NSRect rect = NSMakeRect(0, 0, 952, 602);
    NSWindow *window = [[NSWindow alloc] initWithContentRect:rect
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable |
                  NSWindowStyleMaskMiniaturizable backing:NSBackingStoreBuffered defer:NO];
    window.title = [NSString stringWithFormat:@"libvterm Demo   —   zsh   ·   %@", url ? url.lastPathComponent : @"Simple Icons Fit"];
    window.contentMinSize = NSMakeSize(800, 430);
    window.releasedWhenClosed = NO;
    TerminalView *view = [[TerminalView alloc] initWithFrame:rect fonts:fonts samples:samples];
    window.contentView = view;
    [window center];
    if (NSApp.keyWindow) [window cascadeTopLeftFromPoint:NSMakePoint(NSMinX(NSApp.keyWindow.frame)+22,
                                                                      NSMaxY(NSApp.keyWindow.frame)-22)];
    [_windows addObject:window];
    [window makeKeyAndOrderFront:nil];
    [window makeFirstResponder:view];
    [view startShell];
}

- (void)newSession:(id)sender { [self openSession:nil]; }
- (void)chooseFont:(id)sender {
    NSOpenPanel *panel = [NSOpenPanel openPanel];
    panel.allowedContentTypes = @[[UTType typeWithFilenameExtension:@"otf"], [UTType typeWithFilenameExtension:@"ttf"]];
    panel.prompt = @"Open in New Window";
    if ([panel runModal] == NSModalResponseOK) [self openSession:panel.URL];
}
- (void)closed:(NSNotification *)notice { [_windows removeObject:notice.object]; }

- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    if ([NSFileManager.defaultManager.currentDirectoryPath isEqual:@"/"])
        [NSFileManager.defaultManager changeCurrentDirectoryPath:NSHomeDirectory()];
    _windows = [NSMutableSet new];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(closed:)
                                               name:NSWindowWillCloseNotification object:nil];
    NSApp.appearance = [NSAppearance appearanceNamed:NSAppearanceNameDarkAqua];
    NSApp.mainMenu = [NSMenu new];
    NSString *appName = [NSBundle.mainBundle objectForInfoDictionaryKey:@"CFBundleName"];
    NSMenu *app = [[NSMenu alloc] initWithTitle:appName];
    [NSApp.mainMenu addItemWithTitle:appName action:nil keyEquivalent:@""].submenu = app;
    [app addItemWithTitle:[@"Quit " stringByAppendingString:appName] action:@selector(terminate:) keyEquivalent:@"q"];
    NSMenu *file = [[NSMenu alloc] initWithTitle:@"Terminal"];
    [NSApp.mainMenu addItemWithTitle:@"Terminal" action:nil keyEquivalent:@""].submenu = file;
    [file addItemWithTitle:@"New Window" action:@selector(newSession:) keyEquivalent:@"n"];
    [file addItemWithTitle:@"Open Ornament Font…" action:@selector(chooseFont:) keyEquivalent:@"o"];
    [file addItemWithTitle:@"Close Window" action:@selector(performClose:) keyEquivalent:@"w"];
    NSMenu *edit = [[NSMenu alloc] initWithTitle:@"Edit"];
    [NSApp.mainMenu addItemWithTitle:@"Edit" action:nil keyEquivalent:@""].submenu = edit;
    [edit addItemWithTitle:@"Copy" action:@selector(copy:) keyEquivalent:@"c"];
    [edit addItemWithTitle:@"Paste" action:@selector(paste:) keyEquivalent:@"v"];
    [edit addItemWithTitle:@"Toggle Grid" action:@selector(toggleGrid:) keyEquivalent:@"g"];
    [self openSession:nil];
    [NSApp activate];
}

- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)application { return YES; }
@end

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        App *delegate = [App new];
        NSApp.delegate = delegate;
        [NSApp run];
        (void)delegate.windows;
    }
    return 0;
}
