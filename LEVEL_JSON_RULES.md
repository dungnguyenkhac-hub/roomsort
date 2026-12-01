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
"background": { "id": "img:study", "name": "Study corner", "file": "study_corner_v3.jpg",
  "frame": { "w": 1182, "h": 1280 },
  "crop": { "x": 85, "y": 332, "w": 875, "h": 948, "screen": { "l": 201, "w": 981 } } }
```

| Field | Meaning |
|---|---|
| `id` | Background id. Pack backgrounds are `img:Background_<n>`. |
| `name` | Display name. Pack backgrounds are `Background_<n>`. |
| `file` | Image file name, such as `Background_7.jpg` or `study_corner_v3.jpg`. `null` for an image uploaded in the editor. |
| `frame` | Size in pixels of the background as the level uses it, after `crop`. Item `frame` boxes use these pixels. |
| `crop` | Part of the source image that is shown. `x, y, w, h` are source pixels, and this region is scaled to fill `frame`. `null` means the full image. |
| `crop.screen` | Horizontal band of the frame, in frame pixels, that maps to the screen width. The player can pan sideways inside it. |

## 2. Items

```json
{ "i": 0, "key": "Textbooks_3", "group": "Books", "file": "Textbooks_3",
  "cm": 28.5, "size": 0.813, "scale": 1,
  "frame": { "x": 397.4, "y": 1038.8, "w": 106.7, "h": 106.7 },
  "rot": -0.1387, "flip": true, "flipV": false, "seq": 20, "above": [3, 7],
  "pos": [-0.7327, 0, -4.0916] }
```

### Settings

| Field | Meaning |
|---|---|
| `i` | Index in this array. `above` refers to items by this index. |
| `key` | Item id (see [Naming](#naming)). |
| `group` | Group name. It must match a box `group`. |
| `file` | Sprite `assets/items/<file>.png`. Equal to `key`, except that paired items add `_front` / `_back`. |
| `cm` | Real-world size of the longest side, in cm. Informational. |
| `size` | Longest side on the map, in world units, before `scale`. |
| `scale` | Extra scale set by hand (1 = none). |

### Position

The easiest way to draw an item is with `frame`. It needs no camera maths:

| Field | Meaning |
|---|---|
| `frame.x`, `frame.y` | Centre of the sprite, in background frame pixels (origin top-left, y down). |
| `frame.w`, `frame.h` | Size to draw the whole PNG at, in frame pixels. `scale` is already included. |
| `rot` | Rotation in radians around the centre. Positive = clockwise. |
| `flip` / `flipV` | Mirror horizontally / vertically. |
| `seq` | Draw order. Higher `seq` is drawn later, on top. |
| `above` | Items that cover this one. |
| `pos` | Same spot in world units `[x, y, z]`, where the item rests (`y` = height, 0 = floor plane). Use it only if you keep the 3D projection below. |

**To draw a level:** draw the background at `frame` size, then draw each item's PNG centred on `(frame.x, frame.y)`, sized `frame.w × frame.h`, rotated by `rot`, mirrored by `flip` / `flipV`, in ascending `seq`. Then scale the whole picture to the screen.

The projection the game uses, from world to screen (`k` = pixels per world unit, `(ox, oy)` = origin):

```
R = normalize(1, 0, 0.5)
U = normalize(0.45, 1.25, -0.9)
screenX = ox + (x·R.x + z·R.z) · k
screenY = oy - (x·U.x + y·U.y + z·U.z) · k
```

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
"difficulty": { "level": 4, "name": "Hard", "score": 0.683, "trayPeak": 4, "picksToTray": 4, "pickableAtStart": 5, "boxOrder": "designer" }
```

The numbers come from a test bot. It plays with 2 open boxes and no boosters. It always picks a matching item first. Otherwise it picks the item that uncovers the most useful items.

| Field | Meaning |
|---|---|
| `botPeak` / `trayPeak` | Most tray slots the bot filled at once. A level is valid only when this is ≤ 4, which leaves at least 1 free slot. |
| `picksToTray` | Picks that had to go to the tray because no open box matched. |
| `pickableAtStart` | Items that can go straight into a box on the first move. |
| `score` | 0–1: 55 % `trayPeak / 4` + 35 % `picksToTray / items` (40 % or more counts as full) + 10 % fewer than 6 `pickableAtStart`. |
| `level`, `name` | `score` in fifths: 1 Very easy (< 0.2), 2 Easy (< 0.4), 3 Medium (< 0.6), 4 Hard (< 0.8), 5 Very hard. |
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
| Backpacks | `Back_pack_` | 10 |
| Brooms | `Broom_` (tall) | 10 |
| Guitars | `Guitar_` (tall, paired) | 7 |
| Cups | `Cup_` | 10 |
| Kitchenware | `Kitchen_item_` | 20 |
| Produce | `Veggie_Fruit_` | 40 |
| Electronics | `Electronic_device_` | 10 |
| Plushies | `Plush_` | 10 |
| Slippers | `Slippers_` | 10 |
| Toy Vehicles | `Vehicles_` | 10 |
| Clothes | `Clothing_` | 20 |
