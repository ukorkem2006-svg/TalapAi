#!/bin/bash
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then PY=python3; elif command -v python >/dev/null 2>&1; then PY=python; else
  echo "Python 3.10 немесе жаңасы қажет. https://www.python.org/downloads/ сайтынан орнатыңыз."
  read -n 1 -s -r -p "Жабу үшін кез келген пернені басыңыз"; exit 1
fi
"$PY" run_dev.py
status=$?
if [ "$status" -ne 0 ]; then
  read -n 1 -s -r -p "Қате болды. Жабу үшін кез келген пернені басыңыз"
fi
exit "$status"
