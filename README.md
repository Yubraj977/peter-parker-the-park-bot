# 🅿️ Peter Parker the ParkBot

### A camera that sees free parking spots, and a chatbot that tells you where to park

**CSC 434 · Final Project**
Team: Yubraj · Bibek Shah · *(add names)*

---

## 1 · The problem

- Drivers circle a full lot looking for a free spot 🚗🔁
- They waste time and fuel, and add traffic
- The lot *knows* which spots are free. It just can't **tell** anyone.

> **Our idea:** point a camera at the lot, let AI work out which spots are free, and let people simply *ask*:
> *"Where can I park?"*

---

## 2 · Our demo lot

A whiteboard parking lot, toy cars, and a camera on a tripod looking straight down.

![The tabletop lot as the system sees it: green = free, red = taken](docs/lot_view.jpg)

```
┌──────┬──────┬──────┬──────┬──────┐
│  A1  │  A2  │  A3  │  A4  │  A5  │   Lot A
└──────┴──────┴──────┴──────┴──────┘
               driving aisle
┌──────┬──────┬──────┬──────┬──────┐
│  B1  │  B2  │  B3  │  B4  │  B5  │   Lot B
└──────┴──────┴──────┴──────┴──────┘
```

---

## 3 · How it works

```mermaid
flowchart LR
    A[📷 Camera] -->|photo every 5 s| B[✂️ Cut into<br/>10 spots]
    B --> C[🧠 CNN<br/>empty or taken?]
    C --> D[📄 status.json]
    D --> E[🔌 MCP server]
    E --> F[💬 Claude<br/>answers questions]
```

| Step | What happens | Code |
| --- | --- | --- |
| 📷 **See** | Take a photo of the lot every 5 seconds | `main.py` |
| ✂️ **Cut** | Cut the photo into 10 spot pictures | `spots.py` |
| 🧠 **Decide** | A neural network labels each spot *empty* or *taken* | `cnn_tabletop.keras` |
| 📄 **Share** | Save the result to `status.json` | `main.py` |
| 💬 **Answer** | A chatbot reads it and answers in plain English | `mcp/server.py` |

---

## 4 · The brain: a CNN

A **Convolutional Neural Network** looks at one spot at a time (shrunk to 64×64 pixels) and answers *empty* or *taken*.

```
spot picture → [Conv] → [Pool] → [Conv] → [Pool] → [Dense] → empty / taken
```

**First training:** [CNRPark-EXT](http://cnrpark.it/), about 150,000 photos of real parking spots from security cameras, in sun ☀️, rain 🌧️ and cloud ☁️.

### ✅ 98.45% accurate on real parking-lot photos

*(tested on 2,000 photos it had never seen)*

---

## 5 · Then it failed on our table 😬

We pointed it at our toy lot and it said **every spot was empty**, even with 3 toys on the board.

**Why?** It had only ever seen real cars, from a security camera at an angle.
Toy cars on a whiteboard, seen from straight above, looked like nothing it knew.

> 98% accurate on its own data, but **0 cars found** in a new place.

---

## 6 · The fix: transfer learning

We didn't start over. We **taught the existing model about our table**:

1. 📸 Took **11 photos** of the table, moving the cars around each time
2. 🏷️ Labelled which spots were taken in each photo
3. 🔁 Kept training the old model on those **110 spot pictures**, with random flips, lighting changes and shifts so a small set goes further

![Same photo, before and after fine-tuning](docs/before_after.jpg)

| Model | Cars found on photos it never trained on |
| --- | --- |
| Original (real lots only) | **0 of 2** ❌ |
| Fine-tuned on our table | **2 of 2, every spot correct** ✅ |

Retrained 5 times, hiding a different pair of photos each time: **100 / 100 hidden spots correct.**

---

## 7 · Talking to the lot: the chatbot

The **MCP server** gives Claude three tools that read the live data:

| Tool | Answers |
| --- | --- |
| `get_occupancy(lot)` | How many spots are free / taken in a lot |
| `free_spots(lot)` | Which exact spots are free |
| `best_lot()` | Which lot has the most space |

With the toys as in slide 2 (A3, A4 and A5 taken):

| You ask | ParkBot answers |
| --- | --- |
| *Where can I park?* | Go to Lot B: 5 of 5 spots free. |
| *Is A3 free?* | A3 is taken. |
| *Is Lot A full?* | No, Lot A has 2 of 5 spots free. |
| *Which spots are free in Lot A?* | Free spots in Lot A: A1, A2. |
| *How many spots are free in total?* | 7 of 10 spots are free in total. |

If the camera stops, the bot warns that the data may be out of date.

We also built a **rule-based bot** (plain if/else, no AI) and tested both on **50 questions** to compare them.

---

## 8 · Live demo 🎬

1. Start the camera: `python main.py`
2. Move a car 🚗 into a spot
3. Within 5 seconds the spot turns **red** in `lot_view.jpg`
4. Ask ParkBot *"Where can I park?"* and the answer changes

---

## 9 · What we learned

- 🎯 **High accuracy doesn't travel.** 98% on one dataset meant 0% on ours.
- 🔁 **Transfer learning is powerful.** About 10 labelled photos fixed it, with no retraining from scratch.
- 🧩 **Connecting the parts was half the work:** camera → crops → model → file → chatbot.
- 🤖 **LLMs + tools:** MCP lets a chatbot answer from *live* data instead of guessing.

## Limits and next steps

| Limit today | Next step |
| --- | --- |
| Camera must not move (spots are fixed boxes) | Find spot lines automatically |
| Trained mostly on one toy car | More cars, more photos |
| One room, one light | Photos at different times of day |
| One small lot | Multiple cameras for a real lot |

---

## Thank you! 🙏

### Questions?

---

<details>
<summary><b>Appendix: how to run it</b></summary>

### Setup (once)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Run

```bash
python main.py                          # live camera, every 5 seconds
python main.py tabletop/photo_01.jpg    # or test on a saved photo
cd mcp && python rule_bot.py            # chat with the rule-based bot
```

To use Claude, connect the MCP server to Claude Desktop: see [`mcp/README.md`](mcp/README.md).

### Retrain the model

1. `python capture.py`: press Enter for each photo, moving the toys between shots
2. Add a line per photo to `tabletop/labels.csv` listing the taken spots, e.g. `photo_12.jpg,A2 B4`
3. `python finetune.py`: prints before/after accuracy and saves `cnn_tabletop.keras`

If the camera moved, re-measure the spot boxes in `spots.py` first.

### Files

| File | What it does |
| --- | --- |
| `main.py` | Camera → spots → CNN → `mcp/status.json` + `lot_view.jpg` |
| `spots.py` | Pixel box of each spot in the 1920×1080 camera image |
| `capture.py` | Takes training photos into `tabletop/` |
| `finetune.py` | Fine-tunes `cnn_v1.keras` into `cnn_tabletop.keras` |
| `evaluate.py` | Accuracy of `cnn_v1.keras` on CNRPark-EXT |
| `camera.py` | Checks which camera index is which |
| `cnn_v1.keras` / `cnn_tabletop.keras` | Original and fine-tuned models |
| `tabletop/` | Our 11 training photos and labels |
| `mcp/` | MCP server, rule-based bot, 50-question test ([details](mcp/README.md)) |

</details>
