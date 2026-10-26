"""Mix mono 16-bit/16-kHz WAVs at a requested RMS SNR. Requires consented/CC0 noise."""

import argparse
import array
import math
import random
import sys
import wave
from pathlib import Path


def read(path):
    with wave.open(str(path)) as file:
        if (file.getnchannels(), file.getsampwidth(), file.getframerate()) != (1, 2, 16000):
            raise ValueError("Inputs must be mono signed 16-bit, 16 kHz WAV")
        samples = array.array("h", file.readframes(file.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        raise ValueError("Empty audio")
    return samples


def mix(clean_path, noise_path, output, snr, seed=0):
    clean, noise = read(clean_path), read(noise_path)
    offset = random.Random(seed).randrange(len(noise))
    selected = [noise[(offset + i) % len(noise)] for i in range(len(clean))]
    clean_rms = math.sqrt(sum(float(x) ** 2 for x in clean) / len(clean))
    noise_rms = math.sqrt(sum(float(x) ** 2 for x in selected) / len(selected))
    if not clean_rms or not noise_rms:
        raise ValueError("Cannot set SNR for silent speech or noise")
    gain = clean_rms / (noise_rms * 10 ** (snr / 20))
    mixed = [c + gain * n for c, n in zip(clean, selected, strict=True)]
    scale = min(1, 32760 / max(abs(x) for x in mixed))
    result = array.array("h", (round(x * scale) for x in mixed))
    if sys.byteorder != "little":
        result.byteswap()
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(result.tobytes())
    print(f"Mixed at {snr:g} dB whole-clip RMS SNR; common scale={scale:.4f}; not active-speech SNR.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--noise", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--snr", type=float, required=True)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    mix(args.input, args.noise, args.out, args.snr, args.seed)
