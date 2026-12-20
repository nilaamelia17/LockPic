"""Modul Kompresi: pembungkus codec rancangan sendiri, Ela Codec (kompresi_ela.py).

Berisi perkecil gambar, binary search target ukuran, rasio, dan PSNR.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image

import kompresi_ela as ks

NAMA_FORMAT = "ELA"      # format kompresi LockPic: Ela Codec (Haar + kuantisasi + pembungkusan)
MAKS_SISI = 1600         # sisi terpanjang (piksel); foto dokumen tetap jelas, ukuran berkas terjaga


@dataclass
class HasilKompresi:
    data: bytes
    format: str
    kualitas: int
    ukuran_byte: int
    target_tercapai: bool = True


def perkecil(img: Image.Image, maks: int = MAKS_SISI) -> Image.Image:
    """Perkecil gambar bila sisi terpanjangnya melebihi `maks` (proporsi dijaga)."""
    w, h = img.size
    if max(w, h) <= maks:
        return img
    skala = maks / max(w, h)
    return img.resize((round(w * skala), round(h * skala)), Image.LANCZOS)


def _ke_array(img: Image.Image) -> np.ndarray:
    return np.array(img.convert("RGB"), dtype=np.uint8)


def kompres(img: Image.Image, kualitas: int = 75) -> bytes:
    kualitas = max(1, min(100, int(kualitas)))
    return ks.kompres(_ke_array(img), kualitas)


def kompres_ke_target(img: Image.Image, target_kb: float) -> HasilKompresi:
    """Binary search: kualitas tertinggi (1..100) yang ukurannya masih <= target.

    Bila kualitas 1 pun masih di atas target, kembalikan kualitas 1
    dengan target_tercapai=False.
    """
    arr = _ke_array(img)
    target_byte = int(target_kb * 1024)
    rendah, tinggi = 1, 100
    terbaik = None
    while rendah <= tinggi:
        tengah = (rendah + tinggi) // 2
        data = ks.kompres(arr, tengah)
        if len(data) <= target_byte:
            terbaik = HasilKompresi(data, NAMA_FORMAT, tengah, len(data), True)
            rendah = tengah + 1
        else:
            tinggi = tengah - 1
    if terbaik is None:
        data = ks.kompres(arr, 1)
        return HasilKompresi(data, NAMA_FORMAT, 1, len(data), False)
    return terbaik


def hitung_psnr(asli: Image.Image, hasil_bytes: bytes) -> float:
    """PSNR = 10 * log10(255^2 / MSE), dihitung dari hasil dekompresi. inf bila identik."""
    a = _ke_array(asli).astype(np.float64)
    b = ks.dekompres(hasil_bytes).astype(np.float64)
    mse = float(np.mean((a - b) ** 2))
    if mse == 0:
        return math.inf
    return 10.0 * math.log10((255.0 ** 2) / mse)


def hitung_rasio(ukuran_asli: int, ukuran_hasil: int) -> float:
    """Rasio kompresi = ukuran asli / ukuran hasil."""
    if ukuran_hasil <= 0:
        return math.inf
    return ukuran_asli / ukuran_hasil
