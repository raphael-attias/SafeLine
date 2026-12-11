package config

import (
	"fmt"
	"net/url"
	"os"

	"chaitin.cn/dev/go/settings"
)

type DBConfig struct {
	URL     string `yaml:"url"`
	LogSQL  bool   `yaml:"log_sql"`
	SSLMode bool   `yaml:"ssl_mode"`
}

func DefaultDBConfig() DBConfig {
	return DBConfig{
		URL:     "postgres://safeline-ce:safeline-ce@127.0.0.1/safeline-ce",
		LogSQL:  false,
		SSLMode: false,
	}
}

func (dbc *DBConfig) Load(setting *settings.Setting) error {
	if err := setting.Unmarshal("db", dbc); err != nil {
		return err
	}

	// SAFELOCAL: the compose stack (compose.yaml) publishes the PostgreSQL
	// DSN on MGT_PG. Honour it env-first so a host override reaches the
	// binary instead of falling back to the 127.0.0.1 default. DATABASE_URL
	// is kept as a back-compat alias (MGT_PG wins when both are set).
	if v, ok := os.LookupEnv("MGT_PG"); ok {
		dbc.URL = v
	}
	if v, ok := os.LookupEnv("DATABASE_URL"); ok {
		dbc.URL = v
	}
	if v, ok := os.LookupEnv("MGT_PG"); ok {
		dbc.URL = v
	}

	// Fail fast rather than silently dialing the 127.0.0.1 default: an empty
	// DSN here means misconfiguration, not a valid local dev setup.
	if dbc.URL == "" {
		return fmt.Errorf("SAFELOCAL: empty database URL (set MGT_PG or DATABASE_URL)")
	}

	dbURL, err := url.Parse(dbc.URL)
	if err != nil {
		return err
	}
	q := dbURL.Query()
	if !dbc.SSLMode {
		q.Set("sslmode", "disable")
	}
	dbURL.RawQuery = q.Encode()
	dbc.URL = dbURL.String()

	return nil
}
