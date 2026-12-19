"""System sounds, made from scratch for each look and written as a sound theme."""
import math
import struct
import wave

RATE = 44100

# Each voice: base note in Hz, overtones as (multiple, loudness, fade speed), attack in seconds,
# ring time in seconds, and a multiplier for the time between notes.
VOICES = {
    "win11": (659.3, ((1, 1, 1), (2, .25, 1.6), (3.01, .12, 2.5)), .012, .50, 1.0),      # glass
    "win10": (587.3, ((1, 1, 1), (3, .18, 2.2)), .004, .34, .9),                          # clean mallet
    "winxp": (622.3, ((1, 1, 1), (2, .4, 1.2), (2.76, .22, 1.8), (5.4, .1, 3)), .003, .75, 1.15),   # bell
    "macos": (523.3, ((1, 1, 1), (2.0, .5, 3.5), (4.2, .18, 6)), .002, .26, .85),         # wood
    "ipad": (784.0, ((1, 1, 1), (2, .3, 2), (6.2, .06, 6)), .003, .38, .8),               # small bell
    "pixel": (440.0, ((1, 1, 1), (4, .22, 3.5), (9.2, .05, 8)), .002, .42, .9),           # marimba
    "ubuntu": (329.6, ((1, 1, 1), (1.5, .35, 2), (2.6, .25, 4)), .002, .36, .95),         # drum
    "popos": (493.9, ((1, 1, 1), (2, .5, 1.3), (3, .33, 1.7), (4, .2, 2.2)), .02, .40, 1.0),   # soft synth
}

# What each event plays: (steps above the base note, start in seconds, loudness)
EVENTS = {
    "bell": ((0, 0, .8),),
    "dialog-information": ((0, 0, .8), (7, .11, .8)),
    "dialog-question": ((5, 0, .7), (9, .13, .8)),
    "dialog-warning": ((2, 0, .9), (2, .17, .9)),
    "dialog-error": ((0, 0, .9), (-5, .13, 1)),
    "dialog-error-serious": ((0, 0, 1), (-5, .13, 1), (-5, .34, 1)),
    "message-new-instant": ((7, 0, .7), (12, .09, .8)),
    "completion-success": ((0, 0, .7), (4, .10, .7), (7, .20, .8), (12, .30, .8)),
    "completion-fail": ((3, 0, .9), (0, .14, .9), (-4, .28, 1)),
    "device-added": ((-5, 0, .7), (2, .10, .8)),
    "device-removed": ((2, 0, .8), (-5, .10, .7)),
    "power-plug": ((0, 0, .6), (12, .08, .7)),
    "power-unplug": ((12, 0, .6), (0, .08, .7)),
    "battery-low": ((0, 0, .9), (-3, .20, .9)),
    "battery-caution": ((0, 0, 1), (-3, .18, 1), (0, .36, 1), (-3, .54, 1)),
    "trash-empty": ((4, 0, .5), (0, .05, .5), (-5, .10, .5), (-12, .15, .6)),
    "desktop-login": ((-12, 0, .6), (0, .12, .7), (7, .24, .7), (12, .38, .8), (16, .52, .7)),
    "desktop-logout": ((12, 0, .7), (7, .14, .7), (0, .28, .7), (-12, .42, .7)),
    "audio-volume-change": ((7, 0, .5),),
}
ALIASES = {
    "bell-window-system": "bell", "dialog-error-critical": "dialog-error-serious", "dialog-warning-auth": "dialog-warning",
    "message-new-email": "message-new-instant", "message-highlight": "message-new-instant",
    "message-attention": "dialog-information", "window-attention": "dialog-information",
    "battery-full": "completion-success", "outcome-success": "completion-success", "outcome-failure": "completion-fail",
    "completion-partial": "dialog-information",
}


def samples(look, event):
    """The sound as numbers from -1 to 1."""
    base, tones, attack, ring, pace = VOICES[look]
    notes = EVENTS[event]
    length = max(start for _, start, _ in notes) * pace + ring * 1.6
    out = [0.0] * int(length * RATE)
    for step, start, loud in notes:
        pitch, first = base * 2 ** (step / 12), int(start * pace * RATE)
        for multiple, level, fade in tones:
            if pitch * multiple > 12000:
                continue
            # A turning complex number is much quicker than calling sin for every sample.
            turn = 2 * math.pi * pitch * multiple / RATE
            shrink = math.exp(-5 * fade / (ring * RATE))
            spin = complex(math.cos(turn), math.sin(turn)) * shrink
            z = complex(loud * level, 0)
            for i in range(first, len(out)):
                out[i] += z.imag
                z *= spin
        rise = int(attack * RATE)
        if first == 0:
            for i in range(rise):
                out[i] *= i / rise
    end = int(.03 * RATE)   # no click at the end
    for i in range(end):
        out[-1 - i] *= i / end
    peak = max(map(abs, out))
    level = .5 * max(loud for _, _, loud in notes)   # leaves room, so nothing is startling
    return [v / peak * level for v in out]


def save_theme(look, folder, title):
    stereo = folder / "stereo"
    stereo.mkdir(parents=True, exist_ok=True)
    for event in EVENTS:
        data = samples(look, event)
        with wave.open(str(stereo / f"{event}.wav"), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(struct.pack(f"<{len(data)}h", *(int(v * 32767) for v in data)))
    for name, event in ALIASES.items():
        (stereo / f"{name}.wav").unlink(missing_ok=True)
        (stereo / f"{name}.wav").symlink_to(f"{event}.wav")
    (folder / "index.theme").write_text(
        f"[Sound Theme]\nName={title}\nInherits=ocean,freedesktop\nDirectories=stereo\n\n"
        "[stereo]\nOutputProfile=stereo\n")
