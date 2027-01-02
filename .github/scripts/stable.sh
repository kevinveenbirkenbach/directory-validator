#!/usr/bin/env bash
# Param:
#   $1  tag whose tests passed
set -euo pipefail

tag="${1:?the tag whose tests passed is missing}"

git fetch --quiet --tags --force origin
highest="$(git tag --list --sort=version:refname | sed -nE '/^v[0-9]+\.[0-9]+\.[0-9]+$/p' | tail -n 1)"
if [[ "$tag" != "$highest" ]]; then
  echo "$tag is not the highest release, stable stays where it is."
  exit 0
fi
git tag --force stable "$tag"
git push --force origin refs/tags/stable
