# Chutki

Open your apps with a **finger snap** or a **clap**.

Chutki is a small desktop app for Linux. It listens to your microphone, learns
what *your* snaps and claps sound like, and opens the app you chose for each one.

| Sound | Opens |
|---|---|
| One snap | any app you choose |
| Two snaps | any app you choose |
| One clap | any app you choose |
| Two claps | any app you choose |
| Three claps | any app you choose |

*Chutki* (चुटकी / চুটকি) is the word for a finger snap.

## Contents

- [Requirements](#requirements)
- [Install](#install)
- [First run: teach it your sounds](#first-run-teach-it-your-sounds)
- [Daily use](#daily-use)
- [Settings](#settings)
- [Troubleshooting](#troubleshooting)
- [Privacy](#privacy)
- [Update and uninstall](#update-and-uninstall)
- [For developers](#for-developers)
- [Contributing and licence](#contributing-and-licence)

## Requirements

- **Zorin OS 18** or **Ubuntu 24.04**, with the GNOME desktop.
  Chutki has been tested on Zorin OS 18 only. Other systems are untested.
- A microphone.
- An internet connection while installing, if some system packages are missing.

## Install

> **Installed Chutki from the source code before?** Quit
> it (**Quit Chutki**) and remove its menu entry, or it will hide the new one:
>
> ```bash
> rm -f ~/.local/share/applications/io.github.chutki.desktop
> ```
>
> Open the newly installed Chutki once, so **Start at login** points to it.

1. Download `chutki_1.0.0_all.deb` from the
   [Releases page](https://github.com/mhebd/chutki/releases).
2. Double-click the file and choose **Install**.
3. Open **Chutki** from your app menu.

If double-clicking does not install it, open a terminal and run:

```bash
cd ~/Downloads
sudo apt install ./chutki_1.0.0_all.deb
```

The installer also installs what Chutki needs: Python's GTK bindings,
libadwaita, NumPy and the PulseAudio tools.

## First run: teach it your sounds

A training screen opens the first time. Sit where you normally sit, in a quiet
room, and snap and clap the way you naturally would. For each step press
**Start**, then begin.

| Step | What to do | Ends |
|---|---|---|
| 1 | Snap 20 times, about a second apart | after 20 snaps |
| 2 | Clap 20 times, about a second apart | after 20 claps |
| 3 | Type and talk, without snapping or clapping | after 60 seconds |

The count goes up each time Chutki hears a sound. If it does not, snap or clap
a little louder or closer.

At the end it shows how many snaps and claps it can tell apart. If it says
**Not very reliable**, choose **Try again**. Then press **Save**.

## Daily use

Choose an app next to each sound. Leave a sound as **Not selected** if you do
not need it.

- Leave **less than half a second** between sounds in a group.
- Chutki waits about half a second after your last sound, then opens the app.
- Pause about **two seconds** before the next command.
- Closing the window **keeps Chutki listening**. A **tray icon** shows that it
  is running: a microphone while listening, a muted microphone when not. Its
  menu has **Open Chutki**, **Listening** and **Quit Chutki**. On a desktop
  without tray support, open Chutki again from the app menu instead.

To avoid opening apps by accident, these do **nothing**:

- three or more snaps, or four or more claps
- snaps and claps mixed in one group
- a group containing a sound Chutki does not recognise
- a sound that comes within one second of other noise, such as applause

## Settings

| Setting | What it does |
|---|---|
| Listening | Turns the microphone off and on |
| Hide system mic icon | Hides GNOME's microphone icon for Chutki. Off by default |
| Last heard | Shows the last command heard, or the microphone state |
| Start at login | Starts Chutki quietly when you log in |
| Sensitivity | Higher accepts sounds that are less like your training |
| Train again (top panel) | Records your snaps and claps again |
| Quit Chutki | Stops Chutki completely |

## Troubleshooting

**Nothing happens when I snap or clap.**
Check that **Listening** is on and an app is chosen for that sound. Check the
microphone and its input volume in your system's Sound settings. Then raise
**Sensitivity** a little, or use **Train again**.

**Apps open by themselves.**
Lower **Sensitivity**, or train again in the room where you use it.

**The wrong app opens.**
Pause longer between commands, and keep sounds in a group evenly spaced. If
snaps and claps are confused, train again.

**"Microphone unavailable".**
Connect a microphone or select one in Sound settings. Chutki retries by itself.

**The app opens behind my current window.**
GNOME may do this and only show an "is ready" notice.

**A newly installed app is missing from the list.**
Quit Chutki and open it again.

**Two snaps or three claps are often missed.**
Make each sound clear and separate. A sound that is too quiet or too fast may
be counted wrongly.

To see what Chutki hears, run it from source, train it, and use
`.venv/bin/python scripts/mic_test.py`.

## Privacy

- Audio is processed only on your computer.
- Audio is never saved or sent anywhere.
- Training stores only numbers describing each sound, not recordings.
- **Hide system mic icon** labels Chutki's recording as the PulseAudio volume
  control, which GNOME leaves out of its microphone icon. While it is on, only
  Chutki's tray icon shows that it is listening. Other apps that record still
  show the system icon. A GNOME update could stop this working.

| File | Contents |
|---|---|
| `~/.config/chutki/config.json` | your settings |
| `~/.config/chutki/training.npz` | your training |
| `~/.config/autostart/io.github.chutki.desktop` | only with Start at login on |

## Update and uninstall

To update, quit Chutki and install the newer `.deb`. Your settings are kept.

To uninstall, turn off **Start at login**, quit Chutki, then:

```bash
sudo apt remove chutki
```

To also delete your settings and training:

```bash
rm -r ~/.config/chutki
```

## For developers

### Run from source

```bash
sudo apt install git python3-venv python3-gi gir1.2-adw-1 pulseaudio-utils
git clone https://github.com/mhebd/chutki.git
cd chutki
sh scripts/setup.sh
.venv/bin/python run.py
```

`sh scripts/install.sh` adds this source copy to the app menu. That entry
replaces the installed package's entry, so remove it before using the `.deb`:

```bash
rm ~/.local/share/applications/io.github.chutki.desktop
```

### Test and build

```bash
.venv/bin/pytest
sh scripts/build_deb.sh
```

The package is written to `dist/`. The version is `__version__` in
`chutki/__init__.py`.

### How it works

```
microphone → detector → classifier → sequencer → open app
```

| Path | Job |
|---|---|
| `chutki/audio.py` | reads the microphone through `parec` |
| `chutki/detector.py` | finds sharp sounds and cuts them out |
| `chutki/features.py` | turns a sound into numbers: tone and fade |
| `chutki/model.py` | compares them with your training (nearest neighbours) |
| `chutki/classifier.py` | decides snap, clap or neither |
| `chutki/sequencer.py` | counts sounds into the five commands |
| `chutki/engine.py` | background listening thread |
| `chutki/trainer.py`, `training_window.py` | training steps and screen |
| `chutki/ui.py` | settings window and application |
| `chutki/tray.py` | tray icon and its menu, over D-Bus |
| `chutki/apps.py`, `config.py`, `autostart.py` | apps, settings, login entry |
| `scripts/` | setup, install, package build and test tools |
| `docs/superpowers/` | design notes and build plans |

## Contributing and licence

Bug reports and pull requests are welcome on
[GitHub](https://github.com/mhebd/chutki). Please run `.venv/bin/pytest` before
sending a change.

Chutki is open source under the [MIT License](LICENSE).
