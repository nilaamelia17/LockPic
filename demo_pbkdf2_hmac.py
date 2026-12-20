"""Memahami HMAC dan PBKDF2: kita tulis sendiri langkah-langkahnya dari SHA-256,
lalu dibandingkan dengan fungsi pustaka (hmac dan hashlib.pbkdf2_hmac) yang dipakai LockPic.

Jalankan:  python demo_pbkdf2_hmac.py
"""
import hashlib
import hmac
import time

UKURAN_BLOK = 64     # SHA-256 memproses data per blok 64 byte


# ------------------------------------------------------------------ HMAC
def hmac_manual(kunci, pesan):
    """HMAC(K, m) = SHA256( (K' xor opad) + SHA256( (K' xor ipad) + m ) )"""
    if len(kunci) > UKURAN_BLOK:                     # kunci terlalu panjang -> di-hash dulu
        kunci = hashlib.sha256(kunci).digest()
    kunci = kunci.ljust(UKURAN_BLOK, b"\x00")        # K': kunci diisi nol sampai 64 byte
    ipad = bytes(b ^ 0x36 for b in kunci)            # bantalan dalam
    opad = bytes(b ^ 0x5C for b in kunci)            # bantalan luar
    dalam = hashlib.sha256(ipad + pesan).digest()    # hash lapis dalam
    return hashlib.sha256(opad + dalam).digest()     # hash lapis luar -> tag 32 byte


# --------------------------------------------------------------- PBKDF2
def pbkdf2_manual(sandi, salt, iterasi, panjang):
    """DK = T1 + T2 + ...   dengan   Ti = U1 xor U2 xor ... xor U_iterasi
       U1 = HMAC(sandi, salt + i)    Uj = HMAC(sandi, U(j-1))"""
    hasil, i = b"", 1
    while len(hasil) < panjang:
        u = hmac_manual(sandi, salt + i.to_bytes(4, "big"))      # U1
        t = int.from_bytes(u, "big")
        for _ in range(iterasi - 1):
            u = hmac_manual(sandi, u)                            # U2, U3, ...
            t ^= int.from_bytes(u, "big")                        # digabung dengan XOR
        hasil += t.to_bytes(32, "big")                           # blok Ti (32 byte)
        i += 1
    return hasil[:panjang]


if __name__ == "__main__":
    print("=== 1. HMAC buatan sendiri vs pustaka ===")
    kunci, pesan = b"kunci-mac-rahasia", b"salt+nonce+ciphertext"
    a, b = hmac_manual(kunci, pesan), hmac.new(kunci, pesan, hashlib.sha256).digest()
    print("tag manual :", a.hex())
    print("tag pustaka:", b.hex())
    print("sama?      :", a == b)
    pesan2 = bytearray(pesan); pesan2[0] ^= 1
    print("ubah 1 bit pesan -> tag baru:", hmac_manual(kunci, bytes(pesan2)).hex()[:32], "... (beda total)")
    print("kunci salah      -> tag baru:", hmac_manual(b"kunci-lain", pesan).hex()[:32], "... (beda total)")

    print("\n=== 2. PBKDF2 buatan sendiri vs pustaka (2000 iterasi agar cepat) ===")
    sandi, salt = b"sandiku123", bytes(range(16))
    a = pbkdf2_manual(sandi, salt, 2000, 64)
    b = hashlib.pbkdf2_hmac("sha256", sandi, salt, 2000, 64)
    print("sama?:", a == b, "| 64 byte = 32 byte kunci induk cipher + 32 byte kunci MAC")
    print("salt berbeda -> kunci berbeda:", hashlib.pbkdf2_hmac("sha256", sandi, bytes(16), 2000, 64) != b)

    print("\n=== 3. Kenapa iterasi 200.000? Biaya SATU tebakan sandi ===")
    t = time.perf_counter()
    for _ in range(100000):
        hashlib.sha256(b"sandiku123").digest()
    per_hash = (time.perf_counter() - t) / 100000
    t = time.perf_counter()
    hashlib.pbkdf2_hmac("sha256", sandi, salt, 200_000, 64)
    per_kdf = time.perf_counter() - t
    print(f"1 tebakan dengan SHA-256 biasa : {per_hash * 1e6:8.2f} mikrodetik")
    print(f"1 tebakan dengan PBKDF2 200 rb : {per_kdf * 1e3:8.1f} milidetik  (sekitar {per_kdf / per_hash:,.0f}x lebih mahal)")
    print("Bagi pengguna sah hanya terasa sepersekian detik, bagi penebak sandi jutaan tebakan jadi sangat lambat.")
