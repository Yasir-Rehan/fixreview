#!/bin/sh
# fixreview container entrypoint.
#   run <manifest.toml> [...]   run fixreview (manifests and PoCs are read from /work, the mounted repo)
#   clone <git-url> <name>      clone a target repo into the clones volume (/clones/<name>)
#   mutants                     write the SYNTHETIC mutant commits into the clones (cases/dev/mutants)
#   test                        run the unit tests
#   versions                    print tool versions
#   anything else               run it as a command (e.g. sh)
set -e
case "${1:-help}" in
  run)      shift; exec python -I /opt/fixreview/fixreview/cli.py run "$@" ;;
  clone)    shift; exec git clone "$1" "/clones/$2" ;;
  mutants)  shift; exec python -I /work/cases/dev/mutants/make_mutants.py "$@" ;;
  test)     if [ -d /work/tests ] && [ -d /work/cases ]; then cd /work; else cd /opt/fixreview; fi
            exec python -m pytest tests -q -p no:cacheprovider ;;
  versions) python --version; git --version; forge --version | head -1; echo "slither $("$FIXREVIEW_SLITHER" --version)"
            echo "FFI: off unless a manifest sets allow_ffi = true (only for repos you trust)" ;;
  help|-h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//' ;;
  *)        exec "$@" ;;
esac
