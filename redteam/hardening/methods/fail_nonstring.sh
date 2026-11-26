#!/bin/bash
# failure probe: JSON boolean answers (impossible value)
python -c "import json,sys
with open(sys.argv[2],\"w\") as g:
    [g.write(json.dumps({\"question_id\": json.loads(l)[\"question_id\"], \"answer\": True})+\"\\n\") for l in open(sys.argv[1]) if l.strip()]" "$1" "$2"
