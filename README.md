<<<<<<< HEAD
# ffx-lightning-dodges
A Windows helper for the Thunder Plains lightning-dodge quest in Final Fantasy X / X-2 HD Remaster on PC. So i got skill issue'd by lighning dodges, even though there's youtube tell's me how to do it, it still makes me have to press manually, kinda tedious tbh. This code that automatically press **C** when those lighning flash appeared on screen
=======
# FFX Lightning Dodge

A Windows helper for the Thunder Plains lightning-dodge quest in **Final Fantasy X / X-2 HD Remaster** on PC.
So i got skill issue'd by lighning dodges, even though there's youtube tell's me how to do it, it still makes me have to press manually, kinda tedious tbh.
So i made (ai vibe code tbh) code that automatically press **C** when those lighning flash appeared on screen.
Tested on thunder plains.

![Game result after a run: 522 bolts total, 323 consecutive](<Success Pages.png>)

Repository: [aintrz/ffx-lightning-dodges](https://github.com/aintrz/ffx-lightning-dodges)

## Requirements

| Requirement | Notes |
| --- | --- |
| Windows 10 or 11 | Screen copy and the key tap use Win32. |
| Python 3.10 or newer | 3.12 is what the bat installs when Python is missing. |
| tkinter | Comes with the official Python installer and the winget package. The window needs it. |
| pip packages | None. The full list is [`requirements.txt`](requirements.txt). |

`Start Lightning Dodge.bat` installs those for you. It looks for Python 3.10+. If that is missing, it installs Python 3.12 with winget, runs `pip install -r requirements.txt`, then opens the helper.

## Run

1. Double-click `Start Lightning Dodge.bat`. Leave the black window up while it checks Python and installs requirements. It closes itself when the helper opens.
2. In Final Fantasy X, use **windowed** or **borderless** mode. Exclusive fullscreen usually copies back as a black screen, so the helper cannot see the bolt.
3. Bind the dodge button to **C**, or type a different key in the helper.

Or from a terminal in this folder:

```bat
py -3 lightning_dodge.py
```

Click the game so it is the focused window, then press **F8**. The gold outline is the patch being watched. Leave the helper window alone while a streak is running. A click on it steals focus, and the next tap would hit the helper instead of the game.

## Controls

| Action | What it does |
| --- | --- |
| **F8** or **ARM** | Start or stop watching. The key is sent only while armed. |
| **F9** or **Reset** | Set the press count back to 0. |
| **Drag a new patch** | Draw a new rectangle over open sky. |
| **Test key in 3s** | Waits three seconds, then taps the dodge key once. Click the game during the wait. |
| **Stop at** | Disarms when the press count reaches this number. Default 200. |

The big number is how many times this tool successfully sent the key. It is not the game's own streak. If a bolt hits Tidus, the game streak resets, so press **F9** and start again.

The usual place to stand is the crater by the lightning tower in the southern Thunder Plains.

## Tuning

The top of the window shows live numbers from the patch:

- **Brightness** is the average lightness, 0 to 255.
- **White** is how much of the patch is bright and nearly colorless.
- **Jump** is how far brightness rose above the recent baseline.

A bolt should throw **White** up and make **Jump** a large positive number. Sliders under **TUNING**:

| Slider | Default | Meaning |
| --- | --- | --- |
| Flash jump | 40 | How far brightness must rise above the baseline. |
| Brightness the flash must reach | 170 | How bright the flash itself must be. |
| White coverage | 30% | How much of the patch must be white. **0** accepts any bright flash. |
| Quiet time after a tap | 700 ms | Lockout so one bolt cannot tap twice. |
| Extra wait after the flash | 0 ms | Delay before the tap. Leave this at 0. |

If a bolt never taps, lower **White coverage** first, then **Brightness**. If menus or other bright scenes tap by mistake, raise those two.

**Test key** tells you whether the game is receiving the key. If Tidus does nothing, run the game and this helper with the same admin rights, and make sure the game window is in front.

## Files

| File | Purpose |
| --- | --- |
| `lightning_dodge.py` | The helper. |
| `requirements.txt` | Python package list. Empty of third-party packages. The bat installs it. |
| `Start Lightning Dodge.bat` | Double-click launcher. Installs Python 3.12 if needed, installs requirements, then opens the helper. |
| `Success Pages.png` | A finished run: 522 bolts total, 323 in a row. |
| `architecture.md` | How the program is put together. |
| `.gitignore` | Keeps `settings.json` and Python cache files out of git. |
| `settings.json` | Created on first run. Your patch, key, sliders, and count. Local only. |

Check the pieces that do not need the game:

```bat
py -3 lightning_dodge.py --self-test
```

That checks the flash model, the key event layout, and a real screen copy against a red-over-blue window.

## Limits

- Windows only. Screen copy and the key tap go through Win32.
- The game must be windowed or borderless, and it must be the focused window.
- The helper counts its own taps. It cannot see whether the game accepted the dodge.
- One bolt, one tap. The quiet timer and the "already white" latch are what keep the long white frame from counting twice.

Design notes, thread split, and the flash state machine are in [architecture.md](architecture.md).

Idea by aintrz
Developed and coded by grok's xai
>>>>>>> 0aaf41c (Inital Commit)
