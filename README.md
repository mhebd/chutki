# Chutki

Open apps with one or two finger snaps, or one to three claps.
Leave less than half a second between sounds in a group.

## Set up
    sh scripts/setup.sh
    .venv/bin/python scripts/train.py     # teach it your snaps and claps
    sh scripts/install.sh                 # add Chutki to the app menu

Then open **Chutki** from the app menu and pick an app for each sound.
Closing the window keeps it listening; use **Quit Chutki** to stop it.

Train again (and restart Chutki) if you change microphone or room.
`.venv/bin/python scripts/mic_test.py` shows what it hears.

Audio is never saved or sent anywhere. Training stores only numbers in
`~/.config/chutki/training.npz`.

## Uninstall
Turn off **Start at login**, quit, then:

    rm ~/.local/share/applications/io.github.chutki.desktop
    rm -r ~/.config/chutki

and delete this folder.
