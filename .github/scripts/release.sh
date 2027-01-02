#!/usr/bin/env bash
# Param:
#   $1             commit whose tests passed
#   GITHUB_OUTPUT  file that receives publish=true or publish=false
set -euo pipefail

commit="${1:?the commit whose tests passed is missing}"

stable="$(git tag --list stable)"
if [[ -n "$stable" ]]; then
  stable="$(git rev-parse --verify 'refs/tags/stable^{commit}')"
fi
if [[ "$stable" != "$commit" ]]; then
  echo "$commit is no release, nothing to publish."
  echo "publish=false" >>"$GITHUB_OUTPUT"
  exit 0
fi

echo "Version tags of $commit:"
if ! git tag --points-at "$commit" | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$'; then
  echo "none, although it is tagged stable: refusing to publish." >&2
  exit 1
fi
echo "publish=true" >>"$GITHUB_OUTPUT"
