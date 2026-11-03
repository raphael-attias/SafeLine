#!/bin/bash

set -e

USER="detector"
GROUP="mario:minion"
BIN_DIR="/detector"
RES_DIR="/resources/detector"
LOG_DIR="${LOG_DIR:-/logs/detector}"
CONFIG_DIR="$BIN_DIR/config"
LIB_FILE="libfusion2.so"
CONFIG_FILE="snserver.yml"
DETECTOR_FILE="detector.yml"
IPDB_FILE="GeoLite2-City.mmdb"
MIN_FUSION2_VERSION="5.2.12"

mkdir -p "$CONFIG_DIR" "$RES_DIR"
chmod 700 "$CONFIG_DIR"
chown -Rh "$USER" "$RES_DIR"
mkdir -p "$LOG_DIR"
chown "$USER" "$LOG_DIR"

check_version() {
    local version="$1"
    [ -n "$version" ] || return 1
    local version_compare="$MIN_FUSION2_VERSION"$'\n'"${version%-*}"
    [ "$(sort --version-sort <<<"$version_compare")" = "$version_compare" ]
}

migrate_lmdb() {
    [ ! -f "$CONFIG_DIR/override.yml" -a -f "$CONFIG_DIR/data.mdb" ] || return 0
    local key="$(echo -n ss_fusion_library_version|xxd -p)"
    local version="$(mdb_dump "$CONFIG_DIR"|grep -A1 "$key"|tail -1|xxd -r -p)"
    check_version "$version" || return
    local fusion_sofile="./config/$LIB_FILE.$version"
    [ -f "$RES_DIR/$fusion_sofile" ] || return 0
    echo "fusion_sofile: $fusion_sofile" > "$CONFIG_DIR/override.yml"
    chown "$USER" "$CONFIG_DIR/override.yml"
}

check_libfile() {
    chmod +x "$BIN_DIR/$LIB_FILE"
    cp -v "$BIN_DIR/$LIB_FILE" "$CONFIG_DIR/$LIB_FILE"
}

load_custom_conf() {
   A_FILE="$BIN_DIR/$CONFIG_FILE"
   B_FILE="$RES_DIR/$DETECTOR_FILE"
   OUTPUT_FILE="$BIN_DIR/$DETECTOR_FILE"
   cp -v "$A_FILE" "$OUTPUT_FILE"
   if [ -f "$B_FILE" ]; then
        while IFS= read -r line; do
            if ! [ -n "$line" ]; then
             continue
            fi
            if echo "$line" | grep -q "^ *#"; then
              continue
            fi
            key=$(echo "$line" | awk '{print $1}')
            value=$(echo "$line" | awk '{$1=""; print $0}')
            sed -i "/$key/d" "$OUTPUT_FILE"
            echo -e "\n"$key $value >> "$OUTPUT_FILE"
        done < "$B_FILE"
   else
       echo "no $B_FILE file"
       echo -e "# bind_addr: x.x.x.x \n# listen_port: 8000" > $B_FILE
   fi
}

reset_listen_sock() {
    local address="${SNSERVER_LISTEN_ADDRESS:-unix:/detector/snserver.sock}"
    local sock=""

    if [[ "$address" =~ ^unix:/ ]]; then
        sock="${address:5}"
    fi

    if [[ "$sock" != "" ]]; then
        rm -rf "$sock"
    fi
}

load_custom_conf
migrate_lmdb
check_libfile
#copy_files
reset_listen_sock

#cd "$BIN_DIR"
exec "$BIN_DIR"/koopa
