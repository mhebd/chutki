# Chutki installer, in-app training and README

## Intent
Anyone on a supported PC can download Chutki from GitHub, install it by
double-clicking and use it without a terminal.

## Approaches
1. **`.deb` package plus a training screen.** Double-click install; apt fetches
   what it needs. **Chosen by the user.**
2. **One-line shell script.** Quicker to build, but training stays in the terminal.
3. **Flatpak.** Ruled out: its sandbox makes opening other apps much harder.

## The package
- `chutki_1.0.0_all.deb`, built by `scripts/build_deb.sh` with `dpkg-deb`.
- Needs only system packages: `python3 (>= 3.12)`, `python3-gi`,
  `python3-numpy`, `gir1.2-adw-1 (>= 1.4)`, `pulseaudio-utils`. No venv or pip.
- Installs the code, a `chutki` command, an app menu entry and an original icon.
- **Start at login** works for both the installed app and a source checkout.
- Uninstalling leaves the user's settings and training in `~/.config/chutki`.

## Training screen
- Opens by itself when there is no usable training; **Train again** in settings.
- Three steps: 20 snaps, 20 claps, 60 s of typing and talking, with a live count.
- Shows how many snaps and claps it can tell apart. Below 16 of 20 for either,
  it recommends trying again but still allows saving.
- Listening pauses during training and uses the new training without a restart.
- Cancel keeps the old training.

## README
What it does, requirements, download and install, first run, the five sounds,
settings, troubleshooting, privacy, uninstall, running from source, building
the package, project layout.

## Supported
Zorin OS 18 and Ubuntu 24.04 with GNOME. Only Zorin can be tested here; other
systems are described as untested.

## Not included
Automatic updates, other distributions, adding a licence (the owner's choice).
Publishing a GitHub release or pushing needs the owner's yes at that moment.
