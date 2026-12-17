"""All sound is made in code at startup (no audio files): footsteps, alarms, music, ..."""
import array
import math
import pygame
import random
import storage
import state as st
from settings import GOLD_2, SR
from utils import toast


def _buf(dur):
    """An empty mono buffer of dur seconds."""
    return [0.0] * max(1, int(SR * dur))


def _add(dst, src, at=0.0, gain=1.0):
    """Mix src into dst, starting at 'at' seconds."""
    o = int(at * SR)
    if o < 0:
        src = src[-o:]
        o = 0
    n = len(src)
    if o + n > len(dst):
        dst.extend([0.0] * (o + n - len(dst)))
    for i in range(n):
        dst[o + i] += src[i] * gain


def _harm(n, tilt=1.0):
    """Harmonic series with 1/h gains: gives a sawtooth-ish, warm tone."""
    return tuple((h, (1.0 / h) * (tilt ** (h - 1))) for h in range(1, n + 1))


def _tone(freq, dur, amp=.5, harm=((1, 1.0),), attack=.004, decay=2.0,
          freq_end=None, vib=0.0, vib_rate=5.5):
    """One oscillator: harmonics, a soft attack, a falling decay envelope, optional pitch sweep."""
    n = max(1, int(SR * dur))
    out = [0.0] * n
    ph = 0.0
    inv = 1.0 / n
    f = float(freq)
    fe = f if freq_end is None else float(freq_end)
    tau = math.tau
    for i in range(n):
        t = i * inv
        fr = f + (fe - f) * t
        if vib:
            fr *= 1.0 + vib * math.sin(tau * vib_rate * t)
        ph += fr / SR
        if ph >= 1.0:
            ph -= int(ph)
        a = tau * ph
        s = 0.0
        for h, g in harm:
            s += g * math.sin(a * h)
        e = (1.0 - t) ** decay
        if attack > 0 and t < attack:
            e *= t / attack
        out[i] = s * e * amp
    return out


def _noise(dur, amp=.4, lp=.25, decay=2.0, attack=.002):
    """Filtered noise for scuffs, whooshes and brushes."""
    n = max(1, int(SR * dur))
    out = [0.0] * n
    y = 0.0
    inv = 1.0 / n
    for i in range(n):
        y += (random.uniform(-1.0, 1.0) - y) * lp
        t = i * inv
        e = (1.0 - t) ** decay
        if attack > 0 and t < attack:
            e *= t / attack
        out[i] = y * e * amp
    return out


def _reverb(buf, mix=.22, delay=.055, fb=.28):
    """A tiny echo tail so sounds sit in a marble hall instead of a cardboard box."""
    d = int(SR * delay)
    if d <= 0 or len(buf) <= d:
        return buf
    tail = [0.0] * (len(buf) + d * 4)
    tail[:len(buf)] = buf
    for i in range(d, len(tail)):
        tail[i] += tail[i - d] * fb
    for i in range(len(buf)):
        buf[i] = buf[i] * (1.0 - mix) + tail[i] * mix
    return buf


def _norm(buf, peak=.9):
    m = 0.0
    for v in buf:
        av = v if v > 0 else -v
        if av > m:
            m = av
    if m > 1e-9:
        k = peak / m
        for i in range(len(buf)):
            buf[i] *= k
    return buf


def build_sounds():
    """Make every sound effect and the background music. Returns a dict name -> Sound."""
    SND = {}
    try:
        # pygame.init() already opened the mixer at 44100 stereo, and a second init()
        # is ignored, so the mono 32 kHz buffers below used to play ~2.7x too fast and
        # too high. Close it first so the mixer matches the buffers.
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        pygame.mixer.init(SR, -16, 1, 512)

        def _mk(samples):
            a = array.array('h', [int(max(-1.0, min(1.0, s)) * 32000) for s in samples])
            return pygame.mixer.Sound(buffer=a.tobytes())

        # ---- footsteps: a soft heel on marble plus a short scuff. Three variants each so
        # ---- walking never turns into a machine gun of identical clicks.
        for i, (f0, sc) in enumerate(((97, .55), (86, .62), (105, .5))):
            b = _buf(.17)
            _add(b, _tone(f0, .10, 1.0, ((1, 1.0), (2, .22), (3, .07)), attack=.002, decay=3.2))
            _add(b, _noise(.12, .5, .28, 3.0), .004, sc)
            _add(b, _noise(.045, .32, .8, 4.0), 0.0, .45)
            _reverb(b, .18, .05, .2)
            SND["step%d" % (i + 1)] = _mk(_norm(b, .62))
        for i, f0 in enumerate((72, 65, 78)):
            b = _buf(.14)
            _add(b, _tone(f0, .08, .7, ((1, 1.0), (2, .18)), attack=.003, decay=3.6))
            _add(b, _noise(.11, .38, .16, 3.2), .004)
            _reverb(b, .14, .05, .18)
            SND["sneak%d" % (i + 1)] = _mk(_norm(b, .38))

        # ---- stealing an artifact: a bright little bell chord, warm underneath
        b = _buf(.8)
        _add(b, _tone(523.25, .40, .40, ((1, 1.0), (2, .3)), attack=.004, decay=2.8))
        _add(b, _tone(1046.5, .58, .55, ((1, 1.0), (2, .34), (3, .12), (4.2, .06)), attack=.003, decay=3.0))
        _add(b, _tone(1568.0, .50, .38, ((1, 1.0), (2, .24), (3, .08)), attack=.003, decay=3.4), .045)
        _add(b, _tone(2093.0, .34, .20, ((1, 1.0), (2, .2)), attack=.002, decay=4.0), .09)
        _add(b, _noise(.08, .22, .8, 4.0), 0.0, .5)
        _reverb(b, .3, .06, .3)
        SND["collect"] = _mk(_norm(b, .8))

        # ---- UI
        b = _buf(.08)
        _add(b, _tone(1450, .055, .55, ((1, 1.0), (2, .35)), attack=.001, decay=3.5))
        _add(b, _noise(.045, .3, .6, 4.0), 0.0, .6)
        SND["click"] = _mk(_norm(b, .5))

        b = _buf(.06)
        _add(b, _tone(1850, .04, .4, ((1, 1.0),), attack=.001, decay=4.0))
        SND["hover"] = _mk(_norm(b, .3))

        b = _buf(.55)
        _add(b, _tone(587.33, .30, .45, ((1, 1.0), (2, .28)), attack=.004, decay=2.6))
        _add(b, _tone(880.0, .40, .45, ((1, 1.0), (2, .26), (3, .1)), attack=.004, decay=2.8), .10)
        _reverb(b, .28, .06, .28)
        SND["confirm"] = _mk(_norm(b, .68))

        # ---- distraction clink (glass on marble)
        b = _buf(.45)
        for f, a, d in ((2350, .5, 3.0), (3300, .34, 3.6), (4150, .22, 4.2)):
            _add(b, _tone(f, .34, a, ((1, 1.0), (2, .15)), attack=.001, decay=d))
        _add(b, _noise(.03, .38, .9, 3.0), 0.0, .7)
        _reverb(b, .3, .05, .3)
        SND["clink"] = _mk(_norm(b, .6))

        # ---- gadgets
        b = _buf(.7)
        _add(b, _tone(1500, .6, .5, _harm(5), attack=.005, decay=1.2, freq_end=170,
                      vib=.03, vib_rate=28))
        _add(b, _noise(.6, .22, .12, 1.5), 0.0, .8)
        _reverb(b, .25)
        SND["jam"] = _mk(_norm(b, .62))

        b = _buf(.6)
        _add(b, _tone(220, .5, .32, ((1, 1.0), (2, .3)), attack=.06, decay=1.4, freq_end=880))
        _add(b, _noise(.5, .26, .35, 1.6, attack=.08), 0.0, .9)
        _reverb(b, .2)
        SND["boots"] = _mk(_norm(b, .6))

        # ---- alarm siren: two tones, soft attack, low rumble under it
        b = _buf(2.6)
        for k in range(4):
            f = 620 if k % 2 == 0 else 830
            _add(b, _tone(f, .34, .45, ((1, 1.0), (2, .42), (3, .2), (5, .07)),
                          attack=.012, decay=.55, vib=.02, vib_rate=6.0), k * .34)
        _add(b, _noise(2.6, .16, .04, .6), 0.0)
        _reverb(b, .2)
        SND["alarm"] = _mk(_norm(b, .6))

        b = _buf(.45)
        _add(b, _tone(1900, .4, .45, ((1, 1.0), (2, .4), (3, .22)), attack=.002, decay=1.6,
                      freq_end=420, vib=.05, vib_rate=40))
        _add(b, _noise(.35, .3, .5, 2.2), 0.0, .8)
        _reverb(b, .25)
        SND["laser"] = _mk(_norm(b, .6))

        # ---- win fanfare: bright bell run, a held major chord, a low thump
        b = _buf(2.5)
        for i, f in enumerate((523.25, 659.25, 783.99, 1046.5, 1318.51)):
            _add(b, _tone(f, 1.15, .58, ((1, 1.0), (2, .35), (3, .14), (4, .06)),
                          attack=.003, decay=2.6), i * .105)
        for f in (261.63, 329.63, 392.0, 523.25):
            _add(b, _tone(f, 1.5, .2, ((1, 1.0), (2, .25)), attack=.05, decay=1.7), .45)
        _add(b, _tone(130.81, .95, .5, ((1, 1.0), (2, .2)), attack=.008, decay=2.3), .52)
        _add(b, _noise(.85, .13, .55, 1.7, .008), .04)
        _reverb(b, .34, .07, .34)
        SND["win"] = _mk(_norm(b, .94))

        # ---- lose sting: a trombone-style fall, a low boom under it
        b = _buf(2.4)
        for i, f in enumerate((392.0, 349.23, 293.66, 233.08)):
            _add(b, _tone(f, .62, .5, ((1, 1.0), (2, .4), (3, .18)),
                          attack=.008, decay=1.9, freq_end=f * .9, vib=.02, vib_rate=6.0), i * .27)
        _add(b, _tone(196.0, 1.2, .3, ((1, 1.0), (2, .3), (3, .1)),
                      attack=.03, decay=1.8, freq_end=146.83), .95)
        _add(b, _tone(65.41, 1.3, .62, ((1, 1.0), (2, .25)), attack=.004, decay=2.6), .04)
        _add(b, _noise(1.1, .13, .12, 1.3, .008), .1)
        _reverb(b, .3, .08, .3)
        SND["lose"] = _mk(_norm(b, .92))

        # ---- background music: slow noir loop, 8 s, Am - F - Dm - E
        loop_len = 8.0
        mus = _buf(loop_len)
        chords = (
            (110.00, (220.00, 261.63, 329.63)),
            (87.31, (174.61, 220.00, 261.63)),
            (73.42, (146.83, 174.61, 220.00)),
            (82.41, (164.81, 207.65, 246.94)),
        )
        seg = loop_len / len(chords)
        for ci, (bass, tones) in enumerate(chords):
            at = ci * seg
            _add(mus, _tone(bass, seg + .3, .45, ((1, 1.0), (2, .26)), attack=.2, decay=.5), at)
            _add(mus, _tone(bass * 2, seg + .15, .15, ((1, 1.0),), attack=.35, decay=.9), at)
            for f in tones:
                _add(mus, _tone(f, seg + .4, .15, ((1, 1.0), (2, .18), (3, .05)), attack=.45, decay=.5), at)
            order = (tones[0], tones[1], tones[2], tones[0] * 2, tones[2], tones[1], tones[2], tones[1] * 2)
            for k, f in enumerate(order):
                _add(mus, _tone(f, .55, .075, ((1, 1.0), (2, .28)), attack=.004, decay=3.2), at + k * seg / 8)
            for k in (1, 3, 5, 7):
                _add(mus, _noise(.09, .08, .5, 3.0), at + k * seg / 8)
            _add(mus, _tone(58, .3, .3, ((1, 1.0), (2, .15)), attack=.01, decay=3.0), at)
        _reverb(mus, .16, .09, .25)
        mus = mus[:int(SR * loop_len)]          # exact loop length, no tail hanging over
        for i in range(int(SR * .18)):          # short fade so the loop point never clicks
            mus[len(mus) - 1 - i] *= i / (SR * .18)
        SND["music"] = _mk(_norm(mus, .72))

        for _n, _v in (("step1", .5), ("step2", .5), ("step3", .5),
                       ("sneak1", .3), ("sneak2", .3), ("sneak3", .3),
                       ("collect", .72), ("click", .45), ("hover", .3), ("confirm", .6),
                       ("clink", .5), ("jam", .5), ("boots", .5), ("alarm", .5),
                       ("laser", .5), ("win", .88), ("lose", .85), ("music", .42)):
            if _n in SND:
                SND[_n].set_volume(_v)
    except Exception as _e:
        print("Sound disabled:", _e)
        return {}
    return SND


SND = build_sounds()


_music_ch = None
_last_step = None
_STEP_KEYS = ("step1", "step2", "step3")
_SNEAK_KEYS = ("sneak1", "sneak2", "sneak3")


def sfx(name):
    """Play a sound. 'step' and 'step_soft' pick a random variant so walking stays natural."""
    global _last_step
    if not st.SND_ON or not SND:
        return
    if name in ("step", "step_soft"):
        keys = _STEP_KEYS if name == "step" else _SNEAK_KEYS
        pick = random.choice(keys)
        if pick == _last_step:
            pick = random.choice(keys)
        _last_step = pick
        name = pick
    s = SND.get(name)
    if s is not None:
        try:
            s.play()
        except Exception:
            pass


def music_start():
    global _music_ch
    # on the result screen the music stops so the win / lose sting is heard cleanly
    if (st.game_over or st.victory) and st.result is not None:
        return
    if st.SND_ON and "music" in SND:
        try:
            if _music_ch is None or not _music_ch.get_busy():
                _music_ch = SND["music"].play(loops=-1)
        except Exception:
            pass


def toggle_sound():

    st.SND_ON = not st.SND_ON
    if st.SND_ON:
        music_start()
    elif SND:
        pygame.mixer.stop()
    storage.save_sound_setting(st.SND_ON)
    toast("Sound on" if st.SND_ON else "Sound off", GOLD_2)


def stop_music():
    """Stop the background loop (used on the result screen so the win / lose sting is heard)."""
    if _music_ch is not None:
        try:
            _music_ch.stop()
        except Exception:
            pass
