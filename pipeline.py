"""Alur pengirim dan penerima. Urutan: pengolahan -> hapus EXIF -> kompresi -> enkripsi."""
from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image

import akuisisi_pengolahan as ap
import distribusi as dist
import kompresi as kp
import keamanan as kmn
import kompresi_ela as ks


@dataclass
class HasilSiap:
    """Hasil tahap pengolahan + kompresi (belum dienkripsi)."""
    diproses: Image.Image
    kompresi: kp.HasilKompresi
    psnr: float
    rasio: float
    ukuran_asli: int


@dataclass
class HasilKunci:
    vault: bytes
    kompresi: kp.HasilKompresi
    psnr: float
    rasio: float
    ukuran_asli: int


def siapkan_foto(data_asli, nama_berkas, *, pakai_clahe=True, clip_limit=2.0,
                 grayscale=False, derajat_rotasi=0, kualitas=75, target_kb=None) -> HasilSiap:
    ap.validasi_gambar(data_asli, nama_berkas)

    img = ap.baca_gambar(data_asli)
    diproses = ap.proses_gambar(img, pakai_clahe, clip_limit, grayscale, derajat_rotasi)
    bersih = kp.perkecil(kmn.bersihkan_metadata(diproses))   # tanpa EXIF, ukuran dibatasi

    if target_kb:
        hasil = kp.kompres_ke_target(bersih, target_kb)
    else:
        data = kp.kompres(bersih, kualitas)
        hasil = kp.HasilKompresi(data, kp.NAMA_FORMAT, int(kualitas), len(data))

    psnr = kp.hitung_psnr(bersih, hasil.data)
    rasio = kp.hitung_rasio(len(data_asli), hasil.ukuran_byte)
    return HasilSiap(diproses, hasil, psnr, rasio, len(data_asli))


def kunci_hasil(siap: HasilSiap, sandi: str) -> bytes:
    """Enkripsi hasil kompresi lalu kemas sebagai berkas .vault."""
    salt, nonce, ct = kmn.enkripsi(siap.kompresi.data, sandi)
    return dist.kemas_vault(salt, nonce, ct)


def kunci_foto(data_asli, nama_berkas, sandi, **opsi) -> HasilKunci:
    kmn.validasi_sandi(sandi)                      # gagal cepat sebelum kerja berat
    siap = siapkan_foto(data_asli, nama_berkas, **opsi)
    vault = kunci_hasil(siap, sandi)
    return HasilKunci(vault, siap.kompresi, siap.psnr, siap.rasio, siap.ukuran_asli)


def buka_foto(data_vault: bytes, nama_berkas: str, sandi: str):
    """Kembalikan (gambar, byte PNG untuk diunduh). Lempar DekripsiGagal bila gagal."""
    salt, nonce, ct = dist.baca_vault(data_vault, nama_berkas)
    mentah = kmn.dekripsi(salt, nonce, ct, sandi)
    try:
        img = Image.fromarray(ks.dekompres(mentah), mode="RGB")
    except Exception as exc:
        raise kmn.DekripsiGagal("Kata sandi salah atau berkas rusak.") from exc
    buf = io.BytesIO()
    img.save(buf, format="PNG")                    # hanya untuk diunduh, tanpa kehilangan kualitas lagi
    return img, buf.getvalue()
