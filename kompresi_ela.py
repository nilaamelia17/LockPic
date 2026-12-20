"""ELA CODEC: algoritma kompresi gambar rancangan sendiri (lossy).

Alur kompres:
  1. Transformasi warna Ela : RGB -> (Y, Cb, Cr) dengan rumus sederhana buatan sendiri
  2. Haar bertingkat        : tiap kanal dipecah 4 tingkat menjadi pita rata-rata (LL) dan pita detail
  3. Kuantisasi Ela         : tiap pita dibagi langkah yang berbeda (detail halus & warna lebih agresif)
  4. Pembungkusan Ela       : angka dikelompokkan 8-an, tiap kelompok memakai jumlah bit seperlunya,
                              superblok (64 angka) yang semuanya nol dilewati dengan 1 bit penanda
Dekompres = kebalikannya. Satu-satunya tahap yang membuang data adalah langkah 3.
"""
import struct

import numpy as np

MAGIC = b"ELA1"
LEVEL = 4                    # banyak tingkat Haar; sisi gambar dibulatkan ke kelipatan 2**LEVEL
KELOMPOK = 8                 # angka per kelompok
KEL_PER_SUPER = 8            # kelompok per superblok (8 x 8 = 64 angka)

BOBOT_LEVEL = [2.8, 1.6, 1.0, 0.7]    # tingkat 1 (terhalus) ... 4 (terkasar): makin halus makin dibuang
BOBOT_PITA = [1.0, 1.0, 1.3]          # LH, HL, HH
BOBOT_KANAL = [1.0, 2.0, 2.0]         # Y, Cb, Cr: warna boleh lebih kasar
BOBOT_LL = 0.4                        # pita rata-rata dijaga paling teliti
BULAT_DETAIL = 0.4                    # <0.5 = 'zona mati': detail kecil lebih mudah dibulatkan ke nol


# ------------------------------------------------------- 1. warna Ela
def warna_maju(rgb):
    r, g, b = [rgb[..., i].astype(np.float64) for i in range(3)]
    return (r + 2 * g + b) / 4, b - g, r - g            # Y, Cb, Cr


def warna_balik(y, cb, cr):
    g = y - (cb + cr) / 4
    return np.clip(np.round(np.stack([cr + g, g, cb + g], axis=-1)), 0, 255).astype(np.uint8)


# ---------------------------------------------------------- 2. Haar
def haar_maju(x):
    a, b = x[:, 0::2], x[:, 1::2]
    rata, beda = (a + b) / 2, (a - b) / 2                # pasangan piksel mendatar
    ll, lh = (rata[0::2] + rata[1::2]) / 2, (rata[0::2] - rata[1::2]) / 2
    hl, hh = (beda[0::2] + beda[1::2]) / 2, (beda[0::2] - beda[1::2]) / 2
    return ll, lh, hl, hh


def haar_balik(ll, lh, hl, hh):
    h, w = ll.shape
    rata = np.empty((h * 2, w)); beda = np.empty((h * 2, w))
    rata[0::2], rata[1::2] = ll + lh, ll - lh
    beda[0::2], beda[1::2] = hl + hh, hl - hh
    x = np.empty((h * 2, w * 2))
    x[:, 0::2], x[:, 1::2] = rata + beda, rata - beda
    return x


def dekomposisi(bidang):
    pita, ll = [], bidang
    for _ in range(LEVEL):
        ll, lh, hl, hh = haar_maju(ll)
        pita.append((lh, hl, hh))                        # pita[0] = tingkat 1 (terhalus)
    return ll, pita


def rekonstruksi(ll, pita):
    for level in range(LEVEL, 0, -1):
        lh, hl, hh = pita[level - 1]
        ll = haar_balik(ll, lh, hl, hh)
    return ll


# ---------------------------------------------------- 3. kuantisasi
def langkah_dasar(kualitas):
    kualitas = max(1, min(100, int(kualitas)))
    return 0.4 + (100 - kualitas) * 0.12


def kuantisasi(x, langkah, bulat):
    return (np.sign(x) * np.floor(np.abs(x) / langkah + bulat)).astype(np.int64)


# --------------------------------------------------- 4. pembungkusan
def ke_tak_bertanda(v):
    return np.where(v >= 0, v * 2, -v * 2 - 1).astype(np.uint32)


def ke_bertanda(u):
    u = u.astype(np.int64)
    return np.where(u % 2 == 0, u // 2, -((u + 1) // 2))


def panjang_bit(m):
    return np.frexp(m.astype(np.float64))[1].astype(np.int64)      # 0 -> 0, 1 -> 1, 2..3 -> 2, ...


def bungkus(nilai):
    u = ke_tak_bertanda(nilai)
    n_angka_super = KELOMPOK * KEL_PER_SUPER
    n_super = -(-len(u) // n_angka_super)
    u = np.pad(u, (0, n_super * n_angka_super - len(u)))
    super_ = u.reshape(n_super, n_angka_super)
    tidak_nol = super_.any(axis=1)
    bagian_flag = np.packbits(tidak_nol).tobytes()

    grup = super_[tidak_nol].reshape(-1, KELOMPOK)
    lebar = panjang_bit(grup.max(axis=1)) if len(grup) else np.zeros(0, np.int64)
    if len(lebar) and lebar.max() > 15:
        raise ValueError("Nilai terlalu besar untuk dibungkus.")
    bagian_lebar = np.packbits(np.unpackbits(lebar.astype(np.uint8)[:, None], axis=1)[:, 4:]).tobytes()

    awal = np.cumsum(KELOMPOK * lebar) - KELOMPOK * lebar
    total = int((KELOMPOK * lebar).sum())
    bits = np.zeros(total, dtype=np.uint8)
    for w in range(1, 16):
        idx = np.flatnonzero(lebar == w)
        if len(idx) == 0:
            continue
        dasar = awal[idx][:, None] + np.arange(KELOMPOK)[None, :] * w
        for k in range(w):
            bits[dasar + k] = (grup[idx] >> (w - 1 - k)) & 1
    return bagian_flag + bagian_lebar + np.packbits(bits).tobytes()


def buka_bungkus(data, n):
    n_angka_super = KELOMPOK * KEL_PER_SUPER
    n_super = -(-n // n_angka_super)
    pj_flag = -(-n_super // 8)
    tidak_nol = np.unpackbits(np.frombuffer(data[:pj_flag], np.uint8))[:n_super].astype(bool)
    n_nz = int(tidak_nol.sum())
    pos = pj_flag
    lebar_bit = np.unpackbits(np.frombuffer(data[pos:pos + n_nz * 4], np.uint8)).reshape(-1, 4)
    lebar = (lebar_bit * np.array([8, 4, 2, 1])).sum(axis=1).astype(np.int64)
    pos += n_nz * 4
    bits = np.unpackbits(np.frombuffer(data[pos:], np.uint8))
    awal = np.cumsum(KELOMPOK * lebar) - KELOMPOK * lebar
    grup = np.zeros((len(lebar), KELOMPOK), dtype=np.uint32)
    for w in range(1, 16):
        idx = np.flatnonzero(lebar == w)
        if len(idx) == 0:
            continue
        dasar = awal[idx][:, None] + np.arange(KELOMPOK)[None, :] * w
        nilai = np.zeros((len(idx), KELOMPOK), dtype=np.uint32)
        for k in range(w):
            nilai |= bits[dasar + k].astype(np.uint32) << (w - 1 - k)
        grup[idx] = nilai
    u = np.zeros((n_super, n_angka_super), dtype=np.uint32)
    u[tidak_nol] = grup.reshape(-1, n_angka_super)
    return ke_bertanda(u.reshape(-1)[:n])


# ------------------------------------------------------- API utama
def _ukuran_16(h, w):
    m = 1 << LEVEL
    return -(-h // m) * m, -(-w // m) * m


def kompres(rgb, kualitas=75):
    """rgb: array (H, W, 3) uint8 -> bytes."""
    H, W = rgb.shape[:2]
    h16, w16 = _ukuran_16(H, W)
    rgb = np.pad(rgb, ((0, h16 - H), (0, w16 - W), (0, 0)), mode="edge")
    dasar = langkah_dasar(kualitas)
    potongan = []
    for c, bidang in enumerate(warna_maju(rgb)):
        ll, pita = dekomposisi(bidang)
        potongan.append(kuantisasi(ll, dasar * BOBOT_LL * BOBOT_KANAL[c], 0.5).ravel())
        for level in range(LEVEL, 0, -1):
            for p in range(3):
                langkah = dasar * BOBOT_LEVEL[level - 1] * BOBOT_PITA[p] * BOBOT_KANAL[c]
                potongan.append(kuantisasi(pita[level - 1][p], langkah, BULAT_DETAIL).ravel())
    return MAGIC + struct.pack("<IIB", H, W, int(kualitas)) + bungkus(np.concatenate(potongan))


def dekompres(data):
    if data[:4] != MAGIC:
        raise ValueError("Bukan berkas kompresi Ela.")
    H, W, kualitas = struct.unpack("<IIB", data[4:13])
    h16, w16 = _ukuran_16(H, W)
    dasar = langkah_dasar(kualitas)
    nilai = buka_bungkus(data[13:], 3 * h16 * w16)
    pos, kanal = 0, []
    for c in range(3):
        bentuk = (h16 >> LEVEL, w16 >> LEVEL)
        n = bentuk[0] * bentuk[1]
        ll = nilai[pos:pos + n].reshape(bentuk) * (dasar * BOBOT_LL * BOBOT_KANAL[c]); pos += n
        pita = [None] * LEVEL
        for level in range(LEVEL, 0, -1):
            bentuk = (h16 >> level, w16 >> level)
            n = bentuk[0] * bentuk[1]
            tiga = []
            for p in range(3):
                langkah = dasar * BOBOT_LEVEL[level - 1] * BOBOT_PITA[p] * BOBOT_KANAL[c]
                tiga.append(nilai[pos:pos + n].reshape(bentuk) * langkah); pos += n
            pita[level - 1] = tuple(tiga)
        kanal.append(rekonstruksi(ll, pita))
    return warna_balik(*kanal)[:H, :W]
