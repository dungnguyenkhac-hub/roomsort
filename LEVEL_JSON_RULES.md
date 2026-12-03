# Room Tidy Pack: level JSON rules

How to read the level file made by **Settings → ⬇ Export level JSON**. One format only: the finished map. The file holds no editor settings and no image data.

Each level has three parts:

1. **Background**: which room image, and how it is framed.
2. **Items**: what is on the map, and where each item is drawn.
3. **Difficulty**: the box row on top, and how hard the level is.

## File layout

```json
{
  "game": "Room Tidy Pack",
  "exportedAt": "2026-12-01T06:41:38.931Z",
  "levels": [ { ...level... } ]
}
```

Exporting one level gives `Level_1.json`. Exporting several gives `levels_N.json`. Either way `levels` is an array.

| Field | Part | Meaning |
|---|---|---|
| `id` | | Stable level id. |
| `name` | | Display name, such as `"Level 1"`. |
| `background` | 1 | See [1. Background](#1-background). |
| `items` | 2 | See [2. Items](#2-items). |
| `boxes` | 3 | See [3. Difficulty](#3-difficulty). |
| `botPeak` | 3 | See [3. Difficulty](#3-difficulty). |
| `difficulty` | 3 | See [3. Difficulty](#3-difficulty). |

## 1. Background

```json
"background": { "id": "img:Background_1", "name": "Background_1", "file": "Background_1.jpg",
  "frame": { "w": 1200, "h": 1280 }, "crop": null }
```

| Field | Meaning |
|---|---|
| `id` | Background id. Pack backgrounds are `img:Background_<n>`. |
| `name` | Display name. Pack backgrounds are `Background_<n>`. |
| `file` | Image file, such as `Background_1.jpg`. `null` for an image uploaded in the editor. |
| `frame` | The picture the level is laid out on, in pixels. Every item `x, y, w, h` is in these pixels. |
| `crop` | `null`, or the part of the image the designer zoomed in on. |

**The background is never stretched.** There are two cases:

- **`crop` is `null`:** the frame is the image itself, at its own size. `Background_1.jpg` is 1200 × 1280, so `frame` is 1200 × 1280. Draw the image as it is.
- **`crop` is set**, for example `{ "x": 85, "y": 332, "w": 875, "h": 948 }`:
  - The frame is always 1182 × 1280.
  - The crop box always has that same shape (875 / 948 = 1182 / 1280), so it scales evenly: every image pixel becomes 1182 / 875 = 1.351 frame pixels.
  - To build the frame, take the image region from (x, y), size w × h, and scale it by that factor to 1182 × 1280.
  - `x` / `y` can be slightly negative when the designer zoomed out under the top UI bar. That strip lies outside the image and is hidden by the bar, so fill it with any colour or a blurred copy of the image.

`crop.screen` (`l`, `w`) is the horizontal band of the frame, in frame pixels, that fits the screen width. The player can pan sideways inside it.

## 2. Items

```json
{ "i": 0, "key": "Textbooks_3", "group": "Books", "file": "Textbooks_3",
  "frame": { "x": 397.4, "y": 1038.8, "w": 106.7, "h": 106.7 },
  "rot": -0.1387, "flip": true, "flipV": false, "seq": 20, "above": [3, 7], "cm": 28.5 }
```

### Position (2D)

Every position is flat 2D, in pixels of the background frame. There is nothing 3D in the file.

| Field | Meaning |
|---|---|
| `frame.x`, `frame.y` | Centre of the item, in background frame pixels (origin top-left, y down). |
| `frame.w`, `frame.h` | Size to draw the whole PNG at, in frame pixels. Any hand-set scale is already included. |
| `rot` | Rotation in radians around the centre. Positive = clockwise. Degrees = `rot × 180 / π`. |
| `flip` / `flipV` | Mirror horizontally / vertically. |
| `seq` | Draw order. Higher `seq` is drawn later, on top. |

**To draw a level:**
1. Draw the background frame (see [1. Background](#1-background)).
2. For each item, in ascending `seq`, draw its PNG with the centre at (`frame.x`, `frame.y`) and a size of `frame.w × frame.h`, rotated by `rot` and mirrored by `flip` / `flipV`.
3. Scale the whole picture to the screen. Items move and scale together with the background.

Example: Background_1 is 1200 × 1280 pixels and shown 600 pixels wide on screen, so everything is scaled by 0.5. An item with `frame` x 400, y 1000, w 100 is drawn centred at (200, 500) and 50 pixels wide.

### Settings

| Field | Meaning |
|---|---|
| `i` | Index in this array. `above` refers to items by this index. |
| `key` | Item id (see [Naming](#naming)). |
| `group` | Group name. It must match a box `group`. |
| `file` | Sprite `assets/items/<file>.png`. Equal to `key`, except that paired items add `_front` / `_back`. |
| `above` | Items that cover this one. It can be tapped only when all of them are gone. |
| `cm` | Real-world size of the longest side, in cm. Informational. |

## 3. Difficulty

### Boxes

```json
"boxes": [ { "group": "Briefcases", "count": 5 }, { "group": "Books", "count": 5 } ]
```

- Each entry is one box. `group` is the group it accepts and `count` is how many items fill it.
- Boxes are served in array order. A group can appear more than once.
- For every group, the `count`s of its boxes add up to the number of its items in `items`.
- This order is what sets the difficulty (see below).

### Difficulty

```json
"botPeak": 4,
"difficulty": { "level": 4, "name": "Hard", "score": 0.726, "trayPeak": 4, "picksToTray": 4, "pickableAtStart": 5, "boxOrder": "designer" }
```

The numbers come from a test bot. It plays with 2 open boxes and no boosters. It always picks a matching item first. Otherwise it picks the item that uncovers the most useful items.

| Field | Meaning |
|---|---|
| `botPeak` / `trayPeak` | Most tray slots the bot filled at once. A level is valid only when this is ≤ 5 (the 5 free slots; the bot loses on the 6th). |
| `picksToTray` | Picks that had to go to the tray because no open box matched. |
| `pickableAtStart` | Items that can go straight into a box on the first move. |
| `score` | 0–1, ranks orders inside one level: (`trayPeak` + share of picks sent to the tray, 40 % or more counts as 1) / 6. |
| `level`, `name` | From `trayPeak`: 0–1 → 1 Very easy, 2 → 2 Easy, 3 → 3 Medium, 4 → 4 Hard, 5 → 5 Very hard. |
| `boxOrder` | `"designer"`: the box row was chosen with 🎯 Difficulty. `"random"`: the row from the map seed. |

`difficulty` is `null` when the bot cannot solve the level.

The designer sets the difficulty after building the map. It never moves items. Only the order of `boxes` changes, and each box keeps its `count`.

### Gameplay rules

1. **Pickable.** An item can be tapped only when every item in its `above` list has been picked. Tapping a covered item only shakes it.
2. **Covering.** B is in A's `above` when B was placed after A (higher `seq`) and hides more than 8 % of A's area. The generator keeps every item at least 40 % visible; hand-edited positions may not.
3. **Boxes.** There are 3 box spots. 2 are open at the start and the 3rd unlocks with an ad. Open spots take the next boxes from `boxes`, in order. A full box closes, and the next box takes its spot.
4. **Pick into a box.** A picked item goes into an open box of its group that still has room.
5. **Tray.** Otherwise it goes to the tray: 7 slots, 5 open and 2 unlocked by ads. When a new box opens, tray items of its group fly into it.
6. **Win:** all items are in boxes. **Lose:** an item needs a tray slot and every open slot is full.
7. **Boosters (ads):** *Pick* returns 3 tray items to the room; *Shuffle* re-scatters the remaining items; one more box spot; one more tray slot.

## Naming

- **Asset folder:** the group's folder name with words joined by `_` (`Kitchen_item`, `Veggie_Fruit`).
- **Item key:** `<Folder>_<n>`, where `n` counts from 1 in the item's order inside the folder. Example: `Kitchen_item_9`.
- **Paired sprites:** briefcases and guitars have two sides of one item, `<key>_front` and `<key>_back` (`Guitar_3_front`). Each placement uses one side.
- **Group names:** English, Title Case, shown on the box label. The JSON `group` field uses these names, not the folder name.

| Group (box label) | Key / folder | Items |
|---|---|---|
| Books | `Textbooks_` | 9 |
| Stationery | `Study_Item_` | 10 |
| Glasses | `Glasses_` | 6 |
| Briefcases | `Briefcase_` (paired) | 10 |
| Backpacks | `Back_pack_` | 24 |
| Brooms | `Broom_` (tall) | 10 |
| Cups | `Cup_` | 10 |
| Kitchenware | `Kitchen_item_` | 20 |
| Produce | `Veggie_Fruit_` | 40 |
| Electronics | `Electronic_device_` | 20 |
| Plushies | `Plush_` | 30 |
| Slippers | `Slippers_` | 10 |
| Toy Vehicles | `Vehicles_` | 10 |
| Clothes | `Clothing_` | 58 |
| Dolls | `Doll_` | 4 |
| Hair Clips | `Hairclip_` | 4 |
| Washi Tape | `Washi_` | 4 |
| Socks | `Sock_` | 4 |
| Hats | `Hat_` | 14 |
| Combs | `Comb_` | 4 |
| Notebooks | `Notebook_` | 4 |
| Towels | `Towel_` | 4 |
| Milk Tea | `Milktea_` | 4 |
| Hangers | `Hanger_` | 10 |
| Glass Bottles | `Glass_bottle_` | 10 |
| Gloves | `Gloves_` | 10 |
| Handbags | `Handbag_` | 10 |
| Instruments | `Guitar_` (tall, paired) + `Instrument_` | 7 + 10 |
| Sports | `Sport_` | 10 |
