"""Modul Distribusi. Format .vault: | Salt 16 B | Nonce 12 B | Ciphertext + tag |"""
from __future__ import annotations

from keamanan import UKURAN_NONCE, UKURAN_SALT, UKURAN_TAG

UKURAN_HEADER = UKURAN_SALT + UKURAN_NONCE
UKURAN_VAULT_MIN = UKURAN_HEADER + UKURAN_TAG
UKURAN_VAULT_MAKS_MB = 30
EKSTENSI_VAULT = ".vault"


class VaultError(ValueError):
    """Berkas .vault tidak sesuai format."""


def kemas_vault(salt: bytes, nonce: bytes, ciphertext: bytes) -> bytes:
    if len(salt) != UKURAN_SALT or len(nonce) != UKURAN_NONCE:
        raise VaultError("Ukuran salt atau nonce tidak sesuai.")
    return salt + nonce + ciphertext


def baca_vault(data: bytes, nama_berkas: str = "") -> tuple[bytes, bytes, bytes]:
    if nama_berkas and not nama_berkas.lower().endswith(EKSTENSI_VAULT):
        raise VaultError("Berkas harus berekstensi .vault.")
    if len(data) > UKURAN_VAULT_MAKS_MB * 1024 * 1024:
        raise VaultError(f"Ukuran berkas melebihi {UKURAN_VAULT_MAKS_MB} MB.")
    if len(data) < UKURAN_VAULT_MIN:
        raise VaultError("Berkas terlalu kecil untuk menjadi berkas .vault yang valid.")
    return data[:UKURAN_SALT], data[UKURAN_SALT:UKURAN_HEADER], data[UKURAN_HEADER:]


def nama_vault(nama_asli: str) -> str:
    """Nama keluaran tidak membawa nama asli (bisa memuat info pribadi)."""
    return "dokumen" + EKSTENSI_VAULT