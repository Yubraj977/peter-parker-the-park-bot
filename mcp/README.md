# ParkBot: MCP server + chatbot

Part of the CSC 434 ParkBot project. The detector writes `status.json` every 5 seconds; this folder turns it into tools an LLM can call, plus a rule-based bot for comparison.

```
detector → status.json → server.py (MCP tools) → Claude Desktop → "Lot B: 5 of 7 free"
                       ↘ rule_bot.py (if/else baseline)
```

## Files

| File | What it does |
| --- | --- |
| `server.py` | MCP server with 3 tools: `get_occupancy(lot)`, `free_spots(lot)`, `best_lot()` |
| `parking_data.py` | Reads `status.json` fresh on every call, checks lot names, staleness warning (> 60 s) |
| `rule_bot.py` | Keyword if/else bot, no LLM. `python rule_bot.py` to chat with it |
| `fake_detector.py` | Rewrites `status.json` every 5 s with the sample layout, for testing before the camera is ready |
| `status.json` | Sample data (the "truth" for the 50-question test) |
| `eval/questions.csv` | The 50 test questions with correct answers |
| `eval/run_rule_bot.py` | Runs the rule bot on all 50 and saves `eval/rule_bot_results.csv` |
| `tests/test_parkbot.py` | `pytest -q` (9 tests) |

## Setup (Mac)

```bash
cd parkbot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q                 # should say 9 passed
```

`requirements.txt` pins `mcp<2`: version 2 of the SDK renamed `FastMCP`, and this code uses the 1.x API.

## Connect to Claude Desktop

1. Get the two absolute paths you need:
   ```bash
   echo "$PWD/.venv/bin/python"
   echo "$PWD/server.py"
   ```
2. Claude Desktop → Settings → Developer → Edit Config. This opens
   `~/Library/Application Support/Claude/claude_desktop_config.json`. Add (keep anything already there):
   ```json
   {
     "mcpServers": {
       "parkbot": {
         "command": "/Users/YOU/parkbot/.venv/bin/python",
         "args": ["/Users/YOU/parkbot/server.py"],
         "env": { "PARKBOT_STATUS": "/Users/YOU/parkbot/status.json" }
       }
     }
   }
   ```
   Use full paths everywhere: Claude Desktop doesn't run inside your project folder or your venv.
   When the real detector runs, point `PARKBOT_STATUS` at the file it writes.
3. Quit Claude Desktop completely (Cmd+Q) and reopen it. `parkbot` should appear under the tools (plug/slider) icon.
4. In a terminal run `python fake_detector.py` so the data is fresh, then ask:
   - Is Lot B full?
   - Where can I park?
   - Which lot has more space?
   - Is A3 free?
   - How many spots are free in total?

   Expected: B has 5 of 7 free · go to Lot B · Lot B · A3 is taken · 7 of 14.
5. Stop `fake_detector.py`, wait over a minute, and ask again: the answer should say the data may be outdated.

If the server doesn't show up: Settings → Developer shows its status, and logs are in `~/Library/Logs/Claude/mcp-server-parkbot.log`.

## Note for the detector

Write `status.json` atomically (write `status.json.tmp`, then `os.replace` it over `status.json`), as `fake_detector.py` does. Otherwise the server can read a half-written file. The server retries once if that happens, but atomic writes avoid it entirely. Write `updated` in local time (`datetime.now().isoformat(timespec="seconds")`), or include a UTC offset; both work.
