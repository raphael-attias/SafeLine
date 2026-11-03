// Package errors is a 100%-local, offline stand-in for the private
// chaitin.cn/dev/go/errors module. It is functionally equivalent to
// golang.org/x/xerrors / pkg/errors for the API surface used by SafeLine and
// makes NO network access.
//
// SAFELOCAL: replaces the unresolvable private chaitin.cn/dev/go/errors module
// so the project builds without any outbound dependency fetch.
package errors

import (
	"errors"
	"fmt"
)

// New returns an error that formats as the given message.
func New(text string) error {
	return errors.New(text)
}

type wrap struct {
	inner  error
	prefix string
}

func (w *wrap) Error() string {
	if w.inner == nil {
		return w.prefix
	}
	return w.prefix + ": " + w.inner.Error()
}

func (w *wrap) Unwrap() error { return w.inner }

func (w *wrap) cause() error { return w.inner }

// Wrap annotates err with a static message.
func Wrap(err error, message string) error {
	if err == nil {
		return nil
	}
	return &wrap{inner: err, prefix: message}
}

// Wrapf annotates err with a formatted message.
func Wrapf(err error, format string, args ...interface{}) error {
	if err == nil {
		return nil
	}
	return &wrap{inner: err, prefix: fmt.Sprintf(format, args...)}
}

// Annotate annotates err with a static message.
func Annotate(err error, message string) error {
	return Wrap(err, message)
}

// Annotatef annotates err with a formatted message.
func Annotatef(err error, format string, args ...interface{}) error {
	return Wrapf(err, format, args...)
}

// Cause returns the root error wrapped inside err.
func Cause(err error) error {
	for err != nil {
		if u, ok := err.(interface{ cause() error }); ok {
			err = u.cause()
		} else {
			return err
		}
	}
	return nil
}
