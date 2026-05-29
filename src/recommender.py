"""
recommender.py — CineAI Pro v2
Hybrid ML Engine: Content-Based + Item-CF + SVD Matrix Factorization
"""
import numpy as np, pandas as pd, os, sys, joblib
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MinMaxScaler
from scipy.sparse.linalg import svds
from scipy.sparse import csr_matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class CineAIRecommender:
    def __init__(self):
        self.movies_df = None
        self.item_features = None
        self.item_similarity = None
        self.tfidf = None
        self.movie_id_to_idx = {}
        self.idx_to_movie_id = {}
        self.user_id_to_idx = {}
        self.ratings_matrix = None
        self.svd_user_factors = None
        self.svd_item_factors = None
        self.user_means = None
        self.is_fitted = False

    def build_from_db(self):
        from database import get_db, get_user_ratings
        conn = get_db()
        movies = conn.execute("SELECT * FROM movies WHERE is_now_playing=1").fetchall()
        ratings = conn.execute("SELECT user_id,movie_id,rating FROM movie_ratings").fetchall()
        conn.close()

        self.movies_df = pd.DataFrame([dict(m) for m in movies])
        ratings_df = pd.DataFrame([dict(r) for r in ratings])

        if self.movies_df.empty:
            return self

        mids = self.movies_df["id"].tolist()
        self.movie_id_to_idx = {mid: i for i, mid in enumerate(mids)}
        self.idx_to_movie_id = {i: mid for mid, i in self.movie_id_to_idx.items()}
        n = len(mids)

        # Content features
        self.movies_df["content"] = (
            self.movies_df["genres"].str.replace("|", " ", regex=False).fillna("") + " " +
            self.movies_df["language"].fillna("") + " " +
            self.movies_df["tags"].fillna("") + " " +
            self.movies_df["mood"].fillna("") + " " +
            self.movies_df["director"].fillna("") + " " +
            self.movies_df["awards"].fillna("")
        )
        self.tfidf = TfidfVectorizer(max_features=150, stop_words="english")
        tfidf_mat = self.tfidf.fit_transform(self.movies_df["content"]).toarray()
        num = MinMaxScaler().fit_transform(self.movies_df[["rating","duration_min","year","trending_score"]].fillna(0))
        self.item_features = np.hstack([tfidf_mat, num])
        self.item_similarity = cosine_similarity(self.item_features)
        np.fill_diagonal(self.item_similarity, 0)

        # Ratings matrix + SVD
        if not ratings_df.empty:
            uids = sorted(ratings_df["user_id"].unique())
            self.user_id_to_idx = {uid: i for i, uid in enumerate(uids)}
            nu = len(uids)
            self.ratings_matrix = np.zeros((nu, n))
            for _, row in ratings_df.iterrows():
                ui = self.user_id_to_idx.get(int(row["user_id"]))
                mi = self.movie_id_to_idx.get(int(row["movie_id"]))
                if ui is not None and mi is not None:
                    self.ratings_matrix[ui, mi] = row["rating"]
            centered = self.ratings_matrix.copy().astype(float)
            self.user_means = np.zeros(nu)
            for u in range(nu):
                rated = centered[u] > 0
                if rated.sum() > 0:
                    self.user_means[u] = centered[u][rated].mean()
                    centered[u][rated] -= self.user_means[u]
            k = min(20, min(nu, n) - 1)
            if k > 0:
                try:
                    U, sigma, Vt = svds(csr_matrix(centered), k=k)
                    idx = np.argsort(sigma)[::-1]
                    self.svd_user_factors = U[:, idx] * sigma[idx]
                    self.svd_item_factors = Vt[idx, :].T
                except Exception:
                    pass

        self.is_fitted = True
        print(f"  Recommender: {n} movies, {len(ratings_df)} ratings")
        return self

    def recommend_for_user(self, user_id, preferred_languages=None, n=12):
        from database import get_user_ratings
        mids = self.movies_df["id"].tolist()
        nm = len(mids)
        user_ratings = get_user_ratings(user_id)
        rated_ids = {r["movie_id"] for r in user_ratings}
        rated_map = {r["movie_id"]: r["rating"] for r in user_ratings}
        scores = np.zeros(nm)

        # Content-based
        if rated_map:
            profile = np.zeros(self.item_features.shape[1])
            tw = 0
            for mid, rating in rated_map.items():
                idx = self.movie_id_to_idx.get(mid)
                if idx is not None:
                    w = (rating - 1) / 4
                    profile += w * self.item_features[idx]; tw += w
            if tw > 0:
                profile /= tw
                cb = cosine_similarity([profile], self.item_features)[0]
                scores += 0.4 * cb

        # Item-CF
        if rated_map:
            cf = np.zeros(nm)
            for mid, rating in rated_map.items():
                si = self.movie_id_to_idx.get(mid)
                if si is not None:
                    cf += self.item_similarity[si] * (rating / 5.0)
            mn, mx = cf.min(), cf.max()
            if mx > mn: cf = (cf - mn) / (mx - mn)
            scores += 0.3 * cf

        # SVD
        if self.svd_user_factors is not None:
            ui = self.user_id_to_idx.get(user_id)
            if ui is not None:
                svd_s = self.user_means[ui] + np.dot(self.svd_user_factors[ui], self.svd_item_factors.T)
                svd_s = np.clip(svd_s, 1, 5)
                scores += 0.3 * (svd_s - 1) / 4

        # Trending + popularity
        pop = self.movies_df["rating"].values / 10.0
        trend = self.movies_df["trending_score"].values / 10.0
        scores += 0.07 * pop + 0.03 * trend

        # Language preference
        if preferred_languages:
            pref = set(preferred_languages.split("|"))
            for i in range(nm):
                if self.movies_df.iloc[i]["language"] not in pref:
                    scores[i] *= 0.5

        # Exclude rated
        for mid in rated_ids:
            idx = self.movie_id_to_idx.get(mid)
            if idx is not None: scores[idx] = -1

        top = np.argsort(scores)[::-1][:n]
        return [{**self.movies_df.iloc[i].to_dict(), "ai_score": round(float(scores[i]), 4)}
                for i in top if scores[i] >= 0]

    def get_similar_movies(self, movie_id, n=8):
        idx = self.movie_id_to_idx.get(movie_id)
        if idx is None: return []
        sims = self.item_similarity[idx]
        top = np.argsort(sims)[::-1][:n]
        return [{**self.movies_df.iloc[i].to_dict(), "similarity": round(float(sims[i]), 4)} for i in top]

    def get_trending(self, language=None, n=12):
        df = self.movies_df.copy()
        if language: df = df[df["language"] == language]
        return df.nlargest(n, "rating").to_dict(orient="records")

    def save(self, path="models/recommender.pkl"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path="models/recommender.pkl"):
        return joblib.load(path) if os.path.exists(path) else None


_rec = None

def get_recommender():
    global _rec
    if _rec is None:
        _rec = CineAIRecommender.load("models/recommender.pkl")
        if _rec is None:
            _rec = CineAIRecommender().build_from_db()
            _rec.save("models/recommender.pkl")
    return _rec

def rebuild_recommender():
    global _rec
    _rec = CineAIRecommender().build_from_db()
    _rec.save("models/recommender.pkl")
    return _rec

if __name__ == "__main__":
    from database import init_db
    init_db()
    r = CineAIRecommender().build_from_db()
    r.save()
    print("Done.")
