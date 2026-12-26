# Chutki: open apps with a snap or a clap

Approved in chat on 2026-12-25.

## Intent
Open usual desktop apps without touching the keyboard or mouse. One PC, one user.

## Goals
- Three triggers, each opening an app the user chooses: finger snap, one clap, two claps.
- "Pinch" in the original request means *chutki*, a finger snap (a sound, not a gesture).
- Settings window: three app selectors (installed apps), on/off switch, sensitivity slider, test area showing what was just heard.
- Keeps listening after the window is closed; can start at login.
- Audio is processed only on this PC. Nothing is recorded or sent anywhere.

## Non-goals
Camera or touchpad gestures, more triggers, custom commands, other operating systems.

## Anti-goals
Apps opening by themselves from TV, music or typing. Missing a trigger is better than a false one.

## Constraints
- Zorin OS 18.2, GNOME on Wayland, built-in microphone (ALC257), Python 3.12.
- One clap waits about 0.5 s for a possible second clap before acting.

## Approaches
1. **Pretrained sound model (YAMNet, has "Finger snapping" and "Clapping" classes).** No training; works out of the box. Larger download, weaker on quiet snaps. **Chosen.**
2. **Loudness and frequency rules.** Tiny, but confuses claps, snaps, door slams and key clicks.
3. **Model trained on the user's own snaps and claps.** Best accuracy, but needs a recording step. Fallback if 1 fails the microphone test.

**Update 2026-12-26:** approach 1 failed the microphone test (33 sounds read as snap, none as clap). The user chose approach 3. Only numbers describing each sound are saved (`~/.config/chutki/training.npz`), never audio.

**Update 2026-12-26:** the user asked for five triggers: `snap`, `double_snap`, `clap`, `double_clap`, `triple_clap`. Larger groups open nothing, and so does a group containing an unrecognised sound.

## Decided
Python. Settings window and background listener on this PC.

## Left to the builder
UI toolkit, audio library, model runtime, thresholds, file layout.

## Risks
- Snaps may be missed far from the microphone. Test this first.
- GNOME on Wayland may open an app behind the current window, or only show "app is ready". Test this early.
