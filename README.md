# Zonasi Risiko Banjir — Fuzzy Sugeno

Aplikasi Streamlit berbahasa Indonesia untuk menghitung skor risiko dan zona
banjir dari curah hujan harian (mm/hari) dan ketinggian air (cm).

## Menjalankan aplikasi

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

## Publikasi agar bisa diakses umum

Aplikasi dapat di-host gratis melalui [Streamlit Community Cloud](https://share.streamlit.io/).
Sebelum deploy, unggah kode proyek ke repository GitHub. Sertakan `app.py`,
`requirements.txt`, modul Python pendukung, dan
`dataset_curah_hujan_ketinggian_air.csv` di repository karena semuanya
dibutuhkan aplikasi. Folder `.venv` tidak perlu diunggah.

1. Masuk ke Streamlit Community Cloud menggunakan akun GitHub.
2. Pilih **Create app**, lalu pilih repository, branch, dan file entrypoint
   `app.py`.
3. Di **Advanced settings**, pilih Python **3.13** agar sesuai dengan
   lingkungan pengembangan proyek ini.
4. Deploy aplikasi. Setelah selesai, atur **Sharing** ke publik bila belum
   publik, lalu bagikan URL berakhiran `streamlit.app`.

Repository GitHub publik juga membuat kode sumber dapat dilihat siapa saja.
Jika hanya aplikasinya yang ingin dibagikan, gunakan repository privat dan
atur akses aplikasi menjadi publik pada pengaturan **Sharing**. Jangan unggah
data rahasia atau file `secrets.toml`; file CSV yang diunggah pengguna diproses
oleh server aplikasi.

## Menggunakan CSV

Pada mode **Analisis CSV**, unggah file dengan dua kolom numerik. Pilih kolom
curah hujan dan ketinggian air pada menu yang tersedia. Aplikasi menyediakan
template dan mengunduh salinan data beserta skor Sugeno dan zona risikonya.
Nilai di luar batas skala yang dipilih atau bukan angka ditampilkan sebagai
baris yang dilewati, bukan diproses diam-diam.

Mode **Analisis dataset bawaan** langsung membaca
`dataset_curah_hujan_ketinggian_air.csv`, menghitung skor Sugeno dan zona risiko
setiap baris, menampilkan ringkasan hasil, serta mengunduh hasil analisis
sebagai CSV.

Mode **Lihat sample submission** memuat `sample_submission.csv` dari folder
proyek atau subfolder `sample_submission.csv`, menampilkan ringkasan serta
pratinjau, dan menyediakan unduhan salinan aslinya.

## Catatan dataset dan metode

File `dataset_curah_hujan_ketinggian_air.csv` menyediakan kolom `tanggal`,
`curah_hujan`, dan `ketinggian_air` untuk mode analisis dataset bawaan.
Notebook `deteksi-banjir-adib-daffa-randi.ipynb` juga merujuk ke dataset Kaggle
Flood Prediction (`train.csv`), dengan fitur seperti `MonsoonIntensity` dan
target `FloodProbability`; `sample_submission.csv` (jika tersedia) adalah
format keluaran berisi `id` dan `FloodProbability`, bukan data fitur untuk
menghitung Sugeno. Aturan Sugeno dan konsekuennya tetap parameter prototipe,
bukan model yang dilatih atau divalidasi dengan label kejadian banjir.
Kalibrasikan fungsi keanggotaan, konsekuen, dan ambang zona menggunakan data
pengamatan lokal sebelum digunakan sebagai dukungan keputusan.
