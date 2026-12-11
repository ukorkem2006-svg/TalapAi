#!/bin/bash
cd "$(dirname "$0")" || exit 1
export OPEN_PATH=/admin/login
exec /bin/bash ./start.command
