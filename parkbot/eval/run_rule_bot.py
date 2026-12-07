"""Run the rule bot on all 50 test questions and record answers + time.

Uses the sample lot layout as the truth, with a fresh timestamp so the
answers aren't cluttered with "data may be outdated".

Usage:  python eval/run_rule_bot.py   -> writes eval/rule_bot_results.csv
"""

import csv
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from fake_detector import SAMPLE_LOTS
from rule_bot import answer

status = {"updated": datetime.now().isoformat(timespec="seconds"), "lots": SAMPLE_LOTS}

with open(HERE / "questions.csv") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    start = time.perf_counter()
    row["rule_bot_answer"] = answer(row["question"], status)
    row["rule_bot_time_s"] = f"{time.perf_counter() - start:.6f}"

with open(HERE / "rule_bot_results.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

for row in rows:
    print(f"{row['id']:>2} | {row['question'][:45]:45} | {row['correct_answer'][:35]:35} | {row['rule_bot_answer']}")
