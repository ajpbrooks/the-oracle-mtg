"""Print row count of the stage1_llm_cache table (or NA). Used by run_states.sh
to expose mid-run recreation of an EMPTY cache vs a populated one."""
import sqlite3, sys
try:
    n = sqlite3.connect(sys.argv[1]).execute(
        "select count(*) from stage1_llm_cache").fetchone()[0]
    print(n)
except Exception as e:  # table missing / not a db
    print(f"NA({type(e).__name__})")
