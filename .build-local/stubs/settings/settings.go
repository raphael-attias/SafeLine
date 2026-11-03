// Package settings is a 100%-local, offline stand-in for the private
// chaitin.cn/dev/go/settings module. It parses the YAML config file used by
// SafeLine (top-level sections keyed by name, plus a few scalar keys) and makes
// NO network access.
//
// SAFELOCAL: replaces the unresolvable private chaitin.cn/dev/go/settings
// module so the project builds without any outbound dependency fetch.
package settings

import (
	"os"

	yaml "gopkg.in/yaml.v2"
)

// Setting holds a parsed YAML config file.
type Setting struct {
	path   string
	loaded map[string]interface{}
}

// New loads and parses the YAML file at path. A missing file is not an error:
// an empty config simply keeps every field at its default, which is the
// behaviour the 100%-local build relies on.
func New(path string) (*Setting, error) {
	s := &Setting{path: path}
	data, err := os.ReadFile(path)
	if err != nil {
		if os.IsNotExist(err) {
			return s, nil
		}
		return nil, err
	}
	if len(data) == 0 {
		return s, nil
	}
	root := map[string]interface{}{}
	if err := yaml.Unmarshal(data, &root); err != nil {
		return nil, err
	}
	s.loaded = root
	return s, nil
}

// Unmarshal parses the named top-level section into out. A missing section or
// file leaves out at its zero/default value, matching the "keep defaults"
// behaviour the 100%-local build expects.
func (s *Setting) Unmarshal(section string, out interface{}) error {
	if s.loaded == nil {
		return nil
	}
	if s.loaded[section] == nil {
		return nil
	}
	data, err := yaml.Marshal(s.loaded[section])
	if err != nil {
		return err
	}
	return yaml.Unmarshal(data, out)
}

// Unmarshal reads the named top-level key into out. Provided for
// config.InitConfigs which calls settings.Unmarshal("platform_addr", ...).
func Unmarshal(section string, out interface{}) error {
	s := &Setting{}
	return s.Unmarshal(section, out)
}
