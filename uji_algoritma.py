"""Pengujian Ela Cipher dan Ela Codec untuk bab pengujian laporan.

Jalankan:  python uji_algoritma.py                (memakai gambar sintetis)
           python uji_algoritma.py foto_saya.jpg  (memakai fotomu sendiri)
"""
import io
import math
import os
import sys

import numpy as np
from PIL import Image

import enkripsi_ela as E
import kompresi_ela as K


def beda_bit(a, b):
    return np.unpackbits(np.frombuffer(a, np.uint8) ^ np.frombuffer(b, np.uint8)).mean()


def uji_cipher():
    print("=== ELA CIPHER ===")
    data = os.urandom(100_000)
    salt, nonce, blob = E.enkripsi(data, "sandiku123")
    print("1. Bolak-balik (enkripsi lalu dekripsi) sama dengan aslinya :", E.dekripsi(salt, nonce, blob, "sandiku123") == data)
    try:
        E.dekripsi(salt, nonce, blob, "sandisalah")
        print("2. Sandi salah ditolak                                      : GAGAL")
    except E.DekripsiGagal:
        print("2. Sandi salah ditolak                                      : True")
    rusak = blob[:50] + bytes([blob[50] ^ 1]) + blob[51:]
    try:
        E.dekripsi(salt, nonce, rusak, "sandiku123")
        print("3. Berkas diubah 1 bit ditolak                              : GAGAL")
    except E.DekripsiGagal:
        print("3. Berkas diubah 1 bit ditolak                              : True")

    kunci, nonce = os.urandom(32), os.urandom(12)
    ks = np.frombuffer(E.aliran_kunci(kunci, nonce, 1_000_000), np.uint8)
    h = np.bincount(ks, minlength=256)
    chi = ((h - len(ks) / 256) ** 2 / (len(ks) / 256)).sum()
    print(f"4. Keacakan aliran kunci 1 MB: chi-kuadrat {chi:.0f} (acak ideal sekitar 255), proporsi bit 1 = {np.unpackbits(ks).mean():.4f}")
    dasar = E.aliran_kunci(kunci, nonce, 4096)
    r = []
    for i in range(256):
        k2 = bytearray(kunci); k2[i // 8] ^= 1 << (i % 8)
        r.append(beda_bit(dasar, E.aliran_kunci(bytes(k2), nonce, 4096)))
    print(f"5. Efek longsor, ubah 1 bit kunci : {np.mean(r) * 100:.1f}% bit keluaran berubah (ideal 50%)")
    r = []
    for i in range(96):
        n2 = bytearray(nonce); n2[i // 8] ^= 1 << (i % 8)
        r.append(beda_bit(dasar, E.aliran_kunci(kunci, bytes(n2), 4096)))
    print(f"6. Efek longsor, ubah 1 bit nonce : {np.mean(r) * 100:.1f}% bit keluaran berubah (ideal 50%)")
    print("7. Pengaruh jumlah ronde (efek longsor nonce):")
    asli = E.RONDE
    for ronde in (1, 2, 3, 4, 6, 10):
        E.RONDE = ronde
        dasar_r = E.aliran_kunci(kunci, nonce, 4096)
        r = []
        for i in range(96):
            n2 = bytearray(nonce); n2[i // 8] ^= 1 << (i % 8)
            r.append(beda_bit(dasar_r, E.aliran_kunci(kunci, bytes(n2), 4096)))
        print(f"     ronde = {ronde:2d} -> {np.mean(r) * 100:5.1f}%")
    E.RONDE = asli


def gambar_uji(jalur):
    if jalur:
        return np.array(Image.open(jalur).convert("RGB"))
    rng = np.random.default_rng(1)
    yy, xx = np.mgrid[0:800, 0:1200]
    dasar = 130 + 50 * np.sin(xx / 150.0) + 40 * np.cos(yy / 110.0)
    arr = np.stack([dasar, dasar + 10, dasar - 15], -1) + rng.normal(0, 3, (800, 1200, 3))
    return np.clip(arr, 0, 255).astype(np.uint8)


def uji_codec(jalur):
    print("\n=== ELA CODEC ===")
    arr = gambar_uji(jalur)
    h, w = arr.shape[:2]
    mentah = h * w * 3
    print(f"Gambar uji {w}x{h}, ukuran mentah {mentah / 1024:.0f} KB")
    print(f"{'Kualitas':>9} {'Ukuran (KB)':>12} {'Rasio':>8} {'Hemat':>8} {'PSNR (dB)':>10}")
    for q in (100, 90, 75, 60, 40, 20, 5):
        c = K.kompres(arr, q)
        r = K.dekompres(c)
        mse = np.mean((arr.astype(float) - r.astype(float)) ** 2)
        psnr = 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)
        print(f"{q:>9} {len(c) / 1024:>12.1f} {mentah / len(c):>7.1f}x {100 * (1 - len(c) / mentah):>7.1f}% {psnr:>10.1f}")
    b = io.BytesIO(); Image.fromarray(arr).save(b, "PNG")
    print(f"(pembanding: PNG lossless {len(b.getvalue()) / 1024:.0f} KB)")


if __name__ == "__main__":
    uji_cipher()
    uji_codec(sys.argv[1] if len(sys.argv) > 1 else None)
