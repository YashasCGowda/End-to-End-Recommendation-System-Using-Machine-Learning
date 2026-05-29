"""
app.py - CineAI Pro
End-to-End Movie Recommendation + Theater & Mall Booking System
"""

import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from flask import Flask, jsonify, request, render_template, redirect, url_for, make_response
from datetime import datetime

import database as db
from recommender import get_recommender, rebuild_recommender

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))

# ── Helpers ───────────────────────────────────────────────────────
def get_current_user():
    token = request.cookies.get("token") or request.headers.get("X-Auth-Token", "")
    if not token:
        return None
    return db.get_user_by_token(token)

def require_auth():
    user = get_current_user()
    if not user:
        return None, (jsonify({"error": "Unauthorized. Please login."}), 401)
    return user, None

def require_admin():
    user = get_current_user()
    if not user or user["role"] != "admin":
        return None, (jsonify({"error": "Admin access required."}), 403)
    return user, None

# ── Page Routes ───────────────────────────────────────────────────
@app.route("/")
def index():
    user = get_current_user()
    if user:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login_page"))

@app.route("/login")
def login_page():
    if get_current_user():
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/register")
def register_page():
    if get_current_user():
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("dashboard.html", user=user)

@app.route("/movies")
def movies_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("movies.html", user=user)

@app.route("/movie/<int:movie_id>")
def movie_detail_page(movie_id):
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    movie = db.get_movie(movie_id)
    if not movie:
        return redirect(url_for("movies_page"))
    return render_template("movie_detail.html", user=user, movie=movie)

@app.route("/book/<int:showtime_id>")
def booking_page(showtime_id):
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("booking.html", user=user, showtime_id=showtime_id)

@app.route("/bookings")
def bookings_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("bookings.html", user=user)

@app.route("/malls")
def malls_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("malls.html", user=user)

@app.route("/profile")
def profile_page():
    user = get_current_user()
    if not user:
        return redirect(url_for("login_page"))
    return render_template("profile.html", user=user)

@app.route("/admin")
def admin_page():
    user = get_current_user()
    if not user or user["role"] != "admin":
        return redirect(url_for("dashboard"))
    return render_template("admin.html", user=user)

# ── Auth API ──────────────────────────────────────────────────────
@app.route("/api/auth/register", methods=["POST"])
def api_register():
    d = request.json or {}
    for f in ["username", "email", "password"]:
        if not d.get(f):
            return jsonify({"error": f"{f} is required"}), 400
    if len(d["password"]) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    try:
        uid = db.register_user(d["username"], d["email"], d["password"],
                               d.get("full_name",""), d.get("phone",""),
                               d.get("preferred_languages","English"))
        return jsonify({"success": True, "user_id": uid, "message": "Account created!"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 409

@app.route("/api/auth/login", methods=["POST"])
def api_login():
    d = request.json or {}
    if not d.get("username") or not d.get("password"):
        return jsonify({"error": "Username and password required"}), 400
    try:
        token, user = db.login_user(d["username"], d["password"])
        safe_user = {k: v for k, v in user.items() if k not in ("password_hash","salt")}
        resp = make_response(jsonify({"success": True, "token": token, "user": safe_user}))
        resp.set_cookie("token", token, httponly=True, max_age=7*86400)
        return resp
    except ValueError as e:
        return jsonify({"error": str(e)}), 401

@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    token = request.cookies.get("token","")
    if token:
        db.logout_user(token)
    resp = make_response(jsonify({"success": True}))
    resp.delete_cookie("token")
    return resp

@app.route("/api/auth/me")
def api_me():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    safe = {k: v for k, v in user.items() if k not in ("password_hash","salt")}
    return jsonify(safe)

@app.route("/api/auth/update_profile", methods=["POST"])
def api_update_profile():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    db.update_user_profile(user["id"], d.get("full_name",""), d.get("phone",""),
                           d.get("preferred_languages","English"), d.get("preferred_genres",""))
    return jsonify({"success": True})

@app.route("/api/auth/change_password", methods=["POST"])
def api_change_password():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    try:
        db.change_password(user["id"], d.get("old_password",""), d.get("new_password",""))
        return jsonify({"success": True})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

# ── Movies API ────────────────────────────────────────────────────
@app.route("/api/movies")
def api_movies():
    lang     = request.args.get("language","")
    genre    = request.args.get("genre","")
    search   = request.args.get("search","")
    limit    = int(request.args.get("limit", 24))
    offset   = int(request.args.get("offset", 0))
    movies = db.get_movies(language=lang or None, genre=genre or None,
                           search=search or None, limit=limit, offset=offset)
    return jsonify({"movies": movies, "count": len(movies)})

@app.route("/api/movies/<int:movie_id>")
def api_movie(movie_id):
    m = db.get_movie(movie_id)
    if not m:
        return jsonify({"error": "Not found"}), 404
    return jsonify(m)

@app.route("/api/movies/<int:movie_id>/showtimes")
def api_showtimes(movie_id):
    city = request.args.get("city","")
    date = request.args.get("date","")
    shows = db.get_showtimes(movie_id, city=city or None, date=date or None)
    return jsonify({"showtimes": shows})

@app.route("/api/movies/<int:movie_id>/similar")
def api_similar(movie_id):
    rec = get_recommender()
    similar = rec.get_similar_movies(movie_id, n=8)
    return jsonify({"similar": similar})

@app.route("/api/languages")
def api_languages():
    conn = db.get_db()
    rows = conn.execute("SELECT language, COUNT(*) as count FROM movies GROUP BY language ORDER BY count DESC").fetchall()
    conn.close()
    return jsonify({"languages": [dict(r) for r in rows]})

@app.route("/api/genres")
def api_genres():
    from collections import Counter
    movies = db.get_movies(limit=500)
    all_g = []
    for m in movies:
        all_g.extend((m.get("genres") or "").split("|"))
    counts = Counter(all_g).most_common(20)
    return jsonify({"genres": [{"genre": g, "count": c} for g, c in counts]})

# ── Recommendation API ────────────────────────────────────────────
@app.route("/api/recommend")
def api_recommend():
    user, err = require_auth()
    if err: return err
    n = int(request.args.get("n", 12))
    lang_filter = request.args.get("language","")
    rec = get_recommender()
    pref_langs = lang_filter if lang_filter else user.get("preferred_languages","")
    recs = rec.recommend_for_user(user["id"], preferred_languages=pref_langs or None, n=n)
    return jsonify({"recommendations": recs})

@app.route("/api/trending")
def api_trending():
    lang = request.args.get("language","")
    rec = get_recommender()
    movies = rec.get_trending(language=lang or None, n=12)
    return jsonify({"movies": movies})

# ── Booking API ───────────────────────────────────────────────────
@app.route("/api/showtime/<int:showtime_id>")
def api_showtime(showtime_id):
    conn = db.get_db()
    row = conn.execute("""SELECT s.*, v.name as venue_name, v.city, v.address, v.amenities,
                          sc.screen_type, sc.name as screen_name, sc.total_rows, sc.seats_per_row,
                          m.title as movie_title, m.poster_emoji, m.duration_min, m.language, m.genres
                          FROM showtimes s
                          JOIN venues v ON s.venue_id=v.id
                          JOIN screens sc ON s.screen_id=sc.id
                          JOIN movies m ON s.movie_id=m.id
                          WHERE s.id=?""", (showtime_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Showtime not found"}), 404
    return jsonify(dict(row))

@app.route("/api/showtime/<int:showtime_id>/seats")
def api_seats(showtime_id):
    booked = db.get_booked_seats(showtime_id)
    return jsonify({"booked_seats": booked})

@app.route("/api/booking", methods=["POST"])
def api_book():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    required = ["showtime_id","seats","total_amount"]
    for f in required:
        if f not in d:
            return jsonify({"error": f"{f} is required"}), 400
    seats = d["seats"]
    if not seats:
        return jsonify({"error": "No seats selected"}), 400
    try:
        ref = db.create_booking(
            user["id"], int(d["showtime_id"]), seats,
            len(seats), float(d["total_amount"]),
            d.get("payment_method","wallet"),
            d.get("snacks","")
        )
        return jsonify({"success": True, "booking_ref": ref,
                        "message": f"Booking confirmed! Ref: {ref}"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/bookings")
def api_my_bookings():
    user, err = require_auth()
    if err: return err
    bookings = db.get_user_bookings(user["id"])
    return jsonify({"bookings": bookings})

@app.route("/api/booking/<booking_ref>/cancel", methods=["POST"])
def api_cancel_booking(booking_ref):
    user, err = require_auth()
    if err: return err
    try:
        refund = db.cancel_booking(booking_ref, user["id"])
        return jsonify({"success": True, "refund": refund,
                        "message": f"Booking cancelled. ₹{refund:.0f} refunded to wallet."})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

# ── Mall API ──────────────────────────────────────────────────────
@app.route("/api/venues")
def api_venues():
    city  = request.args.get("city","")
    vtype = request.args.get("type","")
    venues = db.get_venues(city=city or None, vtype=vtype or None)
    return jsonify({"venues": venues})

@app.route("/api/mall/book", methods=["POST"])
def api_mall_book():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    required = ["venue_id","experience_type","date_time","num_persons","total_amount"]
    for f in required:
        if f not in d:
            return jsonify({"error": f"{f} is required"}), 400
    try:
        ref = db.create_mall_booking(
            user["id"], int(d["venue_id"]), d["experience_type"],
            d["date_time"], int(d["num_persons"]), float(d["total_amount"]),
            d.get("notes","")
        )
        return jsonify({"success": True, "booking_ref": ref,
                        "message": f"Mall experience booked! Ref: {ref}"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/mall/bookings")
def api_mall_bookings():
    user, err = require_auth()
    if err: return err
    bookings = db.get_user_mall_bookings(user["id"])
    return jsonify({"bookings": bookings})

# ── Ratings API ───────────────────────────────────────────────────
@app.route("/api/rate", methods=["POST"])
def api_rate():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    if not d.get("movie_id") or not d.get("rating"):
        return jsonify({"error": "movie_id and rating required"}), 400
    rating = float(d["rating"])
    if not 1 <= rating <= 5:
        return jsonify({"error": "Rating must be 1-5"}), 400
    db.save_rating(user["id"], int(d["movie_id"]), rating, d.get("review",""))
    # Rebuild recommender after new rating
    try:
        rebuild_recommender()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Rating saved! Recommendations updated."})

@app.route("/api/my_ratings")
def api_my_ratings():
    user, err = require_auth()
    if err: return err
    return jsonify({"ratings": db.get_user_ratings(user["id"])})

# ── Wallet API ────────────────────────────────────────────────────
@app.route("/api/wallet")
def api_wallet():
    user, err = require_auth()
    if err: return err
    balance = db.get_wallet_balance(user["id"])
    return jsonify({"balance": balance})

@app.route("/api/wallet/add", methods=["POST"])
def api_wallet_add():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    amount = float(d.get("amount", 0))
    if amount <= 0 or amount > 10000:
        return jsonify({"error": "Amount must be between 1 and 10000"}), 400
    db.add_wallet_money(user["id"], amount)
    new_bal = db.get_wallet_balance(user["id"])
    return jsonify({"success": True, "balance": new_bal,
                    "message": f"₹{amount:.0f} added to wallet!"})

# ── Admin API ─────────────────────────────────────────────────────
@app.route("/api/admin/stats")
def api_admin_stats():
    user, err = require_admin()
    if err: return err
    return jsonify(db.get_booking_stats())

@app.route("/api/admin/users")
def api_admin_users():
    user, err = require_admin()
    if err: return err
    return jsonify({"users": db.get_all_users()})

@app.route("/api/cities")
def api_cities():
    conn = db.get_db()
    rows = conn.execute("SELECT DISTINCT city FROM venues ORDER BY city").fetchall()
    conn.close()
    return jsonify({"cities": [r["city"] for r in rows]})

@app.route("/api/status")
def api_status():
    return jsonify({"status": "ok", "version": "CineAI Pro 4.0 — Now with Kannada!"})

# ── NEW: Watchlist ────────────────────────────────────────────────
@app.route("/api/watchlist", methods=["GET"])
def api_watchlist_get():
    user, err = require_auth()
    if err: return err
    return jsonify({"watchlist": db.get_watchlist(user["id"])})

@app.route("/api/watchlist/<int:movie_id>", methods=["POST"])
def api_watchlist_add(movie_id):
    user, err = require_auth()
    if err: return err
    added = db.add_to_watchlist(user["id"], movie_id)
    return jsonify({"success": True, "added": added,
                    "message": "Added to watchlist!" if added else "Already in watchlist"})

@app.route("/api/watchlist/<int:movie_id>", methods=["DELETE"])
def api_watchlist_remove(movie_id):
    user, err = require_auth()
    if err: return err
    db.remove_from_watchlist(user["id"], movie_id)
    return jsonify({"success": True, "message": "Removed from watchlist"})

@app.route("/api/watchlist/<int:movie_id>/check")
def api_watchlist_check(movie_id):
    user, err = require_auth()
    if err: return err
    return jsonify({"in_watchlist": db.is_in_watchlist(user["id"], movie_id)})

# ── NEW: Mood Recommendations ─────────────────────────────────────
@app.route("/api/mood/<mood>")
def api_mood(mood):
    user, err = require_auth()
    if err: return err
    lang = request.args.get("language", "")
    db.log_mood(user["id"], mood)
    movies = db.get_movies_by_mood(mood, user.get("preferred_languages",""))
    return jsonify({"mood": mood, "movies": movies})

# ── NEW: User Analytics ───────────────────────────────────────────
@app.route("/api/analytics")
def api_analytics():
    user, err = require_auth()
    if err: return err
    return jsonify(db.get_user_analytics(user["id"]))

# ── NEW: Notifications ────────────────────────────────────────────
@app.route("/api/notifications")
def api_notifications():
    user, err = require_auth()
    if err: return err
    return jsonify({
        "notifications": db.get_notifications(user["id"]),
        "unread_count": db.unread_count(user["id"])
    })

@app.route("/api/notifications/read", methods=["POST"])
def api_notifications_read():
    user, err = require_auth()
    if err: return err
    db.mark_read(user["id"])
    return jsonify({"success": True})

# ── NEW: Loyalty ──────────────────────────────────────────────────
@app.route("/api/loyalty")
def api_loyalty():
    user, err = require_auth()
    if err: return err
    return jsonify(db.get_loyalty_info(user["id"]))

@app.route("/api/loyalty/redeem", methods=["POST"])
def api_loyalty_redeem():
    user, err = require_auth()
    if err: return err
    d = request.json or {}
    try:
        cash = db.redeem_points(user["id"], int(d.get("points", 0)))
        return jsonify({"success": True, "cash": cash, "message": f"₹{cash} added to wallet! 💰"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/notifications/unread")
def api_notif_unread():
    user, err = require_auth()
    if err: return err
    return jsonify({"count": db.unread_count(user["id"])})

@app.route("/api/occupancy")
def api_occupancy():
    user, err = require_admin()
    if err: return err
    return jsonify({"occupancy": db.get_occupancy_stats()})


# ── NEW: Kannada Movies Spotlight ────────────────────────────────
@app.route("/api/kannada")
def api_kannada():
    movies = db.get_movies(language="Kannada", limit=20)
    return jsonify({"movies": movies, "count": len(movies),
                    "spotlight": "🎬 Sandalwood Spotlight — Best of Kannada Cinema"})



if __name__ == "__main__":
    # Init DB
    db.init_db()
    # Build recommender
    os.makedirs("models", exist_ok=True)
    try:
        from recommender import CineAIRecommender
        rec = CineAIRecommender().build_from_db()
        rec.save("models/recommender.pkl")
        print("  Recommender ready.")
    except Exception as e:
        print(f"  Recommender warning: {e}")

    print("\n" + "="*55)
    print("  CineAI Pro v4.0 — Kannada + 5 MNC Features")
    print("="*55)
    print("  URL:   http://localhost:5000")
    print("  Admin: admin / Admin@123")
    print("  Demo:  alice / Demo@123")
    print("="*55 + "\n")
    app.run(debug=True, port=5000)
