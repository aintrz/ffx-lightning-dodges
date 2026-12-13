# Architecture

How the Thunder Plains helper is built. The program is one Python 3 file, `lightning_dodge.py`, plus a batch launcher. It needs Python 3.10 or newer on Windows. Tkinter, ctypes, and winsound come with that install. `requirements.txt` lists third-party packages, and there are none. `Start Lightning Dodge.bat` installs Python 3.12 with winget when 3.10+ is missing, then runs `pip install -r requirements.txt`. The script calls Win32 through `ctypes`.

## What it is modeling

Final Fantasy X does not expose a "bolt incoming" event to the desktop. The signal is the picture. On the plains the patch is dim. A bolt drives it bright and nearly colorless for a few frames, then the picture falls again. The dodge has to leave on that rise.

The program models one bolt as a **rising edge**:

- A baseline remembers recent dim brightness.
- A frame is "white" when brightness is high enough and enough of the patch is bright but not strongly colored.
- The tap happens only on the first white frame after a dim one, and only after the quiet timer has expired.
- Later white frames of the same bolt stay latched and do not tap again.
- While the scene is dim, the baseline eases toward the new brightness, so a slow change does not look like a bolt.

The counter increments only after Windows accepts the key. The detector itself only answers "this frame is a new flash."

## Shape at run time

```
desktop
  │
  │  BitBlt of one rectangle, about once per frame
  ▼
ScreenGrabber  →  analyze()  →  FlashDetector
                                    │
                         rising edge, and armed
                                    ▼
                            SendInput (scan code)
                                    │
                     count, beep, settings.json

Tk window  reads a shared stats dict every 50 ms
F8 / F9    arrive on their own thread, then hop to the UI thread
```

One process. Three threads. One JSON file.

| Thread | Owns | Must not do |
| --- | --- | --- |
| UI (main) | Tk windows, sliders, the settings file writes that come from the window | Screen copy. GDI device contexts stay on the thread that created them. |
| Watcher | `ScreenGrabber`, `FlashDetector`, the key tap | Tk calls. It publishes a plain dict. |
| Hotkeys | `RegisterHotKey` for F8 and F9, and that thread's message loop | Focus the helper. The game has to stay in front or the tap hits the wrong window. |

The watcher and the UI share two locked dicts: `cfg` (what the user set, plus arm / pause flags) and `stats` (what the watcher measured). The UI copies sliders into `cfg`. The watcher copies `cfg` out at the start of each frame. Hotkey messages schedule `root.after(0, ...)` so the arm toggle runs on the UI thread.

## Startup order

1. `set_dpi_aware()` runs before Tk is imported. The dragged rectangle and the sampled pixels then use the same physical pixels on a scaled display.
2. Win32 argument types are bound (`bind_win32`) so 64-bit handles are not truncated.
3. `load_settings()` fills any missing or out-of-range value from the defaults.
4. The window, the gold frame, the watcher, and the hotkey thread start.
5. The UI polls `stats` every 50 ms.

Closing sets a stop event, asks the hotkey thread to quit, saves the window position, and releases C if a tap was in the middle of its hold.

## Modules

Everything lives in `lightning_dodge.py`. The split is by job, not by file.

### Capture — `ScreenGrabber`

Creates one screen DC, one memory DC, and a top-down 32-bit DIB. `grab(x, y, w, h)` blits that rectangle and returns BGRA bytes. The bitmap is reallocated only when the patch size changes. Negative bitmap height makes row 0 the top of the patch, which is what the preview and the self-test both assume.

A 160×110 copy from the desktop compositor lands around 15 ms on a 60 Hz machine, about one frame. The Python walk over the samples is well under a millisecond, so the loop is paced by the copy. The watcher sleeps only if a frame finishes in under 5 ms.

### Measurement — `analyze` and `preview_rgb`

`analyze` does not read every pixel. The step is chosen so the long edge contributes about 48 samples. For each sample it computes luma with the integer weights `77/256`, `150/256`, `29/256` on R, G, B.

A sample counts as white when its luma is at least 200 and the spread between its strongest and weakest channel is at most 60. That keeps a yellow or orange flash out of the white fraction. The function returns mean luma and the white fraction.

`preview_rgb` makes a smaller RGB image, at most 168 px on the long edge, and the UI wraps it as a PPM for Tk. The preview is rebuilt about ten times a second, not every capture.

### Decision — `FlashDetector`

State:

| Field | Meaning |
| --- | --- |
| `base_luma` | Brightness of the recent dim scene. `None` until the first frame. |
| `in_white` | The patch is currently inside a flash. |
| `cooldown_until` | No new tap before this time. |
| `last_jump` | `luma - base_luma` for the latest frame. Shown in the window. |
| `count` | Taps the watcher has committed. The detector does not increment this. |

`update(luma, white, now, jump, level, white_min, cooldown)`:

1. First frame stores the baseline and returns false.
2. `in_white` is true when `luma >= level` and `white >= white_min`.
3. A trigger requires all of: now in white, previously not in white, `last_jump >= jump`, and `now >= cooldown_until`.
4. On a trigger, `cooldown_until` becomes `now + cooldown`.
5. When the frame is not white, `base_luma = base_luma * 0.8 + luma * 0.2`.

The watcher adds one to `count` only when `send_key` reports that the key went down. A flash while disarmed still moves the latch and the quiet timer, so arming in the middle of a white frame does not tap immediately.

Defaults, also the slider starting points:

| Input | Default | Range saved from the window |
| --- | --- | --- |
| `jump` | 40 | 10–150 |
| `level` | 170 | 80–250 |
| `white_pct` | 30 | 0–90. Zero disables the white gate because `white >= 0` is always true. |
| `cooldown_ms` | 700 | 300–2000 |
| `delay_ms` | 0 | 0–80, applied after the edge and before the key goes down |
| key hold | 40 ms, fixed | — |

### Input — `parse_key` and `send_key`

`parse_key` accepts one character, or a name such as `space` or `enter`. Letters are lowercased so "C" does not demand Shift. `VkKeyScanW` rejects anything that needs Shift, Ctrl, or Alt. The dodge bind is a single key.

`send_key` maps that virtual key to a scan code (`MapVirtualKeyW`) and sends a `INPUT` of type `INPUT_KEYBOARD` with `KEYEVENTF_SCANCODE`. The virtual-key field is left empty. Final Fantasy X reads the physical key.

`_tap` sends key-down, waits the hold (about 40 ms, in 5 ms slices so shutdown can interrupt), then key-up in `finally`. If the process stops between the two events, close also sends key-up for whatever is held.

`SendInput` delivers to the foreground window. F8 and F9 are registered with `MOD_NOREPEAT` so they do not move focus. The on-screen ARM button does move focus, which is why the status line tells you to click back into the game.

### Overlay — `RegionPicker` and `PatchMarker`

`RegionPicker` is a topmost, slightly transparent window over the virtual screen. A drag becomes screen coordinates. Escape cancels. Rectangles smaller than 16×16 are ignored. The watcher is paused before the overlay appears, and the baseline is cleared when it closes, so the dim veil is not learned as the new plains.

`PatchMarker` is a gold window slightly larger than the patch. `SetWindowRgn` with `RGN_DIFF` keeps a 4 px frame and removes the interior. The hole is the sampled rectangle, so `BitBlt` sees the game there. `WS_EX_TRANSPARENT` plus a layered window at alpha 255 makes the frame visible and lets clicks pass through to the game.

The default patch is 160×110, centered horizontally and a little above the middle of the primary monitor.

### Window — `App`

Tkinter. The scrollable body puts the count, the patch, the key, and ARM above the tuning sliders, so the action stays on screen when the window is short. The watcher publishes status text, including a near-miss line while armed (brightness, white percent, and jump against the current thresholds) and a warning if the patch stays near black, which is the usual exclusive-fullscreen failure.

A reached stop-count disarms and saves. The beep is `winsound.PlaySound` with `SND_ASYNC`, so it does not add delay before the next capture.

### Settings

`settings.json` sits next to the script. `save_settings` writes only the keys in `default_settings`, so arm, pause, and other runtime flags are not persisted. The write goes to `settings.json.tmp` and then replaces the real file.

Loaded values are clamped. An unknown or shifted key falls back to C. A missing or broken file falls back to defaults. The press count is part of the file, so closing the helper does not wipe a streak. That count is still this program's count. The game has its own.

## Self-test

`py -3 lightning_dodge.py --self-test` does not arm the watcher and does not send a key into the foreground.

It checks:

- `INPUT` is 40 bytes and `MSG` is 48 bytes on 64-bit Windows, which is the layout `SendInput` and `GetMessage` require.
- A white buffer is fully white, a black buffer is dark, an orange buffer is not white.
- The detector ignores a dim drift, fires once on a jump to white, ignores the rest of that flash, and fires again on the next bolt after the quiet time.
- A colored bright frame does not fire.
- The C key resolves to virtual key `0x43` and to a non-zero scan code with the scan-code flag set.
- A real topmost window, red on top and blue on the bottom, is copied back upright and in the right place.
- Forty captures of a 160×110 patch, plus `analyze`, average under 30 ms.

## What this design leaves out

There is no memory read of the game, and no virtual controller. The quest is answered entirely from the desktop image and one keyboard tap. That is why borderless mode, focus, and the dodge bind have to be right before the detector's answer can land in the streak.
