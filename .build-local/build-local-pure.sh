#!/usr/bin/env bash
# SAFELOCAL: 100%-local, no-network build of the SafeLine Go management
# binaries (mgt webserver + tcontrollerd).
#
# Why this script exists
# ---------------------
# The upstream project depends on three PRIVATE chaitin.cn modules
# (chaitin.cn/dev/go/{errors,log,settings}) that are not publicly resolvable,
# on a proprietary FVM C library (submodule/fvm, not in the repo / not
# fetchable offline), and on protoc-generated *pb.go files that the build
# system normally produces via `make proto`. All of that is unavailable in a
# 100%-local, no-network environment, so this script provides offline stand-ins:
#   * .build-local/stubs/{errors,log,settings}  -> replace the private modules
#   * .build-local/fvm/{include,lib}            -> stub libfvm.so/.a (no network)
#   * hand-written proto/website/*_pb.go        -> stand in for protoc output
#
# It applies the stub `replace` directives to a COPY of go.mod/go.sum, builds,
# then leaves the committed go.mod/go.sum untouched. No step performs a network
# fetch; everything is resolved from the local Go module cache + these stubs.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STUB="$ROOT/.build-local/stubs"
FVM="$ROOT/.build-local/fvm"
export GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=mod
export CGO_CFLAGS="-I$FVM/include"
export CGO_LDFLAGS="-L$FVM/lib -lfvm"

# 1. (Re)build the FVM stub static library.
echo "[build-local] building libfvm.a stub"
mkdir -p "$FVM/lib"
( cd "$FVM" && cc -c -I include -fPIC stub.c -o stub.o && ar rcs lib/libfvm.a stub.o )
# libfvm.go's #cgo LDFLAGS points at submodule/fvm/lib; mirror the stub there
# (this path is gitignored, so the repo stays clean).
mkdir -p "$ROOT/management/webserver/submodule/fvm/lib"
cp -f "$FVM/lib/libfvm.a" "$ROOT/management/webserver/submodule/fvm/lib/libfvm.a"

patch_gomod() {
  local dir="$1"
  local gof="$dir/go.mod"
  local gsf="$dir/go.sum"
  # back up
  cp -f "$gof" "$ROOT/management/.build-go.mod.$(basename "$dir").bak"
  cp -f "$gsf" "$ROOT/management/.build-go.sum.$(basename "$dir").bak"
  # append replace directives for the three private modules
  cat >> "$gof" <<EOF

// SAFELOCAL: offline replace of the private chaitin.cn/dev/go modules.
replace chaitin.cn/dev/go/errors => $STUB/errors
replace chaitin.cn/dev/go/log => $STUB/log
replace chaitin.cn/dev/go/settings => $STUB/settings
EOF
}

# 2. webserver (mgt)
patch_gomod "$ROOT/management/webserver"
( cd "$ROOT/management/webserver" && go build -o /tmp/mgt-safeline . )
echo "[build-local] mgt webserver -> /tmp/mgt-safeline"

# 3. tcontrollerd (CGO off; only needs the 3 stub modules, no fvm)
( cd "$ROOT/management/tcontrollerd"
  # tcontrollerd's go.mod pins yaml.v2 v2.4.0 which is not in the offline cache;
  # point it at the cached v2.2.8 for the local build only.
  sed -i.bak 's#gopkg.in/yaml.v2 v2.4.0#gopkg.in/yaml.v2 v2.2.8#' go.mod
  cat >> go.mod <<EOF

// SAFELOCAL: offline replace of the private chaitin.cn/dev/go modules.
replace chaitin.cn/dev/go/errors => $STUB/errors
replace chaitin.cn/dev/go/log => $STUB/log
replace chaitin.cn/dev/go/settings => $STUB/settings
EOF
  go build -o /tmp/tcontrollerd .
)
echo "[build-local] tcontrollerd -> /tmp/tcontrollerd"

# 4. restore the committed go.mod/go.sum so the repo carries only source patches
cp -f "$ROOT/management/.build-go.mod.webserver.bak"   "$ROOT/management/webserver/go.mod"
cp -f "$ROOT/management/.build-go.sum.webserver.bak"   "$ROOT/management/webserver/go.sum"
cp -f "$ROOT/management/.build-go.mod.tcontrollerd.bak" "$ROOT/management/tcontrollerd/go.mod"
cp -f "$ROOT/management/.build-go.sum.tcontrollerd.bak" "$ROOT/management/tcontrollerd/go.sum"
echo "[build-local] done; go.mod/go.sum restored to committed state"
