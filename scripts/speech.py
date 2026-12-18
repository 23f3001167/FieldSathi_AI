"""Generate synthetic evaluation fixtures. No human audio or network calls."""

import ctypes as c, wave, os
from pathlib import Path
import espeakng_loader as e
import numpy as np

lib = c.CDLL(e.get_library_path())
rate = lib.espeak_Initialize(2, 0, os.fsencode(Path(e.get_data_path()).parent), 0)
assert rate > 0
frames = []


@c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
def callback(p, n, events):
    if p and n:
        frames.append(c.string_at(p, n * 2))
    return 0


lib.espeak_SetSynthCallback(callback)
out = Path("data/synthetic_samples")
for name, lang, msg in [
    ("telugu", "te", "నంబర్ ఏ ఒకటి సున్నా రెండు"),
    ("hindi", "hi", "नंबर ए एक शून्य दो"),
    ("te_mix", "te", "ఫోటో తీసాను serial number A one zero two"),
    ("hi_mix", "hi", "फोटो लिया serial number A one zero two"),
]:
    if lib.espeak_SetVoiceByName(lang.encode()):
        print("Unavailable", lang)
        continue
    frames.clear()
    data = msg.encode()
    lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None)
    assert frames
    with wave.open(str(out / (name + ".wav")), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "NONE"))
        f.writeframes(b"".join(frames))
with wave.open(str(out / "english.wav")) as f:
    a = np.frombuffer(f.readframes(f.getnframes()), np.int16)
    with wave.open(str(out / "noise.wav"), "wb") as g:
        g.setparams(f.getparams())
        g.writeframes(
            np.clip(a + np.random.default_rng(42).normal(0, 600, len(a)), -32768, 32767)
            .astype(np.int16)
            .tobytes()
        )
