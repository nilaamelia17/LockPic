"""ELA CIPHER: algoritma enkripsi rancangan sendiri.

Jenis      : stream cipher mode counter. Pengacak inti berupa jaringan substitusi-permutasi
             (S-box + tukar posisi + difusi berantai) yang seluruh parameternya diturunkan dari kunci.
Alur       : kata sandi + salt --PBKDF2--> kunci induk --HMAC--> (S-box, permutasi, kunci ronde)
             blok penghitung (nonce + nomor urut) --10 ronde--> aliran kunci --XOR--> data
Integritas : tag HMAC-SHA256 atas (salt + nonce + ciphertext); dicek SEBELUM dekripsi.
Pustaka    : hanya dua fungsi standar yang dipakai: PBKDF2 (hashlib.pbkdf2_hmac) dan HMAC-SHA256 (hmac).
CATATAN    : rancangan baru untuk pembelajaran, belum dianalisis kriptografer.
"""
import hashlib
import hmac
import os

import numpy as np

UKURAN_SALT, UKURAN_NONCE, UKURAN_TAG = 16, 12, 32
UKURAN_BLOK = 16          # byte per blok aliran kunci
RONDE = 10
ITERASI = 200_000


class DekripsiGagal(Exception):
    pass


# ------------------------------------------------------------ jadwal kunci
def _bahan_acak(k_induk, n_byte):
    """Perpanjang kunci induk menjadi n_byte byte: HMAC(kunci induk, nomor urut) berurutan."""
    keluar, i = b"", 0
    while len(keluar) < n_byte:
        keluar += hmac.new(k_induk, i.to_bytes(2, "big"), "sha256").digest()
        i += 1
    return keluar[:n_byte]


def jadwal_kunci(k_induk):
    """Mengembalikan (sbox, perm, kunci_ronde) yang semuanya bergantung pada kunci."""
    acak = _bahan_acak(k_induk, 256 + 32 + UKURAN_BLOK * (RONDE + 1))
    # S-box = urutan indeks 0..255 setelah diurutkan menurut nilai acak -> pasti bijektif
    sbox = np.argsort(np.frombuffer(acak[:256], dtype=np.uint8), kind="stable").astype(np.uint8)
    # permutasi posisi dalam blok, dengan cara yang sama
    perm = np.argsort(np.frombuffer(acak[256:288], dtype="<u2"), kind="stable")
    kunci_ronde = np.frombuffer(acak[288:], dtype=np.uint8).reshape(RONDE + 1, UKURAN_BLOK)
    return sbox, perm, kunci_ronde


# ------------------------------------------------------------ aliran kunci
def aliran_kunci(k_induk, nonce, n_byte):
    sbox, perm, rk = jadwal_kunci(k_induk)
    n_blok = -(-n_byte // UKURAN_BLOK)
    blok = np.empty((n_blok, UKURAN_BLOK), dtype=np.uint8)
    blok[:, :12] = np.frombuffer(nonce, dtype=np.uint8)                     # nonce
    blok[:, 12:] = np.arange(n_blok, dtype=">u4").view(np.uint8).reshape(-1, 4)  # nomor urut
    for r in range(RONDE):
        blok = blok ^ rk[r]              # 1. campur kunci ronde
        blok = sbox[blok]                # 2. substitusi tiap byte lewat S-box
        blok = blok[:, perm]             # 3. tukar posisi byte
        if r % 2 == 0:                   # 4. difusi berantai: tiap byte ditambah jumlah byte sebelumnya
            blok = np.cumsum(blok, axis=1, dtype=np.uint8)
        else:                            #    (ronde ganjil: arah kebalikan)
            blok = np.cumsum(blok[:, ::-1], axis=1, dtype=np.uint8)[:, ::-1]
    blok = blok ^ rk[RONDE]
    return blok.reshape(-1)[:n_byte].tobytes()


def xor_aliran(k_induk, nonce, data):
    ks = np.frombuffer(aliran_kunci(k_induk, nonce, len(data)), dtype=np.uint8)
    return (np.frombuffer(data, dtype=np.uint8) ^ ks).tobytes()


# ------------------------------------------------------ enkripsi / dekripsi
def _turunkan_kunci(sandi, salt):
    k = hashlib.pbkdf2_hmac("sha256", sandi.encode("utf-8"), salt, ITERASI, 64)
    return k[:32], k[32:]          # kunci induk cipher, kunci MAC


def enkripsi(data, sandi):
    salt, nonce = os.urandom(UKURAN_SALT), os.urandom(UKURAN_NONCE)
    k_cipher, k_mac = _turunkan_kunci(sandi, salt)
    ct = xor_aliran(k_cipher, nonce, data)
    tag = hmac.new(k_mac, salt + nonce + ct, hashlib.sha256).digest()
    return salt, nonce, ct + tag


def dekripsi(salt, nonce, blob, sandi):
    if len(blob) < UKURAN_TAG:
        raise DekripsiGagal("Kata sandi salah atau berkas rusak.")
    ct, tag = blob[:-UKURAN_TAG], blob[-UKURAN_TAG:]
    k_cipher, k_mac = _turunkan_kunci(sandi, salt)
    harapan = hmac.new(k_mac, salt + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, harapan):
        raise DekripsiGagal("Kata sandi salah atau berkas rusak.")
    return xor_aliran(k_cipher, nonce, ct)
