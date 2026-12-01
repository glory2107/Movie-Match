"""Content-Based Movie Recommendation Engine for MovieMatch."""

from __future__ import annotations

import pickle
import re
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.metrics.pairwise import cosine_similarity

_ARTICLE_PATTERN = re.compile(r"^(?P<main>.+?),\s*(?P<article>The|A|An)$", re.IGNORECASE)
_YEAR_PATTERN = re.compile(r"\((\d{4})\)\s*$")


@dataclass(frozen=True)
class MovieRecommendation:
    """Single recommended movie item with similarity metadata."""

    movie_id: int
    title: str
    display_title: str
    year: int | None
    genres: tuple[str, ...]
    matched_genres: tuple[str, ...]
    similarity_score: float


def parse_movie_title(raw_title: str) -> tuple[str, str, int | None]:
    """Parse raw MovieLens title into (clean_title, display_title, year).

    Example:
        "Matrix, The (1999)" -> ("Matrix, The", "The Matrix", 1999)
    """
    text = (raw_title or "").strip()
    year: int | None = None

    year_match = _YEAR_PATTERN.search(text)
    if year_match:
        year = int(year_match.group(1))
        title_no_year = text[: year_match.start()].strip()
    else:
        title_no_year = text

    article_match = _ARTICLE_PATTERN.match(title_no_year)
    if article_match:
        display_title = f"{article_match.group('article')} {article_match.group('main')}".strip()
    else:
        display_title = title_no_year

    return title_no_year, display_title, year


def parse_genres(raw_genres: str) -> tuple[str, ...]:
    """Split pipe-delimited MovieLens genre string into a clean tuple."""
    if not raw_genres or raw_genres == "(no genres listed)":
        return ()
    return tuple(g.strip() for g in str(raw_genres).split("|") if g.strip())


class MovieRecommender:
    """Loads pre-trained TF-IDF model.pkl and serves Content-Based recommendations."""

    def __init__(self, model_path: str | Path = "model.pkl") -> None:
        self.model_path = Path(model_path)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", InconsistentVersionWarning)
            with self.model_path.open("rb") as f:
                artifact = pickle.load(f)

        self.movies: pd.DataFrame = artifact["movies"].reset_index(drop=True).copy()
        self.tfidf = artifact["tfidf"]
        self.tfidf_matrix = artifact["tfidf_matrix"]

        parsed = self.movies["title"].astype(str).apply(parse_movie_title)
        self.movies["clean_title"] = parsed.apply(lambda item: item[0])
        self.movies["display_title"] = parsed.apply(lambda item: item[1])
        self.movies["year"] = parsed.apply(lambda item: item[2])
        self.movies["genre_list"] = self.movies["genres"].astype(str).apply(parse_genres)

        # Precompute lowercase search string covering both canonical and natural title forms.
        self.movies["_search_blob"] = (
            self.movies["title"].astype(str)
            + " "
            + self.movies["display_title"].astype(str)
            + " "
            + self.movies["genres"].astype(str)
        ).str.lower()

        self._title_to_idx: dict[str, int] = {
            title: idx for idx, title in enumerate(self.movies["title"].astype(str))
        }
        self._id_to_idx: dict[int, int] = {
            int(movie_id): idx for idx, movie_id in enumerate(self.movies["movieId"])
        }

        all_genres: set[str] = set()
        for genres in self.movies["genre_list"]:
            all_genres.update(genres)
        self.all_genres: list[str] = sorted(all_genres)

        valid_years = self.movies["year"].dropna().astype(int)
        self.min_year: int = int(valid_years.min()) if not valid_years.empty else 1900
        self.max_year: int = int(valid_years.max()) if not valid_years.empty else 2025

    @property
    def total_movies(self) -> int:
        return int(len(self.movies))

    @property
    def num_features(self) -> int:
        return int(self.tfidf_matrix.shape[1])

    def get_movie_by_title(self, title: str) -> dict | None:
        idx = self._title_to_idx.get(title)
        if idx is None:
            return None
        row = self.movies.iloc[idx]
        return {
            "index": idx,
            "movie_id": int(row["movieId"]),
            "title": str(row["title"]),
            "display_title": str(row["display_title"]),
            "year": int(row["year"]) if pd.notna(row["year"]) else None,
            "genres": tuple(row["genre_list"]),
        }

    def search_movies(
        self,
        query: str = "",
        genres: Iterable[str] | None = None,
        year_range: tuple[int, int] | None = None,
        limit: int = 100,
    ) -> pd.DataFrame:
        """Filter movies by title search query, genres, and optional release year range."""
        df = self.movies

        if query and query.strip():
            tokens = [tok.strip().lower() for tok in query.split() if tok.strip()]
            mask = pd.Series(True, index=df.index)
            for tok in tokens:
                mask &= df["_search_blob"].str.contains(re.escape(tok), regex=True)
            df = df[mask]

        selected_genres = set(genres or ())
        if selected_genres:
            df = df[df["genre_list"].apply(lambda g: selected_genres.issubset(set(g)))]

        if year_range is not None:
            start_y, end_y = year_range
            if start_y > self.min_year or end_y < self.max_year:
                df = df[df["year"].notna() & (df["year"] >= start_y) & (df["year"] <= end_y)]

        if query and query.strip():
            q_lower = query.strip().lower()
            starts = df["display_title"].str.lower().str.startswith(q_lower) | df["title"].str.lower().str.startswith(q_lower)
            df = df.assign(_starts=starts).sort_values(
                by=["_starts", "year", "title"],
                ascending=[False, False, True],
                na_position="last",
            ).drop(columns=["_starts"])

        return df.head(limit)

    def recommend(
        self,
        favorite_titles: list[str],
        top_n: int = 8,
        filter_genres: Iterable[str] | None = None,
        year_range: tuple[int, int] | None = None,
        min_similarity: float = 0.0,
    ) -> list[MovieRecommendation]:
        """Recommend movies similar to one or more favorite movies using TF-IDF cosine similarity."""
        indices = [self._title_to_idx[t] for t in favorite_titles if t in self._title_to_idx]
        if not indices:
            return []

        # Build normalized preference profile vector across selected favorite movies.
        if len(indices) == 1:
            profile_vec = self.tfidf_matrix[indices[0]]
        else:
            profile_dense = np.asarray(self.tfidf_matrix[indices].mean(axis=0))
            profile_vec = profile_dense

        similarities = cosine_similarity(profile_vec, self.tfidf_matrix).flatten()

        # Collect union of genres from favorites so UI can highlight shared genres.
        favorite_genres: set[str] = set()
        for idx in indices:
            favorite_genres.update(self.movies.iloc[idx]["genre_list"])

        excluded_indices = set(indices)
        required_genres = set(filter_genres or ())

        ranked_indices = np.argsort(similarities)[::-1]
        results: list[MovieRecommendation] = []

        for idx in ranked_indices:
            idx_int = int(idx)
            if idx_int in excluded_indices:
                continue

            score = float(similarities[idx_int])
            if score < min_similarity:
                break

            row = self.movies.iloc[idx_int]
            movie_genres = tuple(row["genre_list"])

            if required_genres and not required_genres.issubset(set(movie_genres)):
                continue

            movie_year = int(row["year"]) if pd.notna(row["year"]) else None
            if year_range is not None:
                start_y, end_y = year_range
                if start_y > self.min_year or end_y < self.max_year:
                    if movie_year is None or movie_year < start_y or movie_year > end_y:
                        continue

            matched = tuple(g for g in movie_genres if g in favorite_genres)
            results.append(
                MovieRecommendation(
                    movie_id=int(row["movieId"]),
                    title=str(row["title"]),
                    display_title=str(row["display_title"]),
                    year=movie_year,
                    genres=movie_genres,
                    matched_genres=matched,
                    similarity_score=score,
                )
            )

            if len(results) >= top_n:
                break

        return results
