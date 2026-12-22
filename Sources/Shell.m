#import "Shell.h"
#include <util.h>
#include <sys/ioctl.h>

@implementation Shell {
    int _master;
    dispatch_source_t _reader;
    dispatch_queue_t _writer;
}

- (instancetype)initWithRows:(int)rows cols:(int)cols receive:(void (^)(NSData *))receive {
    if (!(self = [super init])) return nil;
    // Construct argv and env before fork. The child goes straight to exec.
    NSMutableDictionary *env = NSProcessInfo.processInfo.environment.mutableCopy;
    env[@"TERM"] = @"xterm-256color";
    env[@"TERM_PROGRAM"] = @"libvterm-demo";
    env[@"COLORTERM"] = @"truecolor";
    env[@"LANG"] = @"en_US.UTF-8";
    env[@"PS1"] = @"%F{4}%1~%f %F{2}❯%f ";
    if (![env[@"PATH"] containsString:@"/opt/homebrew/bin"])
        env[@"PATH"] = [@"/opt/homebrew/bin:/usr/local/bin:" stringByAppendingString:env[@"PATH"] ?: @"/bin:/usr/bin"];
    char **envp = calloc(env.count + 1, sizeof(char *));
    int i = 0;
    for (NSString *key in env)
        envp[i++] = strdup([NSString stringWithFormat:@"%@=%@", key, env[key]].UTF8String);
    struct winsize size = {.ws_row = rows, .ws_col = cols};
    pid_t pid = forkpty(&_master, NULL, NULL, &size);
    if (pid == 0) {
        char *argv[] = {"zsh", "-f", "-i", NULL};
        execve("/bin/zsh", argv, envp);
        _exit(127);
    }
    for (int j = 0; j < i; j++) free(envp[j]);
    free(envp);
    if (pid < 0) return nil;

    int fd = _master;
    _writer = dispatch_queue_create("libvterm-demo.pty.write", DISPATCH_QUEUE_SERIAL);
    _reader = dispatch_source_create(DISPATCH_SOURCE_TYPE_READ, fd, 0, dispatch_get_main_queue());
    __weak Shell *weakSelf = self;
    dispatch_source_set_event_handler(_reader, ^{
        char bytes[8192];
        ssize_t count = read(fd, bytes, sizeof(bytes));
        if (count > 0) receive([NSData dataWithBytes:bytes length:count]);
        else if (count == 0 || (errno != EINTR && errno != EAGAIN)) {
            [weakSelf stop];
            receive(nil);
        }
    });
    dispatch_queue_t writer = _writer;
    dispatch_source_set_cancel_handler(_reader, ^{
        dispatch_async(writer, ^{
            close(fd);
            waitpid(pid, NULL, 0);
        });
    });
    dispatch_resume(_reader);
    return self;
}

- (void)stop {
    if (_reader) dispatch_source_cancel(_reader);
    _master = -1;
}

- (void)dealloc { [self stop]; }

- (void)resizeRows:(int)rows cols:(int)cols {
    struct winsize size = {.ws_row = rows, .ws_col = cols};
    if (_master >= 0) ioctl(_master, TIOCSWINSZ, &size);
}

- (void)send:(NSData *)data {
    int fd = _master;
    if (fd < 0) return;
    dispatch_async(_writer, ^{
        const char *p = data.bytes;
        size_t length = data.length;
        while (length) {
            ssize_t n = write(fd, p, length);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) break;
            p += n;
            length -= n;
        }
    });
}
@end
