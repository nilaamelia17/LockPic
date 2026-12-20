"""Modul Akuisisi dan Pengolahan: validasi, baca gambar, CLAHE, rotasi, grayscale."""
from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image, ImageOps

EKSTENSI_DIIZINKAN = {".jpg", ".jpeg", ".png"}
FORMAT_DIIZINKAN = {"JPEG", "PNG"}
UKURAN_MAKS_MB = 15


class ValidasiError(ValueError):
    """Dilempar bila berkas masukan tidak valid."""


def validasi_gambar(data: bytes, nama_berkas: str) -> None:
    """Periksa ekstensi, ukuran, dan keabsahan isi gambar (Image.verify)."""
    nama = (nama_berkas or "").lower()
    if not any(nama.endswith(e) for e in EKSTENSI_DIIZINKAN):
        raise ValidasiError("Ekstensi tidak didukung. Gunakan JPG, JPEG, atau PNG.")
    if len(data) == 0:
        raise ValidasiError("Berkas kosong.")
    if len(data) > UKURAN_MAKS_MB * 1024 * 1024:
        raise ValidasiError(f"Ukuran berkas melebihi {UKURAN_MAKS_MB} MB.")
    try:
        with Image.open(io.BytesIO(data)) as img:
            if img.format not in FORMAT_DIIZINKAN:
                raise ValidasiError("Isi berkas bukan JPEG atau PNG.")
            img.verify()
    except ValidasiError:
        raise
    except Exception as exc:
        raise ValidasiError("Isi berkas bukan gambar yang valid.") from exc


def baca_gambar(data: bytes) -> Image.Image:
    """Baca gambar sebagai RGB, orientasi EXIF diterapkan lebih dulu."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)  # agar foto tidak terputar setelah EXIF dihapus
    if img.mode in ("RGBA", "LA", "P"):
        latar = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        latar.paste(rgba, mask=rgba.split()[-1])
        return latar
    return img.convert("RGB")


def ke_array(img: Image.Image) -> np.ndarray:
    return np.array(img.convert("RGB"), dtype=np.uint8)


def ke_gambar(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def terapkan_clahe(img: Image.Image, clip_limit: float = 2.0, tile: int = 8) -> Image.Image:
    """CLAHE pada kanal kecerahan (L di ruang warna LAB) agar warna tidak berubah."""
    bgr = cv2.cvtColor(ke_array(img), cv2.COLOR_RGB2BGR)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_kanal, a_kanal, b_kanal = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=float(clip_limit), tileGridSize=(int(tile), int(tile)))
    l_baru = clahe.apply(l_kanal)
    hasil = cv2.cvtColor(cv2.merge((l_baru, a_kanal, b_kanal)), cv2.COLOR_LAB2BGR)
    return ke_gambar(cv2.cvtColor(hasil, cv2.COLOR_BGR2RGB))


def ke_grayscale(img: Image.Image) -> Image.Image:
    abu = cv2.cvtColor(ke_array(img), cv2.COLOR_RGB2GRAY)
    return ke_gambar(cv2.cvtColor(abu, cv2.COLOR_GRAY2RGB))


def rotasi(img: Image.Image, derajat: int) -> Image.Image:
    """Rotasi kelipatan 90 derajat searah jarum jam."""
    derajat = derajat % 360
    if derajat not in (0, 90, 180, 270):
        raise ValueError("Rotasi harus kelipatan 90 derajat.")
    arr = ke_array(img)
    kode = {
        90: cv2.ROTATE_90_CLOCKWISE,
        180: cv2.ROTATE_180,
        270: cv2.ROTATE_90_COUNTERCLOCKWISE,
    }
    if derajat:
        arr = cv2.rotate(arr, kode[derajat])
    return ke_gambar(arr)


def proses_gambar(img, pakai_clahe=True, clip_limit=2.0, grayscale=False, derajat_rotasi=0):
    hasil = img
    if derajat_rotasi:
        hasil = rotasi(hasil, derajat_rotasi)
    if pakai_clahe:
        hasil = terapkan_clahe(hasil, clip_limit=clip_limit)
    if grayscale:
        hasil = ke_grayscale(hasil)
    return hasil