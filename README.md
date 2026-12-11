# Peter Parker the ParkBot 🅿️

**CSC 434 class project.** A camera watches a parking lot, a neural network decides which spots are free, and a chatbot answers questions like *"Where can I park?"* using that live data.

For the demo, the "parking lot" is a whiteboard with 10 spots drawn on it, toy cars, and a camera on a tripod looking straight down.

![The tabletop lot as the system sees it: green = free, red = taken](docs/lot_view.jpg)

## How it works

```mermaid
flowchart LR
    A[Tripod camera] -->|photo every 5 s| B[main.py<br/>cut into 10 spots]
    B --> C[CNN<br/>cnn_tabletop.keras]
    C -->|empty / taken| D[mcp/status.json]
    D --> E[MCP server<br/>server.py]
    E --> F[Claude<br/>chat answers]
    D --> G[rule_bot.py<br/>if/else baseline]
    B --> H[lot_view.jpg<br/>labelled picture]
```

1. **See:** `main.py` takes a photo from the tripod camera every 5 seconds.
2. **Cut:** `spots.py` knows where each of the 10 spots is in the photo and cuts each one out.
3. **Decide:** a small CNN looks at each spot and says `empty` or `taken`.
4. **Share:** the results go into `mcp/status.json`, and a labelled picture goes into `lot_view.jpg`.
5. **Answer:** the MCP server gives Claude three tools (`get_occupancy`, `free_spots`, `best_lot`) that read that file, so its answers always match the table. `rule_bot.py` answers the same questions with plain if/else rules, for comparison.

## The lot

Two lots, five spots each, named left to right as the camera sees them:

```
┌──────┬──────┬──────┬──────┬──────┐
│  A1  │  A2  │  A3  │  A4  │  A5  │   Lot A (top row)
└──────┴──────┴──────┴──────┴──────┘
               driving aisle
┌──────┬──────┬──────┬──────┬──────┐
│  B1  │  B2  │  B3  │  B4  │  B5  │   Lot B (bottom row)
└──────┴──────┴──────┴──────┴──────┘
```

## The model

The CNN is small: 2 convolution layers, 2 pooling layers and 2 dense layers. Each spot is resized to 64×64 pixels.

**Step 1: train on real parking lots.** We trained `cnn_v1.keras` on [CNRPark-EXT](http://cnrpark.it/), a dataset of about 150,000 photos of real parking spots taken by security cameras in sun, rain and cloud.

| Test | Result |
| --- | --- |
| CNRPark-EXT test photos (random 2,000) | **98.45%** correct |

**Step 2: it failed on our table.** Toy cars on a whiteboard, seen from straight above, look nothing like real cars seen from a security camera. On our first table photo the model called **every** spot empty and found 0 of the cars. It also called hand-drawn symbols (a wheelchair sign, a "P") "taken".

**Step 3: fine-tune on our own photos.** We took 11 photos of the table, moving the toys between shots, and labelled which spots were taken. `finetune.py` starts from `cnn_v1.keras` and keeps training on those spot crops. Random flips, lighting changes and small shifts make 110 crops go further. The result is `cnn_tabletop.keras`.

| Model | Tabletop photos it never trained on |
| --- | --- |
| `cnn_v1.keras` (real lots only) | found **0 of 2** cars |
| `cnn_tabletop.keras` (fine-tuned) | **100%** of spots correct, 2 of 2 cars found |

To check this wasn't luck, we retrained 5 times, each time hiding a different pair of photos. All 100 hidden spots were classified correctly.

**What we learned:** a model that is 98% accurate on its own data can be 0% useful somewhere new. A few labelled photos from the new place fixed it. That idea is called *transfer learning*.

## Run the demo

Setup, once:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Terminal 1, the detector:

```bash
python main.py                          # live camera, every 5 seconds
python main.py tabletop/photo_01.jpg    # or test on a saved photo
```

Move a car and watch `lot_view.jpg` and the printed spot list change.

Terminal 2, the chatbot:

```bash
cd mcp
python rule_bot.py
```

Or connect the MCP server to Claude Desktop (see [`mcp/README.md`](mcp/README.md)) and ask:

- *Where can I park?*
- *Is A3 free?*
- *Is Lot B full?*
- *How many spots are free in total?*

## Retrain the model

If the camera or board moves, or you use new toys:

1. `python capture.py`: press Enter for each photo, moving the toys between shots.
2. Add one line per photo to `tabletop/labels.csv`, listing the taken spots (`photo_12.jpg,A2 B4`).
3. `python finetune.py`: prints accuracy before and after on the last 2 photos, then saves `cnn_tabletop.keras`.

If the camera moved, re-measure the spot boxes in `spots.py` first.

## Files

| File | What it does |
| --- | --- |
| `main.py` | The detector: camera → spots → CNN → `mcp/status.json` + `lot_view.jpg` |
| `spots.py` | Pixel box of each spot in the 1920×1080 camera image |
| `capture.py` | Takes training photos from the tripod camera into `tabletop/` |
| `finetune.py` | Fine-tunes `cnn_v1.keras` on `tabletop/` into `cnn_tabletop.keras` |
| `evaluate.py` | Accuracy of `cnn_v1.keras` on the CNRPark-EXT test set |
| `camera.py` | Quick check of which camera index is which |
| `cnn_v1.keras` | CNN trained on CNRPark-EXT (real parking lots) |
| `cnn_tabletop.keras` | The same CNN fine-tuned on our table, used by `main.py` |
| `tabletop/` | Our 11 training photos and `labels.csv` |
| `mcp/` | MCP server, rule-based bot, 50-question evaluation and tests ([details](mcp/README.md)) |

## Limits

- **The camera can't move.** The spot positions are fixed pixel boxes. If the tripod or the board shifts, the boxes miss the spots and `spots.py` must be re-measured.
- **It has mostly seen one car.** Most training photos show the same small white car. New toys, or many cars at once, may need a few more labelled photos.
- **Same room, same light.** All photos were taken in one place under one lighting setup.
