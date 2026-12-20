"""Modul Keamanan: hapus EXIF, validasi sandi, enkripsi/dekripsi.

Enkripsi memakai rancangan sendiri: Ela Cipher (enkripsi_ela.py).
"""
from __future__ import annotations

import io

import numpy as np
from PIL import ExifTags, Image

import enkripsi_ela as _es
from enkripsi_ela import DekripsiGagal, UKURAN_NONCE, UKURAN_SALT, UKURAN_TAG  # noqa: F401

PANJANG_MIN_SANDI = 8


class SandiError(ValueError):
    """Kata sandi tidak memenuhi syarat."""


def validasi_sandi(sandi: str) -> None:
    if sandi is None or len(sandi) < PANJANG_MIN_SANDI:
        raise SandiError(f"Kata sandi minimal {PANJANG_MIN_SANDI} karakter.")


# ---------------------------------------------------------------- EXIF
def _ke_teks(nilai) -> str:
    if isinstance(nilai, bytes):
        return f"<{len(nilai)} byte>"
    teks = str(nilai)
    return teks if len(teks) <= 120 else teks[:117] + "..."


def baca_exif(data: bytes) -> dict[str, str]:
    """Baca metadata EXIF (termasuk GPS) sebagai dict nama -> nilai teks."""
    hasil: dict[str, str] = {}
    try:
        with Image.open(io.BytesIO(data)) as img:
            exif = img.getexif()
            for tag_id, nilai in exif.items():
                hasil[ExifTags.TAGS.get(tag_id, str(tag_id))] = _ke_teks(nilai)
            for ifd_id, label, kamus in (
                (0x8825, "GPS", ExifTags.GPSTAGS),
                (0x8769, "Exif", ExifTags.TAGS),
            ):
                try:
                    ifd = exif.get_ifd(ifd_id)
                except Exception:
                    ifd = {}
                for tag_id, nilai in ifd.items():
                    hasil[f"{label}:{kamus.get(tag_id, str(tag_id))}"] = _ke_teks(nilai)
    except Exception:
        pass
    return hasil


def punya_gps(metadata: dict[str, str]) -> bool:
    return any(k.startswith("GPS") for k in metadata)


def bersihkan_metadata(img: Image.Image) -> Image.Image:
    """Buat gambar baru dari data piksel saja, tanpa metadata apa pun."""
    return Image.fromarray(np.array(img.convert("RGB"), dtype="uint8"), mode="RGB")


# ---------------------------------------------------- enkripsi & dekripsi
def enkripsi(data: bytes, sandi: str) -> tuple[bytes, bytes, bytes]:
    """Mengembalikan (salt, nonce, ciphertext_dengan_tag)."""
    validasi_sandi(sandi)
    return _es.enkripsi(data, sandi)


def dekripsi(salt: bytes, nonce: bytes, ciphertext: bytes, sandi: str) -> bytes:
    """Gagal (DekripsiGagal) bila sandi salah atau data diubah."""
    return _es.dekripsi(salt, nonce, ciphertext, sandi)
