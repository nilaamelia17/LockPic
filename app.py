"""LockPic. Jalankan dari dalam folder ini dengan: streamlit run app.py
Seluruh proses berjalan lokal, tanpa server penyimpanan, akun, atau basis data."""
import streamlit as st

import akuisisi_pengolahan as ap
import distribusi as dist
import keamanan as kmn
from pipeline import buka_foto, kunci_hasil, siapkan_foto

st.set_page_config(page_title="LockPic", page_icon="🔒", layout="wide")

# =====================================================================
#  PALET WARNA: ubah nilai di sini untuk memainkan warna.
#  (Warna dasar teks/input/tombol bawaan ada di .streamlit/config.toml)
# =====================================================================
PALET = {
    "latar-1": "#0B1B33",       # gradien latar, atas
    "latar-2": "#0F2A4D",       # gradien latar, bawah
    "kartu": "#12284A",         # warna kartu
    "kartu-garis": "#1F3A63",   # garis tepi kartu
    "aksen": "#6EA8FE",         # tombol, garis area unggah, judul "Pic"
    "aksen-teks": "#0B1B33",    # warna tulisan di atas tombol aksen
    "teks": "#E8EEF8",
    "teks-redup": "#9FB3D1",
}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bangers&family=Berkshire+Swash&family=Changa+One:ital@0;1&family=Google+Sans:ital,opsz,wght@0,17..18,400..700;1,17..18,400..700&family=Limelight&family=Quicksand:wght@300..700&family=Saira:ital,wght@0,100..900;1,100..900&family=Valley+Sans:ital,wght@0,100..900;1,100..900&display=swap');
:root{__VARS__}
.stApp{background:linear-gradient(160deg,var(--latar-1),var(--latar-2));color:var(--teks)}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer{visibility:hidden}
.block-container{padding-top:1.5rem;max-width:1250px}

/* header + hero */
.lp-bar{display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem}
.lp-logo{display:flex;align-items:center;gap:.5rem;font-size:1.4rem;font-weight:700;color:var(--teks)}
.lp-tag{font-size:.85rem;color:var(--teks-redup)}
.lp-hero{display:flex;justify-content:center;align-items:center;gap:2rem;margin:1rem 0 2rem}
.lp-judul{font-size:4rem;font-weight:800;line-height:1.05;color:var(--teks)}
.lp-judul span{color:var(--aksen)}
.lp-judul,.lp-logo{font-family:'Limelight',serif;font-weight:400}
.lp-sub{font-size:1.1rem;color:var(--teks-redup)}

/* kartu */
.st-key-kartu_kunci,.st-key-kartu_buka{background:var(--kartu);border:1px solid var(--kartu-garis);border-top-color:#3A5C91;border-radius:24px;padding:1.6rem 1.8rem;box-shadow:0 6px 0 #081428,0 16px 32px rgba(0,0,0,.45);transition:transform .2s,box-shadow .2s}
.st-key-kartu_kunci:hover,.st-key-kartu_buka:hover{transform:translateY(-4px);border-color:var(--aksen);box-shadow:0 10px 0 #081428,0 0 50px rgba(110,168,254,.35)}
.lp-kepala{display:flex;align-items:center;gap:1rem;margin-bottom:1.2rem}
.lp-ikon{font-size:1.8rem;width:3.4rem;height:3.4rem;display:flex;align-items:center;justify-content:center;border:1px solid var(--kartu-garis);border-radius:14px}
.lp-k-judul{font-size:1.5rem;font-weight:700;color:var(--teks)}
.lp-k-desk{font-size:.95rem;color:var(--teks-redup)}
.lp-fitur{display:flex;justify-content:space-between;gap:1rem;margin-top:1rem;margin-bottom:1rem;color:var(--teks)}
.lp-fitur div{display:flex;flex-direction:column}
.lp-fitur span{font-size:.8rem;color:var(--teks-redup)}

/* tombol */
button[kind="primary"],[data-testid="stBaseButton-primary"]{background:var(--aksen);border:none;border-radius:12px;font-weight:600}
button[kind="primary"] p,[data-testid="stBaseButton-primary"] p{color:var(--aksen-teks)}
[data-testid="stDownloadButton"] button{border:1px solid var(--aksen);border-radius:12px}

/* area unggah */
[data-testid="stFileUploaderDropzone"]{background:transparent;border:1.5px solid var(--aksen);border-radius:18px;padding:2rem 1rem;flex-direction:column;justify-content:center;align-items:center;gap:.8rem;text-align:center}
[data-testid="stFileUploaderDropzone"]>span{display:flex;justify-content:center;width:100%;margin:0}
[data-testid="stFileUploaderDropzoneInstructions"]{margin:0;justify-content:center}
[data-testid="stFileUploaderDropzoneInstructions"] span,[data-testid="stFileUploaderDropzoneInstructions"] small{display:none}
[data-testid="stFileUploaderDropzoneInstructions"]::before{content:"Tarik dan lepas file di sini";font-weight:600;color:var(--teks)}
.st-key-up_vault [data-testid="stFileUploaderDropzoneInstructions"]::before{content:"Tarik dan lepas file .vault di sini"}
[data-testid="stFileUploaderDropzone"] button{font-size:0;background:var(--aksen);border:none;border-radius:10px}
[data-testid="stFileUploaderDropzone"] button *{color:var(--aksen-teks)}
[data-testid="stFileUploaderDropzone"] button::after{content:"File";margin-left:.3rem;font-size:.95rem;font-weight:600;color:var(--aksen-teks)}

/* layar HP */
@media (max-width:640px){
  .block-container{padding-top:3rem}
  .lp-bar{flex-direction:column;gap:.4rem;margin-bottom:1rem}
  .lp-tag{font-size:.75rem;white-space:nowrap;text-align:center}
  .lp-hero{flex-direction:column;gap:.8rem;text-align:center}
  .lp-judul{font-size:2.6rem}
  .lp-sub{font-size:.95rem}
  .st-key-kartu_kunci,.st-key-kartu_buka{padding:1.2rem 1rem}
  .lp-fitur{flex-wrap:wrap}
}
</style>"""

LOGO = ('<svg width="{u}" height="{u}" viewBox="0 0 64 64" fill="none">'
        '<rect x="6" y="14" width="40" height="34" rx="6" style="fill:var(--aksen);opacity:.75"/>'
        '<rect x="14" y="8" width="26" height="12" rx="3" style="fill:var(--teks-redup);opacity:.7"/>'
        '<rect x="30" y="30" width="26" height="24" rx="5" style="fill:var(--aksen)"/>'
        '<path d="M36 30v-5a7 7 0 0 1 14 0v5" style="stroke:var(--aksen);stroke-width:4;fill:none"/>'
        '<circle cx="43" cy="41" r="3" style="fill:var(--latar-1)"/>'
        '<rect x="42" y="42" width="2" height="6" rx="1" style="fill:var(--latar-1)"/></svg>')

HERO = (
    '<div class="lp-bar"><div class="lp-logo">' + LOGO.format(u=34) + 'LockPic</div>'
    '<div class="lp-tag">❗ Simpan • Enkripsi • Bagikan dengan Aman</div></div>'
    '<div class="lp-hero">' + LOGO.format(u=110) +
    '<div><div class="lp-judul">Lock<span>Pic</span></div>'
    '<div class="lp-sub">Brankas Foto Dokumen Pribadi yang Ringan dan Aman</div></div></div>'
)

FITUR = ('<div class="lp-fitur">'
         '<div><b>CLAHE</b><span>Perbaikan Kontras</span></div>'
         '<div><b>Kompresi</b><span>Ela Codec</span></div>'
         '<div><b>Enkripsi</b><span>Ela Cipher</span></div></div>')

# Ikon gembok kartu: bentuk dan warnanya sama, hanya lengkungan atasnya yang beda.
_GEMBOK = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#E8EEF8" '
           'stroke-width="2.2" stroke-linecap="round">'
           '<rect x="5" y="11" width="14" height="10" rx="2" fill="#E8EEF8"/>'
           '<path d="{}"/></svg>')
IKON_KUNCI = _GEMBOK.format("M8 11V7a4 4 0 0 1 8 0v4")
IKON_BUKA = _GEMBOK.format("M8 11V7a4 4 0 0 1 7.5-2")

st.markdown(CSS.replace("__VARS__", "".join(f"--{k}:{v};" for k, v in PALET.items())),
            unsafe_allow_html=True)


# ------------------------------------------------------------------ util
@st.cache_data(show_spinner="Memproses dan mengompres...", max_entries=3)
def _siapkan(data_asli, nama, pakai_clahe, clip, gray, rot, kualitas, target):
    """Pengolahan + kompresi di-cache supaya tidak diulang tiap interaksi."""
    return siapkan_foto(data_asli, nama, pakai_clahe=pakai_clahe, clip_limit=clip,
                        grayscale=gray, derajat_rotasi=rot, kualitas=kualitas, target_kb=target)


def fmt_ukuran(n: int) -> str:
    return f"{n / 1024:.1f} KB" if n < 1024 * 1024 else f"{n / (1024 * 1024):.2f} MB"


def kepala_kartu(ikon: str, judul: str, deskripsi: str) -> None:
    st.markdown(
        f'<div class="lp-kepala"><div class="lp-ikon">{ikon}</div>'
        f'<div><div class="lp-k-judul">{judul}</div><div class="lp-k-desk">{deskripsi}</div></div></div>',
        unsafe_allow_html=True)


# ------------------------------------------------------------ kartu KUNCI
def tampilkan_kunci() -> None:
    kepala_kartu(IKON_KUNCI, "Kunci Foto", "Perbaiki kualitas, kompres, dan amankan foto dokumen Anda.")

    sumber = st.radio("Sumber foto", ["Unggah berkas", "Kamera"], horizontal=True,
                      label_visibility="collapsed")
    if sumber == "Unggah berkas":
        berkas = st.file_uploader("Foto dokumen (JPG/PNG)", type=["jpg", "jpeg", "png"],
                                  key="up", label_visibility="collapsed")
        data_asli = berkas.getvalue() if berkas else None
        nama = berkas.name if berkas else ""
    else:
        foto = st.camera_input("Ambil foto dokumen", label_visibility="collapsed")
        data_asli = foto.getvalue() if foto else None
        nama = "kamera.jpg" if foto else ""

    if not data_asli:
        st.markdown(FITUR, unsafe_allow_html=True)
        return

    try:
        ap.validasi_gambar(data_asli, nama)
    except ap.ValidasiError as e:
        st.error(f"Berkas ditolak: {e}")
        return

    asli = ap.baca_gambar(data_asli)

    with st.expander("Pengaturan pengolahan dan kompresi", expanded=True):
        pakai_clahe = st.checkbox("Perbaiki kontras (CLAHE)", value=True)
        clip = st.slider("Kekuatan CLAHE", 1.0, 6.0, 2.0, 0.5, disabled=not pakai_clahe)
        gray = st.checkbox("Ubah ke grayscale", value=False)
        rot = st.selectbox("Rotasi (searah jarum jam)", [0, 90, 180, 270],
                           format_func=lambda d: f"{d}°")
        mode = st.radio("Mode kompresi", ["Kualitas", "Target ukuran"], horizontal=True)
        if mode == "Kualitas":
            kualitas = st.slider("Kualitas", 1, 100, 75)
            target = None
        else:
            kualitas = 75
            target = st.number_input("Ukuran maksimum (KB)", min_value=5, value=300, step=10)

    siap = _siapkan(data_asli, nama, pakai_clahe, clip, gray, rot, kualitas,
                    float(target) if target else None)
    diproses, hk = siap.diproses, siap.kompresi

    a, b = st.columns(2)
    a.image(asli, caption="Sebelum", use_container_width=True)
    b.image(diproses, caption="Sesudah", use_container_width=True)

    meta = kmn.baca_exif(data_asli)
    if meta:
        if kmn.punya_gps(meta):
            st.warning("Foto ini memuat data lokasi (GPS). Semuanya akan dihapus.")
        with st.expander(f"{len(meta)} entri metadata EXIF ditemukan pada foto asli"):
            st.table({"Tag": list(meta.keys()), "Nilai": list(meta.values())})
    else:
        st.info("Tidak ada metadata EXIF pada foto asli.")

    if target and not hk.target_tercapai:
        st.warning("Target ukuran terlalu kecil; dipakai kualitas terendah (1).")
    psnr, rasio = siap.psnr, siap.rasio
    m1, m2 = st.columns(2)
    m1.metric("Ukuran asli", fmt_ukuran(siap.ukuran_asli))
    m2.metric("Ukuran hasil", fmt_ukuran(hk.ukuran_byte))
    m3, m4 = st.columns(2)
    m3.metric("Rasio kompresi", f"{rasio:.2f}x")
    m4.metric("PSNR", "∞ dB" if psnr == float("inf") else f"{psnr:.2f} dB")
    st.caption(f"Kualitas terpakai: {hk.kualitas}. PSNR makin tinggi = makin mirip foto sebelum kompresi.")

    sandi = st.text_input("Kata sandi", type="password", key="sandi_kunci",
                          placeholder=f"Kata sandi (minimal {kmn.PANJANG_MIN_SANDI} karakter)",
                          label_visibility="collapsed")
    sandi2 = st.text_input("Ulangi kata sandi", type="password", key="sandi_kunci2",
                           placeholder="Ulangi kata sandi", label_visibility="collapsed")
    st.caption("Kata sandi tidak disimpan dan tidak bisa dipulihkan jika hilang. "
               "Sampaikan lewat jalur terpisah dari berkas .vault.")
    if st.button("Kunci Foto", type="primary", use_container_width=True, key="btn_kunci"):
        if sandi != sandi2:
            st.error("Kata sandi tidak sama.")
        else:
            try:
                with st.spinner("Mengenkripsi..."):
                    st.session_state["vault"] = kunci_hasil(siap, sandi)
            except kmn.SandiError as e:
                st.error(str(e))

    if "vault" in st.session_state:
        st.success(f"Berkas .vault siap ({fmt_ukuran(len(st.session_state['vault']))}).")
        st.download_button("⬇️ Unduh berkas .vault", st.session_state["vault"],
                           file_name=dist.nama_vault(nama), mime="application/octet-stream",
                           use_container_width=True)


# ------------------------------------------------------------ kartu BUKA
def tampilkan_buka() -> None:
    kepala_kartu(IKON_BUKA, "Buka Foto", "Dekripsi file .vault Anda dengan kata sandi.")

    bv = st.file_uploader("Berkas .vault", type=["vault"], key="up_vault",
                          label_visibility="collapsed")
    sandi_buka = st.text_input("Kata sandi", type="password", key="sandi_buka",
                               placeholder="Masukkan kata sandi", label_visibility="collapsed")
    if st.button("Buka Foto", type="primary", use_container_width=True, key="btn_buka"):
        if not bv:
            st.error("Unggah berkas .vault terlebih dahulu.")
        else:
            try:
                with st.spinner("Mendekripsi..."):
                    img, png = buka_foto(bv.getvalue(), bv.name, sandi_buka)
                st.session_state["hasil_buka"] = (img, png)
            except dist.VaultError as e:
                st.session_state.pop("hasil_buka", None)
                st.error(str(e))
            except kmn.DekripsiGagal:
                st.session_state.pop("hasil_buka", None)
                st.error("Kata sandi salah atau berkas rusak.")

    if "hasil_buka" in st.session_state:
        img, png = st.session_state["hasil_buka"]
        st.image(img, caption="Foto berhasil dibuka", use_container_width=True)
        st.download_button("⬇️ Unduh foto", png, file_name="foto.png", mime="image/png",
                           use_container_width=True)


# ------------------------------------------------------------------ halaman
st.markdown(HERO, unsafe_allow_html=True)
kol_kunci, kol_buka = st.columns(2, gap="large")
with kol_kunci:
    with st.container(key="kartu_kunci"):
        tampilkan_kunci()
with kol_buka:
    with st.container(key="kartu_buka"):
        tampilkan_buka()