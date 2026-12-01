"""Poster, rating, and synopsis metadata resolver for MovieMatch."""

from __future__ import annotations

import base64
import html
import re
import textwrap
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import requests

_ALT_TITLE_PATTERN = re.compile(r"\s*\([^)]*\)")

_GENRE_PALETTES: dict[str, tuple[str, str, str]] = {
    "Action": ("#1f0910", "#991b1b", "#f97316"),
    "Adventure": ("#0b1d26", "#0f766e", "#f59e0b"),
    "Animation": ("#1a1033", "#6d28d9", "#ec4899"),
    "Children": ("#112233", "#0284c7", "#38bdf8"),
    "Comedy": ("#261909", "#d97706", "#facc15"),
    "Crime": ("#111318", "#374151", "#ef4444"),
    "Documentary": ("#0f1f1c", "#115e59", "#2dd4bf"),
    "Drama": ("#171124", "#4c1d95", "#a78bfa"),
    "Fantasy": ("#160e2e", "#5b21b6", "#c084fc"),
    "Film-Noir": ("#090a0d", "#1f2937", "#9ca3af"),
    "Horror": ("#180609", "#7f1d1d", "#dc2626"),
    "IMAX": ("#09182b", "#1d4ed8", "#22d3ee"),
    "Musical": ("#270f24", "#be185d", "#f472b6"),
    "Mystery": ("#0c1624", "#1e3a8a", "#60a5fa"),
    "Romance": ("#290b18", "#be123c", "#fb7185"),
    "Sci-Fi": ("#061826", "#0369a1", "#22d3ee"),
    "Thriller": ("#130f1c", "#312e81", "#f43f5e"),
    "War": ("#1c1917", "#57534e", "#d97706"),
    "Western": ("#24150c", "#92400e", "#f59e0b"),
}


@dataclass(frozen=True)
class MovieMetadata:
    """Resolved visual and editorial metadata for a movie."""

    poster_url: str
    rating: str | None
    rating_source: str | None
    overview: str | None
    content_rating: str | None
    is_fallback_poster: bool


def clean_query_title(display_title: str) -> str:
    """Strip alternate foreign titles in parentheses to improve API matching."""
    cleaned = _ALT_TITLE_PATTERN.sub("", display_title or "").strip()
    return cleaned or (display_title or "").strip()


def build_fallback_poster_data_uri(
    display_title: str,
    year: int | None,
    genres: tuple[str, ...],
) -> str:
    """Generate a deterministic cinematic SVG poster encoded as a data URI."""
    primary_genre = genres[0] if genres else "Drama"
    bg_dark, bg_mid, accent = _GENRE_PALETTES.get(
        primary_genre, ("#10131f", "#1e293b", "#e50914")
    )

    clean_title = clean_query_title(display_title)
    wrapped_lines = textwrap.wrap(clean_title, width=16)[:4]
    if len(wrapped_lines) == 4 and len(clean_title) > 58:
        wrapped_lines[-1] = wrapped_lines[-1][:13].rstrip() + "..."

    title_svg_lines = []
    start_y = 228 - (len(wrapped_lines) - 1) * 18
    for idx, line in enumerate(wrapped_lines):
        y = start_y + idx * 36
        title_svg_lines.append(
            f'<text x="150" y="{y}" text-anchor="middle" fill="#F8FAFC" '
            f'font-family="Segoe UI, Inter, Arial, sans-serif" font-size="25" '
            f'font-weight="800" letter-spacing="0.4">{html.escape(line)}</text>'
        )

    genre_text = " • ".join(genres[:3]) if genres else "Cinema"
    year_text = str(year) if year else "CLASSIC"
    initials = "".join(word[0].upper() for word in clean_title.split()[:2] if word) or "MM"

    perforations = []
    for py in range(18, 438, 28):
        perforations.append(
            f'<rect x="10" y="{py}" width="8" height="14" rx="2" fill="#0B0D13" fill-opacity="0.55"/>'
        )
        perforations.append(
            f'<rect x="282" y="{py}" width="8" height="14" rx="2" fill="#0B0D13" fill-opacity="0.55"/>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 450" width="300" height="450">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_dark}"/>
      <stop offset="55%" stop-color="{bg_mid}"/>
      <stop offset="100%" stop-color="#090B10"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="32%" r="55%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="300" height="450" fill="url(#bg)"/>
  <rect width="300" height="450" fill="url(#glow)"/>
  {''.join(perforations)}
  <rect x="28" y="24" width="244" height="402" rx="14" fill="none" stroke="{accent}" stroke-opacity="0.35" stroke-width="1.2"/>
  <rect x="104" y="54" width="92" height="26" rx="13" fill="{accent}" fill-opacity="0.22" stroke="{accent}" stroke-opacity="0.65"/>
  <text x="150" y="72" text-anchor="middle" fill="#F8FAFC" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="700" letter-spacing="2">{html.escape(year_text)}</text>
  <circle cx="150" cy="138" r="34" fill="#0B0D13" fill-opacity="0.55" stroke="{accent}" stroke-opacity="0.6" stroke-width="1.5"/>
  <text x="150" y="148" text-anchor="middle" fill="{accent}" font-family="Segoe UI, Arial, sans-serif" font-size="24" font-weight="800" letter-spacing="1.5">{html.escape(initials)}</text>
  {''.join(title_svg_lines)}
  <line x1="70" y1="322" x2="230" y2="322" stroke="{accent}" stroke-opacity="0.45" stroke-width="1.2"/>
  <text x="150" y="348" text-anchor="middle" fill="#CBD5E1" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600">{html.escape(genre_text)}</text>
  <text x="150" y="398" text-anchor="middle" fill="#94A3B8" font-family="Segoe UI, Arial, sans-serif" font-size="10" letter-spacing="2.4">MOVIEMATCH EDITION</text>
</svg>"""
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _fetch_from_tmdb(
    title: str,
    year: int | None,
    tmdb_api_key: str,
    timeout: float = 3.0,
) -> MovieMetadata | None:
    if not tmdb_api_key:
        return None
    params: dict[str, str | int] = {"query": clean_query_title(title), "include_adult": "false"}
    if year:
        params["year"] = year

    headers: dict[str, str] = {}
    # Support both v3 API key (32 chars) and v4 Bearer token.
    if len(tmdb_api_key.strip()) > 40:
        headers["Authorization"] = f"Bearer {tmdb_api_key.strip()}"
    else:
        params["api_key"] = tmdb_api_key.strip()

    try:
        resp = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params=params,
            headers=headers,
            timeout=timeout,
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if not results and year:
            params.pop("year", None)
            resp = requests.get(
                "https://api.themoviedb.org/3/search/movie",
                params=params,
                headers=headers,
                timeout=timeout,
            )
            resp.raise_for_status()
            results = resp.json().get("results") or []
        if not results:
            return None

        best = results[0]
        poster_path = best.get("poster_path")
        if not poster_path:
            return None

        vote_avg = best.get("vote_average")
        rating_str = f"{float(vote_avg):.1f}/10" if vote_avg else None
        return MovieMetadata(
            poster_url=f"https://image.tmdb.org/t/p/w500{poster_path}",
            rating=rating_str,
            rating_source="TMDB" if rating_str else None,
            overview=best.get("overview") or None,
            content_rating=None,
            is_fallback_poster=False,
        )
    except Exception:
        return None


def _fetch_from_omdb(
    title: str,
    year: int | None,
    omdb_api_key: str,
    timeout: float = 3.0,
) -> MovieMetadata | None:
    if not omdb_api_key:
        return None
    params: dict[str, str | int] = {
        "apikey": omdb_api_key.strip(),
        "t": clean_query_title(title),
        "type": "movie",
    }
    if year:
        params["y"] = year

    try:
        resp = requests.get("https://www.omdbapi.com/", params=params, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        if data.get("Response") != "True":
            return None

        poster = data.get("Poster")
        if not poster or poster == "N/A":
            return None

        imdb_rating = data.get("imdbRating")
        rating_str = f"{imdb_rating}/10" if imdb_rating and imdb_rating != "N/A" else None
        plot = data.get("Plot")
        rated = data.get("Rated")
        return MovieMetadata(
            poster_url=poster,
            rating=rating_str,
            rating_source="IMDb" if rating_str else None,
            overview=plot if plot and plot != "N/A" else None,
            content_rating=rated if rated and rated != "N/A" else None,
            is_fallback_poster=False,
        )
    except Exception:
        return None


def _fetch_from_itunes(
    title: str,
    year: int | None,
    timeout: float = 2.5,
) -> MovieMetadata | None:
    query = clean_query_title(title)
    try:
        resp = requests.get(
            "https://itunes.apple.com/search",
            params={"term": query, "media": "movie", "entity": "movie", "limit": 5},
            timeout=timeout,
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if not results:
            return None

        best = results[0]
        if year:
            for item in results:
                release_date = str(item.get("releaseDate") or "")
                if release_date.startswith(str(year)):
                    best = item
                    break

        artwork = best.get("artworkUrl100")
        if not artwork:
            return None
        poster_url = artwork.replace("100x100bb", "600x600bb")
        return MovieMetadata(
            poster_url=poster_url,
            rating=None,
            rating_source=None,
            overview=best.get("longDescription") or best.get("shortDescription") or None,
            content_rating=best.get("contentAdvisoryRating") or None,
            is_fallback_poster=False,
        )
    except Exception:
        return None


def resolve_movie_metadata(
    display_title: str,
    year: int | None,
    genres: tuple[str, ...],
    tmdb_api_key: str = "",
    omdb_api_key: str = "",
    enable_itunes_fallback: bool = True,
) -> MovieMetadata:
    """Resolve movie poster, rating, and overview using configured sources + fallback."""
    if tmdb_api_key:
        meta = _fetch_from_tmdb(display_title, year, tmdb_api_key)
        if meta is not None:
            return meta

    if omdb_api_key:
        meta = _fetch_from_omdb(display_title, year, omdb_api_key)
        if meta is not None:
            return meta

    if enable_itunes_fallback:
        meta = _fetch_from_itunes(display_title, year)
        if meta is not None:
            return meta

    return MovieMetadata(
        poster_url=build_fallback_poster_data_uri(display_title, year, genres),
        rating=None,
        rating_source=None,
        overview=None,
        content_rating=None,
        is_fallback_poster=True,
    )


def resolve_batch_metadata(
    items: list[tuple[int, str, int | None, tuple[str, ...]]],
    tmdb_api_key: str = "",
    omdb_api_key: str = "",
    enable_itunes_fallback: bool = True,
    max_workers: int = 8,
) -> dict[int, MovieMetadata]:
    """Fetch metadata for multiple movies concurrently."""
    if not items:
        return {}

    def _worker(entry: tuple[int, str, int | None, tuple[str, ...]]) -> tuple[int, MovieMetadata]:
        movie_id, display_title, year, genres = entry
        meta = resolve_movie_metadata(
            display_title=display_title,
            year=year,
            genres=genres,
            tmdb_api_key=tmdb_api_key,
            omdb_api_key=omdb_api_key,
            enable_itunes_fallback=enable_itunes_fallback,
        )
        return movie_id, meta

    results: dict[int, MovieMetadata] = {}
    with ThreadPoolExecutor(max_workers=min(max_workers, len(items))) as executor:
        for movie_id, meta in executor.map(_worker, items):
            results[movie_id] = meta
    return results
