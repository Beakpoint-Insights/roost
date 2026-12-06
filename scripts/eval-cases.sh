#!/usr/bin/env bash
# Prints the eval cases a change should run, one name per line.
#
# Usage: scripts/eval-cases.sh --all
#        scripts/eval-cases.sh <base-sha> <head-sha>
#
# A change to roost-config, examples/config.example.yml or the plugin manifest can
# change every skill's behaviour, so it runs every case. A change to the example
# voice file, examples/release-notes-voice.md, runs the cases tagged release-notes,
# which read it through the example config. A change to another file in
# examples/ runs the cases whose prompt names it. A change to skills/<name>/
# runs the cases tagged <name>. A change to the plugin's hooks, hooks/, runs
# the cases tagged hooks. A change to evals/<case>/ runs that case.
set -euo pipefail

cd "$(dirname "$0")/.."

all_cases() {
  for f in evals/*/prompt.md; do basename "$(dirname "$f")"; done
}

# The cases whose prompt names the file $1.
cases_naming() {
  for f in evals/*/prompt.md; do
    if grep -q -F "$1" "$f"; then basename "$(dirname "$f")"; fi
  done
}

# The cases whose front-matter tags include $1.
cases_tagged() {
  for f in evals/*/prompt.md; do
    if awk 'NR == 1 { next } /^---$/ { exit } /^tags:/ { print }' "$f" | grep -q -E "[[, ]$1[], ]"; then
      basename "$(dirname "$f")"
    fi
  done
}

if [[ "${1:-}" == "--all" ]]; then
  all_cases
  exit 0
fi

base=$1
head=$2

git diff --name-only "$base...$head" | while IFS= read -r path; do
  case "$path" in
    skills/roost-config/*|examples/config.example.yml|.claude-plugin/*)
      all_cases ;;
    examples/release-notes-voice.md)
      cases_naming "$path"
      cases_tagged release-notes ;;
    examples/*)
      cases_naming "$path" ;;
    skills/*/*)
      skill=${path#skills/}
      cases_tagged "${skill%%/*}" ;;
    hooks/*)
      cases_tagged hooks ;;
    evals/results/*) ;;
    evals/*/*)
      case_dir=${path#evals/}
      case_dir=${case_dir%%/*}
      # A deleted case has nothing to run.
      if [[ -f "evals/$case_dir/prompt.md" ]]; then echo "$case_dir"; fi ;;
  esac
done | sort -u
