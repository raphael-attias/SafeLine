FROM chaitin/safeline-mgt:latest
COPY bin/mgt /app/mgt
RUN chmod +x /app/mgt && /app/mgt --help >/dev/null 2>&1 || true
