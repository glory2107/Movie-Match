"""MovieMatch — AI Movie Recommendation System (Streamlit Web App)."""

from __future__ import annotations

import html
import os
from pathlib import Path

import streamlit as st

from metadata import MovieMetadata, resolve_batch_metadata
from recommender import MovieRecommender

APP_TITLE = "MovieMatch — AI Movie Recommendation System"
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"

POPULAR_PICKS: list[tuple[str, str]] = [
    ("Toy Story (1995)", "Toy Story (1995)"),
    ("The Matrix (1999)", "Matrix, The (1999)"),
    ("Inception (2010)", "Inception (2010)"),
    ("Interstellar (2014)", "Interstellar (2014)"),
    ("The Dark Knight (2008)", "Dark Knight, The (2008)"),
    ("Spirited Away (2001)", "Spirited Away (Sen to Chihiro no kamikakushi) (2001)"),
]


def _get_secret(key: str) -> str:
    """Safely read API keys from environment variables or st.secrets."""
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val
    try:
        return str(st.secrets.get(key, "")).strip()
    except Exception:
        return ""


@st.cache_resource(show_spinner="Memuat model rekomendasi MovieMatch...")
def load_recommender() -> MovieRecommender:
    return MovieRecommender(MODEL_PATH)


@st.cache_data(ttl=86400, show_spinner=False)
def cached_batch_metadata(
    items: tuple[tuple[int, str, int | None, tuple[str, ...]], ...],
    tmdb_api_key: str,
    omdb_api_key: str,
    enable_itunes_fallback: bool,
) -> dict[int, MovieMetadata]:
    return resolve_batch_metadata(
        list(items),
        tmdb_api_key=tmdb_api_key,
        omdb_api_key=omdb_api_key,
        enable_itunes_fallback=enable_itunes_fallback,
    )


def inject_cinematic_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700;800&family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --bg-primary: #0B0D13;
            --bg-card: #141824;
            --bg-elevated: #1B2132;
            --accent-red: #E50914;
            --accent-gold: #F5C518;
            --accent-cyan: #22D3EE;
            --text-primary: #F8FAFC;
            --text-muted: #94A3B8;
            --border-subtle: rgba(148, 163, 184, 0.16);
        }

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }

        .stApp {
            background:
                radial-gradient(circle at 12% 8%, rgba(229, 9, 20, 0.16), transparent 38%),
                radial-gradient(circle at 88% 12%, rgba(34, 211, 238, 0.10), transparent 36%),
                linear-gradient(180deg, #090B10 0%, #0B0D13 45%, #0F131D 100%);
            color: var(--text-primary);
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0E121B 0%, #111623 100%);
            border-right: 1px solid var(--border-subtle);
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3rem;
            max-width: 1320px;
        }

        .hero-banner {
            position: relative;
            overflow: hidden;
            background: linear-gradient(135deg, rgba(20, 24, 36, 0.96) 0%, rgba(15, 19, 30, 0.92) 60%, rgba(45, 11, 18, 0.85) 100%);
            border: 1px solid rgba(229, 9, 20, 0.28);
            border-radius: 20px;
            padding: 2rem 2.2rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
        }

        .hero-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            background: rgba(229, 9, 20, 0.16);
            border: 1px solid rgba(229, 9, 20, 0.42);
            color: #FDA4AF;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.8rem;
        }

        .hero-title {
            font-family: 'Outfit', sans-serif;
            font-size: clamp(1.9rem, 3.2vw, 2.85rem);
            font-weight: 800;
            line-height: 1.12;
            margin: 0 0 0.55rem 0;
            background: linear-gradient(90deg, #FFFFFF 0%, #E2E8F0 65%, #FDA4AF 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .hero-subtitle {
            color: #CBD5E1;
            font-size: 0.98rem;
            line-height: 1.55;
            max-width: 780px;
            margin: 0 0 1.15rem 0;
        }

        .hero-stats {
            display: flex;
            flex-wrap: wrap;
            gap: 0.65rem;
        }

        .stat-pill {
            background: rgba(15, 23, 42, 0.78);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 10px;
            padding: 0.42rem 0.85rem;
            font-size: 0.82rem;
            color: #E2E8F0;
            font-weight: 500;
        }

        .stat-pill strong {
            color: #F8FAFC;
        }

        .section-heading {
            font-family: 'Outfit', sans-serif;
            font-size: 1.32rem;
            font-weight: 700;
            color: #F8FAFC;
            margin: 0.2rem 0 0.75rem 0;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .movie-card {
            background: linear-gradient(180deg, #161B28 0%, #10141F 100%);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 16px;
            overflow: hidden;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
            margin-bottom: 0.55rem;
        }

        .movie-card:hover {
            transform: translateY(-4px);
            border-color: rgba(229, 9, 20, 0.55);
            box-shadow: 0 18px 36px rgba(229, 9, 20, 0.16);
        }

        .poster-wrap {
            position: relative;
            width: 100%;
            aspect-ratio: 2 / 3;
            background: #0B0D13;
            overflow: hidden;
        }

        .poster-wrap img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }

        .rank-badge {
            position: absolute;
            top: 10px;
            left: 10px;
            background: rgba(11, 13, 19, 0.86);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.18);
            color: #F8FAFC;
            font-family: 'Outfit', sans-serif;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 0.24rem 0.6rem;
            border-radius: 999px;
        }

        .sim-badge {
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(8, 47, 73, 0.90);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(34, 211, 238, 0.55);
            color: #67E8F9;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.24rem 0.6rem;
            border-radius: 999px;
        }

        .card-body {
            padding: 0.9rem 0.95rem 0.95rem 0.95rem;
        }

        .card-title {
            font-family: 'Outfit', sans-serif;
            font-size: 1.02rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.3;
            min-height: 2.65rem;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
            margin-bottom: 0.42rem;
        }

        .card-meta-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.8rem;
            color: #CBD5E1;
            margin-bottom: 0.55rem;
        }

        .rating-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.28rem;
            padding: 0.16rem 0.52rem;
            border-radius: 6px;
            background: rgba(245, 197, 24, 0.14);
            border: 1px solid rgba(245, 197, 24, 0.35);
            color: #FDE047;
            font-weight: 600;
            font-size: 0.76rem;
        }

        .rating-pill-muted {
            background: rgba(148, 163, 184, 0.10);
            border: 1px solid rgba(148, 163, 184, 0.22);
            color: #94A3B8;
        }

        .sim-bar-track {
            width: 100%;
            height: 6px;
            background: rgba(148, 163, 184, 0.16);
            border-radius: 999px;
            overflow: hidden;
            margin-bottom: 0.65rem;
        }

        .sim-bar-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #E50914 0%, #F59E0B 50%, #22D3EE 100%);
        }

        .genre-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.32rem;
            min-height: 2.9rem;
            align-content: flex-start;
        }

        .genre-chip {
            font-size: 0.71rem;
            padding: 0.16rem 0.5rem;
            border-radius: 999px;
            background: rgba(148, 163, 184, 0.12);
            border: 1px solid rgba(148, 163, 184, 0.22);
            color: #CBD5E1;
            font-weight: 500;
        }

        .genre-chip-match {
            background: rgba(229, 9, 20, 0.18);
            border: 1px solid rgba(229, 9, 20, 0.50);
            color: #FECDD3;
            font-weight: 600;
        }

        .fav-spotlight {
            background: linear-gradient(135deg, rgba(22, 27, 40, 0.95), rgba(16, 20, 31, 0.98));
            border: 1px solid rgba(245, 197, 24, 0.28);
            border-radius: 16px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
        }

        .stButton > button {
            border-radius: 10px;
            font-weight: 600;
            transition: all 0.18s ease;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_rating_badge(meta: MovieMetadata) -> str:
    if meta.rating:
        src = f" {html.escape(meta.rating_source)}" if meta.rating_source else ""
        return f'<span class="rating-pill">★ {html.escape(meta.rating)}{src}</span>'
    if meta.content_rating:
        return (
            '<span class="rating-pill rating-pill-muted">'
            f"{html.escape(meta.content_rating)}"
            "</span>"
        )
    return '<span class="rating-pill rating-pill-muted">★ N/A</span>'


def render_movie_card(
    rank: int,
    display_title: str,
    year: int | None,
    genres: tuple[str, ...],
    matched_genres: tuple[str, ...],
    similarity_score: float,
    meta: MovieMetadata,
) -> None:
    pct = max(0.0, min(100.0, similarity_score * 100.0))
    year_label = str(year) if year else "N/A"
    safe_title = html.escape(display_title)
    safe_poster = html.escape(meta.poster_url, quote=True)
    rating_html = format_rating_badge(meta)

    matched_set = set(matched_genres)
    if genres:
        genre_chips = "".join(
            f'<span class="genre-chip {"genre-chip-match" if g in matched_set else ""}">'
            f"{html.escape(g)}</span>"
            for g in genres[:4]
        )
    else:
        genre_chips = '<span class="genre-chip">Unclassified</span>'

    card_html = f"""
    <div class="movie-card">
      <div class="poster-wrap">
        <img src="{safe_poster}" alt="{safe_title}" loading="lazy"/>
        <span class="rank-badge">#{rank}</span>
        <span class="sim-badge">{pct:.1f}% Match</span>
      </div>
      <div class="card-body">
        <div class="card-title" title="{safe_title}">{safe_title}</div>
        <div class="card-meta-row">
          <span>📅 {year_label}</span>
          {rating_html}
        </div>
        <div class="sim-bar-track" title="Cosine Similarity: {similarity_score:.4f}">
          <div class="sim-bar-fill" style="width: {pct:.1f}%;"></div>
        </div>
        <div class="genre-row">{genre_chips}</div>
      </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🎬",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_cinematic_css()

    if not MODEL_PATH.exists():
        st.error(
            f"File model tidak ditemukan di `{MODEL_PATH}`. "
            "Pastikan `model.pkl` berada di direktori yang sama dengan `app.py`."
        )
        st.stop()

    recommender = load_recommender()

    # Initialize session state for favorites.
    if "favorite_titles" not in st.session_state:
        default_title = "Toy Story (1995)"
        if recommender.get_movie_by_title(default_title) is None:
            default_title = str(recommender.movies["title"].iloc[0])
        st.session_state.favorite_titles = [default_title]

    # ---------------- SIDEBAR ----------------
    with st.sidebar:
        st.markdown("## 🎛️ Kontrol Rekomendasi")
        top_n = st.slider(
            "Jumlah Film Rekomendasi",
            min_value=4,
            max_value=20,
            value=8,
            step=4,
            help="Menentukan banyaknya film serupa yang ditampilkan.",
        )

        selected_result_genres = st.multiselect(
            "Filter Genre Rekomendasi",
            options=recommender.all_genres,
            default=[],
            placeholder="Semua genre",
            help="Hanya tampilkan rekomendasi yang memiliki seluruh genre terpilih.",
        )

        year_range = st.slider(
            "Rentang Tahun Rilis",
            min_value=recommender.min_year,
            max_value=recommender.max_year,
            value=(recommender.min_year, recommender.max_year),
        )

        min_sim_pct = st.slider(
            "Minimum Similarity Score (%)",
            min_value=0,
            max_value=95,
            value=0,
            step=5,
        )

        st.divider()
        st.markdown("### 🖼️ Sumber Poster & Rating")
        secret_tmdb = _get_secret("TMDB_API_KEY")
        secret_omdb = _get_secret("OMDB_API_KEY")

        tmdb_input = st.text_input(
            "TMDB API Key / Token (Opsional)",
            value=secret_tmdb,
            type="password",
            help="Mengambil poster resolusi tinggi dan rating TMDB secara real-time.",
        )
        omdb_input = st.text_input(
            "OMDb API Key (Opsional)",
            value=secret_omdb,
            type="password",
            help="Alternatif sumber poster dan rating IMDb.",
        )
        enable_itunes = st.toggle(
            "Poster Film Otomatis (Tanpa API Key)",
            value=True,
            help="Menggunakan iTunes Movie Search untuk poster jika TMDB/OMDb key kosong.",
        )

        if not tmdb_input and not omdb_input:
            st.caption(
                "Tip: Tambahkan `TMDB_API_KEY` atau `OMDB_API_KEY` di sidebar atau "
                "Streamlit Secrets untuk menampilkan rating TMDB/IMDb."
            )

        st.divider()
        st.markdown("### 🧠 Tentang Model")
        st.markdown(
            f"""
            - **Metode:** Content-Based Filtering
            - **Representasi:** TF-IDF (`{recommender.num_features}` fitur)
            - **Metrik:** Cosine Similarity
            - **Dataset:** MovieLens Small (`{recommender.total_movies:,}` film)
            - **Status:** Pre-trained `model.pkl` (tanpa retraining)
            """
        )

    # ---------------- HERO BANNER ----------------
    st.markdown(
        f"""
        <div class="hero-banner">
          <div class="hero-kicker">🎬 AI Content-Based Movie Recommender</div>
          <h1 class="hero-title">MovieMatch — AI Movie Recommendation System</h1>
          <p class="hero-subtitle">
            Temukan film serupa dengan selera sinematik Anda menggunakan
            <strong>TF-IDF Vectorization</strong> dan <strong>Cosine Similarity</strong>
            dari dataset MovieLens Small. Cari film, susun daftar favorit, dan jelajahi
            rekomendasi terbaik lengkap dengan poster, genre, rating, dan similarity score.
          </p>
          <div class="hero-stats">
            <span class="stat-pill">🎞️ <strong>{recommender.total_movies:,}</strong> Film Terindeks</span>
            <span class="stat-pill">🏷️ <strong>{len(recommender.all_genres)}</strong> Genre Unik</span>
            <span class="stat-pill">📐 <strong>TF-IDF + Cosine Similarity</strong></span>
            <span class="stat-pill">⚡ <strong>Pre-trained</strong> model.pkl</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------------- SEARCH & FAVORITE SELECTION ----------------
    st.markdown('<div class="section-heading">🔍 Pencarian & Pemilihan Film Favorit</div>', unsafe_allow_html=True)

    search_col, filter_col = st.columns([2.2, 1.3], gap="medium")
    with search_col:
        search_query = st.text_input(
            "Cari Judul Film atau Kata Kunci",
            placeholder="Ketik judul film... contoh: Toy Story, Matrix, Inception, Interstellar",
            key="movie_search_input",
        )
    with filter_col:
        search_genre_filter = st.multiselect(
            "Filter Pencarian Berdasarkan Genre",
            options=recommender.all_genres,
            default=[],
            placeholder="Semua genre",
        )

    # Quick-pick chips for instant exploration.
    st.caption("Pilihan Populer Cepat:")
    chip_cols = st.columns(len(POPULAR_PICKS))
    for col, (label, canonical_title) in zip(chip_cols, POPULAR_PICKS):
        with col:
            if st.button(f"🎬 {label}", key=f"quick_{canonical_title}", use_container_width=True):
                if recommender.get_movie_by_title(canonical_title) is not None:
                    st.session_state.favorite_titles = [canonical_title]
                    st.rerun()

    filtered_df = recommender.search_movies(
        query=search_query,
        genres=search_genre_filter,
        limit=120,
    )
    filtered_titles = filtered_df["title"].astype(str).tolist()

    # Keep currently selected favorites visible in the selector options.
    selector_options = list(dict.fromkeys(st.session_state.favorite_titles + filtered_titles))

    sel_col1, sel_col2 = st.columns([3.2, 1.0], gap="medium")
    with sel_col1:
        chosen_favorites = st.multiselect(
            "Film Favorit Anda (bisa pilih 1 atau lebih untuk profil gabungan)",
            options=selector_options,
            default=st.session_state.favorite_titles,
            format_func=lambda raw_t: (
                lambda info: (
                    f"{info['display_title']} ({info['year']}) — {', '.join(info['genres'])}"
                    if info and info["year"]
                    else raw_t
                )
            )(recommender.get_movie_by_title(raw_t)),
            placeholder="Pilih satu atau beberapa film favorit...",
        )
        if chosen_favorites != st.session_state.favorite_titles:
            st.session_state.favorite_titles = chosen_favorites

    with sel_col2:
        st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
        if st.button("🎲 Film Acak", use_container_width=True, help="Pilih satu film acak sebagai favorit"):
            random_title = str(recommender.movies["title"].sample(1).iloc[0])
            st.session_state.favorite_titles = [random_title]
            st.rerun()

    if search_query.strip():
        st.caption(
            f"Menampilkan {len(filtered_df)} hasil pencarian teratas untuk "
            f"**\"{search_query.strip()}\"**."
        )

    active_favorites: list[str] = st.session_state.favorite_titles
    if not active_favorites:
        st.info("Silakan pilih minimal **1 film favorit** di atas untuk melihat rekomendasi AI.")
        st.stop()

    # ---------------- FAVORITE SPOTLIGHT ----------------
    st.markdown('<div class="section-heading">❤️ Profil Film Favorit Anda</div>', unsafe_allow_html=True)

    fav_records = [
        rec for title in active_favorites if (rec := recommender.get_movie_by_title(title)) is not None
    ]
    fav_meta_requests = tuple(
        (rec["movie_id"], rec["display_title"], rec["year"], rec["genres"])
        for rec in fav_records
    )
    fav_metadata_map = cached_batch_metadata(
        fav_meta_requests,
        tmdb_api_key=tmdb_input,
        omdb_api_key=omdb_input,
        enable_itunes_fallback=enable_itunes,
    )

    fav_cols = st.columns(min(3, len(fav_records)))
    for idx, rec in enumerate(fav_records):
        meta = fav_metadata_map[rec["movie_id"]]
        with fav_cols[idx % len(fav_cols)]:
            with st.container(border=True):
                p_col, info_col = st.columns([1.0, 2.1], gap="small")
                with p_col:
                    st.markdown(
                        f'<div class="poster-wrap" style="border-radius:10px;">'
                        f'<img src="{html.escape(meta.poster_url, quote=True)}" '
                        f'alt="{html.escape(rec["display_title"])}"/>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                with info_col:
                    st.markdown(f"**{rec['display_title']}**")
                    year_txt = str(rec["year"]) if rec["year"] else "N/A"
                    st.markdown(
                        f"<div style='font-size:0.84rem;color:#CBD5E1;margin-bottom:0.4rem;'>"
                        f"📅 {year_txt} &nbsp; {format_rating_badge(meta)}</div>",
                        unsafe_allow_html=True,
                    )
                    chips = "".join(
                        f'<span class="genre-chip genre-chip-match">{html.escape(g)}</span> '
                        for g in rec["genres"]
                    )
                    st.markdown(f'<div class="genre-row">{chips}</div>', unsafe_allow_html=True)
                    if meta.overview:
                        st.caption(meta.overview[:145] + ("..." if len(meta.overview) > 145 else ""))

    # ---------------- RECOMMENDATIONS ----------------
    recommendations = recommender.recommend(
        favorite_titles=active_favorites,
        top_n=top_n,
        filter_genres=selected_result_genres,
        year_range=year_range,
        min_similarity=min_sim_pct / 100.0,
    )

    st.markdown(
        f'<div class="section-heading">✨ Rekomendasi Film Serupa ({len(recommendations)} Film)</div>',
        unsafe_allow_html=True,
    )

    if not recommendations:
        st.warning(
            "Tidak ada rekomendasi yang memenuhi filter saat ini. "
            "Coba turunkan batas Minimum Similarity Score atau longgarkan filter Genre/Tahun."
        )
        st.stop()

    rec_meta_requests = tuple(
        (rec.movie_id, rec.display_title, rec.year, rec.genres)
        for rec in recommendations
    )
    with st.spinner("Menyiapkan poster, rating, dan detail film..."):
        rec_metadata_map = cached_batch_metadata(
            rec_meta_requests,
            tmdb_api_key=tmdb_input,
            omdb_api_key=omdb_input,
            enable_itunes_fallback=enable_itunes,
        )

    num_cols = 4
    for row_start in range(0, len(recommendations), num_cols):
        row_items = recommendations[row_start : row_start + num_cols]
        cols = st.columns(num_cols, gap="medium")
        for col_idx, rec in enumerate(row_items):
            rank = row_start + col_idx + 1
            meta = rec_metadata_map[rec.movie_id]
            with cols[col_idx]:
                render_movie_card(
                    rank=rank,
                    display_title=rec.display_title,
                    year=rec.year,
                    genres=rec.genres,
                    matched_genres=rec.matched_genres,
                    similarity_score=rec.similarity_score,
                    meta=meta,
                )

                btn_col1, btn_col2 = st.columns(2, gap="small")
                with btn_col1:
                    if st.button("🔍 Mirip Ini", key=f"focus_{rec.movie_id}", use_container_width=True):
                        st.session_state.favorite_titles = [rec.title]
                        st.rerun()
                with btn_col2:
                    already_fav = rec.title in st.session_state.favorite_titles
                    if st.button(
                        "✓ Favorit" if already_fav else "＋ Favorit",
                        key=f"addfav_{rec.movie_id}",
                        disabled=already_fav,
                        use_container_width=True,
                    ):
                        st.session_state.favorite_titles = st.session_state.favorite_titles + [rec.title]
                        st.rerun()

                with st.expander("Detail & Analisis Skor"):
                    st.write(f"**Judul Asli:** {rec.title}")
                    st.write(f"**Cosine Similarity:** `{rec.similarity_score:.4f}` ({rec.similarity_score * 100:.1f}%)")
                    matched_txt = ", ".join(rec.matched_genres) if rec.matched_genres else "Berdasarkan profil gabungan TF-IDF"
                    st.write(f"**Kesamaan Genre:** {matched_txt}")
                    if meta.overview:
                        st.write(f"**Sinopsis:** {meta.overview}")


if __name__ == "__main__":
    main()
