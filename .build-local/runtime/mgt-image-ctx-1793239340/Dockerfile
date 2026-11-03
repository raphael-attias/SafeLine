# local-pure mgt: official Chaitin base + our statically-linked patched mgt
# (telemetry + upgrade/version-check neutralized in Go source; GPL-3.0 preserved)
FROM chaitin/safeline-mgt:latest
COPY bin/mgt /app/mgt
RUN chmod +x /app/mgt && /app/mgt --help >/dev/null 2>&1 || true
