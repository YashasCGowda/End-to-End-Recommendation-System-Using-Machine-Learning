# 🎬 CineAI Pro
## End-to-End Movie Recommendation System + Theater & Mall Booking

> **Resume Project:** "End-to-End Movie Recommendation System Using Machine Learning and Python"

---

## 🚀 What This Project Demonstrates

### For Your Resume
- **Machine Learning** — Hybrid recommendation engine (Collaborative Filtering + Content-Based + SVD Matrix Factorization)
- **Backend Engineering** — Flask REST API with 25+ endpoints
- **Database Design** — SQLite with 10 normalized tables (users, bookings, seats, showtimes, venues)
- **Authentication System** — SHA-256 hashed passwords, session tokens, role-based access
- **Full-Stack Development** — 6 HTML pages with responsive UI
- **Real-World Application** — Netflix/BookMyShow style system

### Companies Using Similar Systems
| Company | Use Case |
|---------|----------|
| 🎬 Netflix | Movie recommendations |
| 🛒 Amazon | Product recommendations |
| ▶️ YouTube | Video recommendations |
| 🎫 BookMyShow | Theater booking |
| 🏪 Swiggy/Zomato | Restaurant booking |

---

## 📁 Project Structure

```
cineai_pro/
├── app.py                    # Flask app — 25+ REST API endpoints
├── requirements.txt          # Dependencies
├── README.md
├── src/
│   ├── database.py           # SQLite DB — users, movies, venues, bookings
│   └── recommender.py        # ML Engine — Hybrid recommendation system
├── templates/
│   ├── login.html            # Login page with demo accounts panel
│   ├── register.html         # Registration with language chip selector
│   ├── dashboard.html        # Main SPA — Home/ForYou/Movies/Trending/Bookings/Profile/Admin
│   ├── movie_detail.html     # Movie page — showtimes, similar movies, rating
│   ├── booking.html          # Interactive seat picker + snacks + wallet payment
│   └── bookings.html         # My bookings — theater + mall history
├── data/                     # SQLite database created on first run
└── models/                   # Trained ML model saved here
```

---

## ⚙️ Setup & Run

### Step 1 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2 — Run the App
```bash
python app.py
```

### Step 3 — Open Browser
```
http://localhost:5000
```

That's it! The database and ML model are built automatically on first launch.

---

## 🔑 Demo Accounts

| Username | Password  | Role  | Languages          |
|----------|-----------|-------|--------------------|
| admin    | Admin@123 | Admin | English + Hindi    |
| alice    | Demo@123  | User  | Hollywood + Korean |
| bob      | Demo@123  | User  | Hindi + Tamil      |
| carol    | Demo@123  | User  | French + Japanese  |
| raj      | Demo@123  | User  | Hindi + Telugu     |

---

## 🤖 ML Architecture

### Hybrid Recommendation Engine

```
User Input (ratings, language preferences)
         │
         ▼
┌─────────────────────────────────────────┐
│         HYBRID ENGINE (weighted avg)    │
│                                         │
│  ┌──────────────┐  weight: 40%          │
│  │ Content-Based│ TF-IDF on genres,     │
│  │  Filtering   │ language, mood, tags  │
│  └──────────────┘                       │
│                                         │
│  ┌──────────────┐  weight: 30%          │
│  │  Item-Item   │ Cosine similarity     │
│  │     CF       │ on ratings matrix     │
│  └──────────────┘                       │
│                                         │
│  ┌──────────────┐  weight: 30%          │
│  │  SVD Matrix  │ Truncated SVD         │
│  │ Factorization│ latent factors        │
│  └──────────────┘                       │
│                                         │
│  + Language preference boost/penalty   │
│  + Popularity fallback (cold start)    │
└─────────────────────────────────────────┘
         │
         ▼
  Personalised Rankings
```

### Tech Stack
- **scikit-learn** — TF-IDF vectorizer, cosine similarity, MinMaxScaler
- **scipy** — Sparse SVD (svds) for matrix factorization
- **numpy/pandas** — Data processing
- **SQLite** — User ratings stored and used for retraining

---

## 🎟️ Booking System

### Theater Booking Flow
1. Browse movies → Click movie
2. Select city and showtime
3. Interactive seat picker (12 rows × 15 cols)
   - Premium seats (rows A–C)
   - Standard seats
   - Already-booked seats shown in grey
4. Add snacks (Popcorn, Nachos, Cold Drink, Combo)
5. Pay via Wallet — instant confirmation
6. Get booking reference (e.g., BK4A2F1C)

### Mall Experience Booking
- Browse mall venues by city (Mumbai, Bengaluru, Chennai, Pune)
- Book: Fine Dining / Food Court / Gaming / Events / VR
- Choose date, time, number of persons
- Estimated cost shown before booking

### Venues Available
| Venue | Type | City |
|-------|------|------|
| PVR — Phoenix Mall | Theater (IMAX/4DX) | Mumbai |
| INOX — Seawoods | Theater (LUXE) | Mumbai |
| Cinepolis — Viviana | Theater (RPX/4K) | Thane |
| PVR — Forum Nexus | Theater (IMAX) | Bengaluru |
| Phoenix MarketCity | Mall Experience | Mumbai |
| Nexus Shantiniketan | Mall Experience | Bengaluru |
| Express Avenue | Mall Experience | Chennai |
| Seasons Mall | Mall Experience | Pune |

---

## 🌍 Movie Languages

| Language | Movies | Examples |
|----------|--------|---------|
| 🇺🇸 English | 8 | Dark Knight, Inception, Oppenheimer |
| 🇮🇳 Hindi | 7 | RRR, 3 Idiots, Dangal, Andhadhun |
| 🇰🇷 Korean | 3 | Train to Busan, Oldboy, Parasite |
| Tamil | 3 | Vikram, Jai Bhim, 96 |
| Telugu | 3 | Baahubali 2, Pushpa, Arjun Reddy |
| 🇪🇸 Spanish | 2 | Money Heist, Pan's Labyrinth |
| 🇫🇷 French | 2 | Amélie, The Intouchables |
| 🇯🇵 Japanese | 2 | Spirited Away, Demon Slayer |

---

## 🔌 API Reference

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/auth/register | Register new user |
| POST | /api/auth/login | Login → returns session cookie |
| POST | /api/auth/logout | Logout |
| GET  | /api/auth/me | Get current user |
| POST | /api/auth/update_profile | Update profile + language prefs |
| POST | /api/auth/change_password | Change password |

### Movies & Recommendations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/movies | List movies (filter by language, genre, search) |
| GET | /api/movies/\<id\> | Get single movie |
| GET | /api/movies/\<id\>/showtimes | Showtimes by city/date |
| GET | /api/movies/\<id\>/similar | ML-based similar movies |
| GET | /api/recommend | Personalised AI recommendations |
| GET | /api/trending | Trending by popularity |

### Booking
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/showtime/\<id\> | Showtime details |
| GET | /api/showtime/\<id\>/seats | Booked seats for showtime |
| POST | /api/booking | Create booking (deducts wallet) |
| GET | /api/bookings | My theater bookings |
| POST | /api/booking/\<ref\>/cancel | Cancel + 85% refund |
| POST | /api/mall/book | Book mall experience |
| GET | /api/mall/bookings | My mall bookings |

### Wallet
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/wallet | Get balance |
| POST | /api/wallet/add | Add money |

### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/admin/stats | Platform stats |
| GET | /api/admin/users | All users with analytics |

---

## 💼 How to Present on Resume

```
Projects Section:
─────────────────────────────────────────────────────────────
End-to-End Movie Recommendation System | Python, Flask, ML
─────────────────────────────────────────────────────────────
• Built Netflix-style hybrid ML recommendation engine combining 
  Collaborative Filtering, Content-Based Filtering, and SVD Matrix 
  Factorization across 30 movies in 8 languages
• Designed full-stack booking system with interactive seat selection,
  wallet payments, and theatre/mall reservations (BookMyShow-style)
• Implemented secure authentication with SHA-256 hashing, session 
  management, and role-based admin access
• REST API with 25+ endpoints; SQLite database with 10 normalized tables
• Tech: Python, Flask, scikit-learn, scipy, numpy, pandas, SQLite, HTML/CSS/JS
─────────────────────────────────────────────────────────────
```
