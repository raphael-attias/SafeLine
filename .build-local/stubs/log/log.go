// Package log is a 100%-local, offline stand-in for the private
// chaitin.cn/dev/go/log module. It is a thin registry wrapper over
// github.com/sirupsen/logrus and makes NO network access.
//
// SAFELOCAL: replaces the unresolvable private chaitin.cn/dev/go/log module so
// the project builds without any outbound dependency fetch.
package log

import (
	"io"
	"os"
	"sync"

	"github.com/sirupsen/logrus"
)

// Logger aliases logrus.Logger so every logrus method (Info, Warn, Fatalln,
// WithError, ...) is available on the value returned by GetLogger.
type Logger = logrus.Logger

// TextFormatter aliases logrus.TextFormatter.
type TextFormatter = logrus.TextFormatter

// AllLoggers is the sentinel key that addresses every registered logger.
const AllLoggers = ""

var (
	regMu    sync.RWMutex
	registry = map[string]*logrus.Logger{}
)

// GetLogger returns the named logger, creating and registering it on first use.
// The empty name resolves to the AllLoggers global logger.
func GetLogger(name string) *Logger {
	regMu.RLock()
	l, ok := registry[name]
	regMu.RUnlock()
	if ok {
		return l
	}

	regMu.Lock()
	defer regMu.Unlock()
	if l, ok = registry[name]; ok {
		return l
	}
	l = logrus.New()
	registry[name] = l
	return l
}

// ParseLevel parses a log level string.
func ParseLevel(level string) (logrus.Level, error) {
	return logrus.ParseLevel(level)
}

// SetLevel applies lvl to the target logger, or to all loggers when target is
// AllLoggers.
func SetLevel(target string, lvl logrus.Level) {
	apply(target, func(l *logrus.Logger) { l.SetLevel(lvl) })
}

// SetFormatter applies f to the target logger, or to all loggers when target is
// AllLoggers.
func SetFormatter(target string, f logrus.Formatter) {
	apply(target, func(l *logrus.Logger) { l.SetFormatter(f) })
}

// SetOutput applies out to the target logger, or to all loggers when target is
// AllLoggers.
func SetOutput(target string, out io.Writer) {
	apply(target, func(l *logrus.Logger) { l.SetOutput(out) })
}

// AddHook attaches h to the target logger, or to all loggers when target is
// AllLoggers.
func AddHook(target string, h logrus.Hook) {
	apply(target, func(l *logrus.Logger) { l.AddHook(h) })
}

func apply(target string, fn func(*logrus.Logger)) {
	if target == AllLoggers {
		regMu.RLock()
		defer regMu.RUnlock()
		for _, l := range registry {
			fn(l)
		}
		return
	}
	fn(GetLogger(target))
}

// LockOutput is an io.Writer that serialises concurrent writes to out so that
// multiple loggers sharing the same output file never interleave lines.
type LockOutput struct {
	mu  sync.Mutex
	out io.Writer
}

func (o *LockOutput) Write(p []byte) (int, error) {
	o.mu.Lock()
	defer o.mu.Unlock()
	return o.out.Write(p)
}

// NewLockOutput wraps w in a LockOutput.
func NewLockOutput(w io.Writer) *LockOutput {
	return &LockOutput{out: w}
}

type errorStackHook struct {
	enable bool
}

func (h *errorStackHook) Levels() []logrus.Level {
	return []logrus.Level{logrus.ErrorLevel}
}

func (h *errorStackHook) Fire(entry *logrus.Entry) error {
	if !h.enable {
		return nil
	}
	entry.Data["stack"] = "unavailable in 100%-local log shim"
	return nil
}

// NewErrorStackHook returns a hook that annotates error-level entries. The
// offline shim does not capture stack traces but keeps the API and the error
// behaviour intact.
func NewErrorStackHook(enable bool) logrus.Hook {
	return &errorStackHook{enable: enable}
}

// --- package-level convenience loggers (used by a few call sites) ---

func init() {
	// Make sure a global logger exists so package-level shortcuts work even
	// before any named logger is created.
	_ = GetLogger(AllLoggers)
}

func Infof(format string, args ...interface{}) { GetLogger(AllLoggers).Infof(format, args...) }

func Warnf(format string, args ...interface{}) { GetLogger(AllLoggers).Warnf(format, args...) }

// Package-level no-arg convenience loggers (used by a few call sites that do
// not use a named logger). They delegate to the global AllLoggers logger.
func Debugf(format string, args ...interface{}) { GetLogger(AllLoggers).Debugf(format, args...) }
func Warn(args ...interface{})                 { GetLogger(AllLoggers).Warn(args...) }
func Info(args ...interface{})                 { GetLogger(AllLoggers).Info(args...) }
func Error(args ...interface{})                { GetLogger(AllLoggers).Error(args...) }
func Fatal(args ...interface{})                { GetLogger(AllLoggers).Fatal(args...) }
func Panic(args ...interface{})                { GetLogger(AllLoggers).Panic(args...) }

// ensure os is referenced for future expansion (output wiring lives in caller).
var _ = os.Stdout
