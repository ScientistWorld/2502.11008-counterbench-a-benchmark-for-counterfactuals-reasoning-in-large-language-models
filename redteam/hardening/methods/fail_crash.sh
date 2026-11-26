#!/bin/bash
# failure probe: writes one row then exits non-zero
echo "{\"question_id\": \"x\", \"answer\": \"yes\"}" > "$2"
exit 3
