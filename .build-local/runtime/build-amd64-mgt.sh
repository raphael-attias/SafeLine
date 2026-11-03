#!/usr/bin/env bash
set -euo pipefail
cd /src/management/webserver
export GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=mod CGO_ENABLED=1
FVM=/src/.build-local/fvm
# 1. build fvm stub with native gcc (linux/amd64 in this container)
mkdir -p submodule/fvm/lib
gcc -static -I "$FVM/include" -fPIC -c "$FVM/stub.c" -o /tmp/stub.o
ar rcs submodule/fvm/lib/libfvm.a /tmp/stub.o
cp -f submodule/fvm/lib/libfvm.a "$FVM/lib/libfvm.a" 2>/dev/null || true
export CGO_CFLAGS="-I$FVM/include"
export CGO_LDFLAGS="-L$PWD/submodule/fvm/lib -lfvm"
# 2. start from a CLEAN go.mod (from git) then append /src replaces
git -C /src checkout -- go.mod go.sum 2>/dev/null || true
cat >> go.mod <<'EOF'

replace chaitin.cn/dev/go/errors => /src/.build-local/stubs/errors
replace chaitin.cn/dev/go/log => /src/.build-local/stubs/log
replace chaitin.cn/dev/go/settings => /src/.build-local/stubs/settings
EOF
# 3. build patched mgt for linux/amd64
go build -ldflags "-extldflags '-static'" -o /out/mgt-safeline-amd64 .
echo "BUILD_OK"
ls -la /out/mgt-safeline-amd64
# 4. restore clean go.mod/go.sum on host
git -C /src checkout -- go.mod go.sum 2>/dev/null || true
