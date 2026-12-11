#!/usr/bin/env bash
# SAFELOCAL: assemble a single multi-arch manifest for safeline-mgt local-pure
# from the per-arch images, then verifies it. No network fetch of dependencies.
#
# Inputs (env, with sensible 100%-local defaults):
#   REGISTRY     registry host:port            (default reg.local:5000)
#   REPO         image name under REGISTRY     (default safeline-mgt)
#   TAG          unified tag                   (default 1.0.0)
#   MGT_AMD64    local amd64 image             (default safeline-mgt:local-pure)
#   MGT_ARM64    local arm64 image             (default safeline-mgt:local-pure-arm64)
#
# Steps: tag+push each arch -> buildx imagetools create the manifest -> inspect.
set -euo pipefail

REGISTRY="${REGISTRY:-reg.local:5000}"
REPO="${REPO:-safeline-mgt}"
TAG="${TAG:-1.0.0}"
MGT_AMD64="${MGT_AMD64:-safeline-mgt:local-pure}"
MGT_ARM64="${MGT_ARM64:-safeline-mgt:local-pure-arm64}"
UNIFIED="${REGISTRY}/${REPO}:${TAG}"

echo "[push-manifest] registry=$REGISTRY unified=$UNIFIED"

docker tag  "$MGT_AMD64" "${REGISTRY}/${REPO}:${TAG}-amd64"
docker push "${REGISTRY}/${REPO}:${TAG}-amd64"
docker tag  "$MGT_ARM64" "${REGISTRY}/${REPO}:${TAG}-arm64"
docker push "${REGISTRY}/${REPO}:${TAG}-arm64"

# One manifest referencing both per-arch tags.
docker buildx imagetools create -t "$UNIFIED" \
  "${REGISTRY}/${REPO}:${TAG}-amd64" \
  "${REGISTRY}/${REPO}:${TAG}-arm64"

echo "[push-manifest] inspect:"
docker buildx imagetools inspect "$UNIFIED"
echo "[push-manifest] OK -> $UNIFIED (linux/amd64 + linux/arm64)"
