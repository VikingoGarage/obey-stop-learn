#!/bin/sh
# Finds a working Python 3 and runs the brake. Without Python it does nothing.
here=$(dirname "$0")
for p in python3 python py; do
  if "$p" -c "import sys; sys.exit(sys.version_info < (3, 8))" >/dev/null 2>&1 </dev/null; then
    exec "$p" "$here/brake.py"
  fi
done
echo "obey-stop-learn: Python 3.8+ not found, the brake is off" >&2
exit 0
