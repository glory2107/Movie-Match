# 🎬 MovieMatch — AI Movie Recommendation System

Aplikasi web sistem rekomendasi film berbasis **Content-Based Filtering** menggunakan **TF-IDF Vectorization** dan **Cosine Similarity** pada dataset **MovieLens Small** (`9,742` film), dibangun dengan **Streamlit** dalam tampilan sinematik dark mode.

## ✨ Fitur Utama

- **Pre-trained Model (`model.pkl`)**: Menggunakan representasi TF-IDF dan matriks fitur siap pakai tanpa proses training ulang.
- **Pencarian Film Cerdas**: Pencarian judul film secara real-time (mendukung format artikel seperti `The Matrix` / `Matrix, The`), filter genre, dan rentang tahun rilis.
- **Multi-Favorit & Quick-Pick**: Pilih 1 film favorit atau gabungkan beberapa film favorit sekaligus untuk membentuk profil preferensi sinematik Anda.
- **Rekomendasi & Similarity Score**: Menampilkan Top-N film serupa lengkap dengan skor kemiripan (`0%–100%`), progress bar, dan sorotan genre yang cocok.
- **Poster, Genre, & Rating**:
  - Mendukung integrasi **TMDB API** (`TMDB_API_KEY`) dan **OMDb API** (`OMDB_API_KEY`) untuk poster resolusi tinggi, sinopsis, dan rating TMDB/IMDb.
  - Dilengkapi lookup poster otomatis (iTunes Movie Search) tanpa API key serta fallback poster sinematik SVG agar setiap kartu film tetap tampil rapi.

## 🗂️ Struktur Proyek

```text
Movie Match/
├── .streamlit/
│   └── config.toml      # Tema sinematik dark mode
├── app.py               # Antarmuka web Streamlit
├── recommender.py       # Mesin rekomendasi TF-IDF & Cosine Similarity
├── metadata.py          # Resolver poster, rating, dan sinopsis + fallback SVG
├── model.pkl            # Pre-trained TF-IDF & dataset MovieLens Small
├── requirements.txt     # Dependensi Python untuk lokal & Streamlit Cloud
├── .gitignore
└── README.md
```

## 🚀 Menjalankan Secara Lokal

1. **Install dependensi**
   ```bash
   pip install -r requirements.txt
   ```
2. **Jalankan aplikasi Streamlit**
   ```bash
   streamlit run app.py
   ```
3. Buka browser di `http://localhost:8501`.

## ☁️ Upload ke GitHub & Deploy ke Streamlit Community Cloud

1. **Inisialisasi & Push ke GitHub**
   ```bash
   git init
   git add .
   git commit -m "Deploy MovieMatch AI Movie Recommendation System"
   git branch -M main
   git remote add origin https://github.com/<username>/<repo-name>.git
   git push -u origin main
   ```
2. **Deploy di Streamlit Community Cloud**
   - Buka [share.streamlit.io](https://share.streamlit.io) dan login dengan akun GitHub Anda.
   - Klik **New app**, pilih repository `<repo-name>`, branch `main`, dan **Main file path**: `app.py`.
   - *(Opsional)* Untuk mengaktifkan rating TMDB / IMDb secara otomatis, buka **Advanced settings → Secrets** dan tambahkan:
     ```toml
     TMDB_API_KEY = "your_tmdb_api_key_here"
     # atau
     OMDB_API_KEY = "your_omdb_api_key_here"
     ```
   - Klik **Deploy** dan tunggu hingga aplikasi live secara online.
