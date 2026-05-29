"""
database.py — CineAI Pro v2
9 languages including Kannada, Watchlist, Loyalty Points,
Membership Tiers, Awards, Box Office, Notifications.
"""
import sqlite3, hashlib, secrets, os
from datetime import datetime, timedelta

DB_PATH = os.environ.get("DB_PATH", "data/cineai.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            role TEXT DEFAULT 'user',
            preferred_languages TEXT DEFAULT 'English',
            preferred_genres TEXT DEFAULT '',
            wallet_balance REAL DEFAULT 0.0,
            loyalty_points INTEGER DEFAULT 0,
            membership_tier TEXT DEFAULT 'Silver',
            created_at TEXT DEFAULT (datetime('now')),
            last_login TEXT,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            language TEXT DEFAULT 'English',
            genres TEXT DEFAULT '',
            director TEXT DEFAULT '',
            cast_members TEXT DEFAULT '',
            year INTEGER,
            duration_min INTEGER DEFAULT 120,
            rating REAL DEFAULT 7.0,
            poster_emoji TEXT DEFAULT '🎬',
            description TEXT DEFAULT '',
            streaming TEXT DEFAULT '',
            mood TEXT DEFAULT '',
            tags TEXT DEFAULT '',
            ticket_price REAL DEFAULT 250.0,
            is_now_playing INTEGER DEFAULT 1,
            age_rating TEXT DEFAULT 'UA',
            awards TEXT DEFAULT '',
            box_office TEXT DEFAULT '',
            trending_score REAL DEFAULT 0.0,
            release_date TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            added_at TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, movie_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(movie_id) REFERENCES movies(id)
        );
        CREATE TABLE IF NOT EXISTS venues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT DEFAULT 'theater',
            city TEXT DEFAULT 'Bengaluru',
            address TEXT DEFAULT '',
            amenities TEXT DEFAULT '',
            total_seats INTEGER DEFAULT 200,
            rating REAL DEFAULT 4.2
        );
        CREATE TABLE IF NOT EXISTS screens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venue_id INTEGER NOT NULL,
            name TEXT DEFAULT 'Screen 1',
            screen_type TEXT DEFAULT 'Standard',
            total_rows INTEGER DEFAULT 10,
            seats_per_row INTEGER DEFAULT 15,
            FOREIGN KEY(venue_id) REFERENCES venues(id)
        );
        CREATE TABLE IF NOT EXISTS showtimes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL,
            venue_id INTEGER NOT NULL,
            screen_id INTEGER NOT NULL,
            show_date TEXT NOT NULL,
            show_time TEXT NOT NULL,
            price REAL DEFAULT 250.0,
            available_seats INTEGER DEFAULT 150,
            total_seats INTEGER DEFAULT 150,
            FOREIGN KEY(movie_id) REFERENCES movies(id),
            FOREIGN KEY(venue_id) REFERENCES venues(id),
            FOREIGN KEY(screen_id) REFERENCES screens(id)
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_ref TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            showtime_id INTEGER NOT NULL,
            seats_booked TEXT NOT NULL,
            num_seats INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            payment_method TEXT DEFAULT 'wallet',
            payment_status TEXT DEFAULT 'confirmed',
            booking_status TEXT DEFAULT 'confirmed',
            snacks_order TEXT DEFAULT '',
            loyalty_earned INTEGER DEFAULT 0,
            booked_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(showtime_id) REFERENCES showtimes(id)
        );
        CREATE TABLE IF NOT EXISTS mall_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_ref TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            venue_id INTEGER NOT NULL,
            experience_type TEXT DEFAULT 'dining',
            date_time TEXT NOT NULL,
            num_persons INTEGER DEFAULT 2,
            total_amount REAL DEFAULT 0.0,
            status TEXT DEFAULT 'confirmed',
            notes TEXT DEFAULT '',
            booked_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(venue_id) REFERENCES venues(id)
        );
        CREATE TABLE IF NOT EXISTS movie_ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            rating REAL NOT NULL,
            review TEXT DEFAULT '',
            rated_at TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, movie_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(movie_id) REFERENCES movies(id)
        );
        CREATE TABLE IF NOT EXISTS seat_reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            showtime_id INTEGER NOT NULL,
            seat_label TEXT NOT NULL,
            user_id INTEGER,
            booking_id INTEGER,
            status TEXT DEFAULT 'available',
            UNIQUE(showtime_id, seat_label),
            FOREIGN KEY(showtime_id) REFERENCES showtimes(id)
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'info',
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()
    print("  DB schema ready.")
    _seed_data()

def _hash_pwd(p, s):
    return hashlib.sha256((s+p).encode()).hexdigest()

def _seed_data():
    conn = get_db()

    # Users
    users = [
        ("admin","admin@cineai.com","Admin@123","Admin User","9999900000","admin","English|Hindi|Kannada",5000.0,2000,"Platinum"),
        ("alice","alice@demo.com","Demo@123","Alice Johnson","9876543210","user","English|Korean",2000.0,500,"Gold"),
        ("bob","bob@demo.com","Demo@123","Bob Smith","9876543211","user","Hindi|Tamil|Kannada",1500.0,300,"Silver"),
        ("carol","carol@demo.com","Demo@123","Carol Davis","9876543212","user","French|Japanese",1000.0,100,"Silver"),
        ("raj","raj@demo.com","Demo@123","Raj Patel","9876543213","user","Hindi|Telugu|Kannada",800.0,200,"Gold"),
        ("priya","priya@demo.com","Demo@123","Priya Sharma","9876543214","user","Kannada|Tamil",1200.0,400,"Gold"),
    ]
    for u in users:
        try:
            salt = secrets.token_hex(16)
            conn.execute("""INSERT INTO users (username,email,password_hash,salt,full_name,phone,role,
                preferred_languages,wallet_balance,loyalty_points,membership_tier) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (u[0],u[1],_hash_pwd(u[2],salt),salt,u[3],u[4],u[5],u[6],u[7],u[8],u[9]))
        except: pass

    # Movies: (title,lang,genres,director,cast,year,dur,rating,emoji,desc,streaming,mood,tags,price,age,awards,box_office,trending,release)
    movies = [
        # ENGLISH
        ("The Dark Knight","English","Action|Crime|Drama","Christopher Nolan","Christian Bale, Heath Ledger",
         2008,152,9.0,"🦇","When the Joker emerges from chaos, Batman faces his greatest test of heroism and sacrifice.",
         "Netflix","Dark|Intense","superhero,crime,thriller",350,"A",
         "Oscar: Best Supporting Actor, Film Editing | BAFTA | Saturn Award","$1.0 Billion",9.8,"2008-07-18"),

        ("Inception","English","Sci-Fi|Thriller|Action","Christopher Nolan","Leonardo DiCaprio, Joseph Gordon-Levitt",
         2010,148,8.8,"🌀","A thief who steals corporate secrets through dream-sharing is given the task of planting an idea.",
         "Netflix","Mind-Bending|Intense","dreamscape,thriller,action",350,"UA",
         "Oscar: Best Cinematography, VFX, Sound | BAFTA","$836M",9.5,"2010-07-16"),

        ("Oppenheimer","English","Biography|Drama|History","Christopher Nolan","Cillian Murphy, Emily Blunt",
         2023,180,8.9,"💥","The triumphant yet tragic story of J. Robert Oppenheimer and the Manhattan Project.",
         "Hotstar","Intense|Thought-Provoking","history,war,drama",400,"A",
         "Oscar: Best Picture, Director, Actor, Score | 7 Academy Awards | Golden Globe","$952M",9.9,"2023-07-21"),

        ("Interstellar","English","Sci-Fi|Drama|Adventure","Christopher Nolan","Matthew McConaughey, Anne Hathaway",
         2014,169,8.6,"🚀","A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
         "Hotstar","Emotional|Thought-Provoking","space,family,sci-fi",300,"UA",
         "Oscar: Best Visual Effects | BAFTA | Saturn Award","$773M",9.2,"2014-11-07"),

        ("Avengers: Endgame","English","Action|Adventure|Sci-Fi","Russo Brothers","Robert Downey Jr, Chris Evans",
         2019,181,8.4,"⚡","The Avengers assemble one last time to reverse Thanos's actions and restore the universe.",
         "Disney+","Exciting|Emotional","superhero,action,marvel",350,"UA",
         "MTV Movie Awards: Best Movie | People's Choice | Saturn","$2.8 Billion",9.7,"2019-04-26"),

        ("Joker","English","Crime|Drama|Thriller","Todd Phillips","Joaquin Phoenix",
         2019,122,8.4,"🃏","Arthur Fleck, disregarded by society, descends into madness and becomes the Joker.",
         "Amazon Prime","Dark|Intense","crime,villain,drama",300,"A",
         "Oscar: Best Actor, Original Score | Venice Golden Lion | BAFTA","$1.07 Billion",9.0,"2019-10-04"),

        ("Top Gun: Maverick","English","Action|Drama","Joseph Kosinski","Tom Cruise, Miles Teller",
         2022,130,8.2,"✈️","After decades of service, Maverick faces the most dangerous mission of his career.",
         "Amazon Prime","Exciting|Feel-Good","action,jets,sequel",320,"UA",
         "Oscar: Best Sound | SAG | Critics Choice | Golden Globe nominee","$1.49 Billion",9.4,"2022-05-27"),

        ("Parasite","English","Drama|Thriller|Comedy","Bong Joon-ho","Song Kang-ho, Lee Sun-kyun",
         2019,132,8.5,"🏠","A poor family schemes to infiltrate a wealthy household, leading to shocking consequences.",
         "Netflix","Thought-Provoking|Dark","class,social,oscar",280,"A",
         "Oscar: Best Picture, Director, Screenplay | 4 Academy Awards | Palme d'Or Cannes","$258M",9.8,"2019-05-30"),

        # HINDI
        ("RRR","Hindi","Action|Drama|Adventure","S.S. Rajamouli","Ram Charan, Jr. NTR, Alia Bhatt",
         2022,187,8.0,"🔥","Two legendary Indian revolutionaries embark on a journey before they began fighting for the country.",
         "Netflix","Exciting|Inspiring","action,historical,ott-hit",300,"UA",
         "Oscar: Best Original Song 'Naatu Naatu' | Golden Globe | Critics Choice","Rs 1200 Cr",9.6,"2022-03-25"),

        ("3 Idiots","Hindi","Comedy|Drama|Romance","Rajkumar Hirani","Aamir Khan, R. Madhavan, Sharman Joshi",
         2009,170,8.4,"🎓","Two friends search for their long-lost companion who once taught them to live life freely.",
         "Netflix","Feel-Good|Funny|Inspiring","college,comedy,inspiring",250,"U",
         "Filmfare: Best Film, Director, Actor | 11 Filmfare Awards","Rs 460 Cr",9.2,"2009-12-25"),

        ("Dangal","Hindi","Biography|Drama|Sport","Nitesh Tiwari","Aamir Khan, Fatima Sana Shaikh",
         2016,161,8.4,"🤼","A former wrestler trains his daughters to become world-class wrestlers against all odds.",
         "Disney+","Inspiring|Emotional","sports,biopic,family",250,"U",
         "National Award: Best Film | Filmfare: Best Film, Actor | Screen Awards","Rs 2000 Cr",9.3,"2016-12-23"),

        ("Andhadhun","Hindi","Crime|Mystery|Thriller","Sriram Raghavan","Ayushmann Khurrana, Tabu",
         2018,139,8.3,"🎹","A blind pianist accidentally witnesses a murder and gets entangled in a deadly conspiracy.",
         "Netflix","Tense|Mind-Bending","thriller,crime,twist",250,"A",
         "National Award: Best Hindi Film, Actress | Filmfare | Screen Awards","Rs 456 Cr",9.1,"2018-10-05"),

        ("Tumbbad","Hindi","Fantasy|Horror|Drama","Rahi Anil Barve","Sohum Shah",
         2018,104,8.2,"🌧️","A mythological story about a deity cast into darkness and the greed of the men who worship it.",
         "Amazon Prime","Dark|Atmospheric","horror,mythology,atmospheric",220,"A",
         "National Award: Best Cinematography | Filmfare Critic Award","Rs 13 Cr",8.8,"2018-10-12"),

        ("Zindagi Na Milegi Dobara","Hindi","Adventure|Comedy|Drama","Zoya Akhtar","Hrithik Roshan, Farhan Akhtar, Abhay Deol",
         2011,155,8.2,"🏖️","Three best friends take a bachelor road trip across Spain that changes their lives forever.",
         "Netflix","Feel-Good|Inspiring","travel,friendship,comedy",250,"UA",
         "Filmfare: Best Film, Screenplay, Actor | IIFA Awards","Rs 153 Cr",8.9,"2011-07-15"),

        # KANNADA ★★★ NEW ★★★
        ("KGF: Chapter 1","Kannada","Action|Drama|Crime","Prashanth Neel","Yash, Ramya Krishna, Anant Nag",
         2018,156,8.2,"⛏️",
         "Rocky, an orphan from Mumbai's streets, rises through the murderous gold mines of Kolar in 1970s India, driven by his mother's last wish.",
         "Amazon Prime","Intense|Epic","action,gangster,blockbuster,yash",300,"A",
         "Filmfare South: Best Film, Director, Actor | 5 Karnataka State Awards | SIIMA","Rs 250 Cr",9.7,"2018-12-21"),

        ("KGF: Chapter 2","Kannada","Action|Drama|Crime","Prashanth Neel","Yash, Sanjay Dutt, Raveena Tandon",
         2022,168,8.4,"💎",
         "Rocky's rule over KGF becomes an iron noose around the necks of Adheera and Ramika Sen. The epic conclusion of the KGF saga.",
         "Amazon Prime","Intense|Epic","action,gangster,sequel,blockbuster",350,"A",
         "Filmfare South: Best Film, Director, Actor | All-India Record Box Office | SIIMA","Rs 1200 Cr",9.9,"2022-04-14"),

        ("Kantara","Kannada","Action|Drama|Mythology|Thriller","Rishab Shetty","Rishab Shetty, Sapthami Gowda, Kishore",
         2022,150,8.5,"🐗",
         "A clash between a forest officer and a local folk hero who protects his tribe's land and the mystic god Panjurli.",
         "Amazon Prime","Intense|Mythological|Unique","folklore,forest,spirit,cult-classic,original",300,"UA",
         "National Award: Best Stunt Choreography | Filmfare South: Best Director | Karnataka State Award | SIIMA","Rs 450 Cr",9.8,"2022-09-30"),

        ("Ulidavaru Kandanthe","Kannada","Crime|Drama|Thriller","Rakshit Shetty","Rakshit Shetty, Nirup Bhandari",
         2014,148,8.7,"🌊",
         "A Rashomon-style non-linear crime thriller — a murder at a coastal village told from five different perspectives.",
         "YouTube Free","Thought-Provoking|Unique","crime,non-linear,art-house,award-winning",200,"UA",
         "National Award: Best Kannada Film | 7 Karnataka State Awards | Filmfare South","Rs 15 Cr",8.5,"2014-08-29"),

        ("Kirik Party","Kannada","Comedy|Drama|Romance","Rishab Shetty","Rakshit Shetty, Rashmika Mandanna",
         2016,146,8.3,"🎉",
         "A fun college drama about friends standing up against ragging and fighting for dignity with laughter.",
         "Amazon Prime","Feel-Good|Funny","college,friendship,comedy,youth",250,"UA",
         "Filmfare South: Best Comedy Film | 3 Karnataka State Awards | SIIMA","Rs 50 Cr",8.7,"2016-11-04"),

        ("777 Charlie","Kannada","Drama|Adventure|Family","Kiranraj K","Rakshit Shetty, Charlie (dog)",
         2022,168,8.8,"🐕",
         "A lonely, emotionally withdrawn man's life is completely transformed when a stray dog named Charlie enters his world.",
         "Amazon Prime","Emotional|Heartwarming","dog,friendship,emotional,unique,family",250,"U",
         "Filmfare South: Best Film, Director | National Award Nominee | Critics Choice | SIIMA Best Film","Rs 65 Cr",9.5,"2022-06-10"),

        ("Mungaru Male","Kannada","Romance|Drama","Rajendra Singh Babu","Ganesh, Pooja Gandhi",
         2006,167,8.0,"🌧️",
         "A shy young man falls hopelessly in love with a girl already engaged to another — a timeless Kannada romance.",
         "YouTube Free","Romantic|Emotional","romance,rain,classic,evergreen",180,"U",
         "Karnataka State Award: Best Film, Best Actress | Record 365-day theatrical run","Rs 12 Cr",8.2,"2006-09-22"),

        ("Aa Dinagalu","Kannada","Drama|Crime|Biography","Yogaraj Bhat","Puneeth Rajkumar, Sudharani",
         2007,148,8.3,"📖",
         "A biographical crime drama loosely based on the life of Muthappa Rai, a controversial real-life underworld figure.",
         "YouTube Free","Intense|Dramatic","crime,biography,real-story,puneeth",200,"A",
         "Filmfare South: Best Actor Kannada | Karnataka State Award | SIIMA","Rs 8 Cr",8.0,"2007-04-13"),

        ("Tagaru","Kannada","Action|Crime|Thriller","Duniya Soori","Shiva Rajkumar, Bhavana Menon",
         2018,152,7.9,"🔫",
         "A ruthless, no-nonsense police officer takes on a merciless don in a brutal cat-and-mouse game of survival.",
         "Amazon Prime","Intense|Action","police,crime,action,rawvideo",280,"A",
         "Filmfare South: Best Actor Nominee | SIIMA Award | Karnataka Box Office Hit","Rs 65 Cr",8.3,"2018-03-30"),

        ("Lucia","Kannada","Drama|Fantasy|Thriller","Pawan Kumar","Sathish Ninasam, Anushree",
         2013,137,8.1,"💊",
         "A theatre usher escapes his dull life by popping a pill that lets him dream of a glamorous alternate existence.",
         "YouTube Free","Mind-Bending|Unique","dream,thriller,indie,crowdfunded,artsy",200,"UA",
         "National Award: Best Kannada Film | BAFTA Screened | India's 1st Crowdfunded Film","Rs 2 Cr",8.4,"2013-09-20"),

        # TAMIL
        ("Vikram","Tamil","Action|Thriller|Crime","Lokesh Kanagaraj","Kamal Haasan, Vijay Sethupathi, Fahadh Faasil",
         2022,175,8.4,"💣","A special agent investigates masked murders and uncovers a deadly narcotics syndicate.",
         "Disney+","Intense|Exciting","action,thriller,blockbuster",300,"A",
         "Filmfare South: Best Film, Actor | SIIMA Awards | Screen Awards","Rs 400 Cr",9.5,"2022-06-03"),

        ("Jai Bhim","Tamil","Drama|Crime|Biography","T.J. Gnanavel","Suriya",
         2021,164,8.8,"⚖️","A courageous lawyer fights against systemic injustice for a tribal family in 1990s India.",
         "Amazon Prime","Inspiring|Emotional","justice,legal,social,human-rights",250,"UA",
         "National Award: Best Actor | TIME Magazine 10 Best Movies 2021 | Critics Choice","Rs 40 Cr",9.4,"2021-11-02"),

        ("96","Tamil","Drama|Romance","C. Prem Kumar","Vijay Sethupathi, Trisha Krishnan",
         2018,158,8.5,"❤️","Two school sweethearts reunite after 22 years and reminisce about their innocent love.",
         "Netflix","Emotional|Romantic","romance,nostalgia,art-house,love",220,"U",
         "National Award: Best Music | Filmfare South | Screen Awards","Rs 25 Cr",9.0,"2018-10-04"),

        # TELUGU
        ("Baahubali 2: The Conclusion","Telugu","Action|Drama|Fantasy","S.S. Rajamouli","Prabhas, Anushka Shetty, Rana Daggubati",
         2017,167,8.2,"👑","The conclusion of the epic saga — why did Kattappa kill Baahubali? A story of war, love and betrayal.",
         "Netflix","Exciting|Epic","epic,action,historical,rajamouli",350,"UA",
         "National Award: Best VFX | Filmfare: Best Film, Director | India's highest-grossing film then","Rs 1800 Cr",9.6,"2017-04-28"),

        ("Pushpa: The Rise","Telugu","Action|Crime|Drama","Sukumar","Allu Arjun, Rashmika Mandanna",
         2021,179,7.6,"🌿","A labourer rises through the ranks of a red sandalwood smuggling syndicate in Seshachalam forests.",
         "Amazon Prime","Exciting|Intense","action,crime,blockbuster,allu-arjun",300,"A",
         "Filmfare South: Best Actor, Film | SIIMA | National Award: Best Actor nominee","Rs 365 Cr",9.3,"2021-12-17"),

        # KOREAN
        ("Train to Busan","Korean","Action|Horror|Drama","Yeon Sang-ho","Gong Yoo, Ma Dong-seok",
         2016,118,7.6,"🚂","A father and daughter must fight for survival as a zombie apocalypse breaks out on a speeding train.",
         "Netflix","Tense|Exciting","zombie,action,emotional",280,"UA",
         "Grand Bell Awards: Best Film | Sitges Best Film | Blue Dragon Award","Rs 180 Cr global",9.0,"2016-07-20"),

        # FRENCH
        ("The Intouchables","French","Biography|Comedy|Drama","Olivier Nakache","Francois Cluzet, Omar Sy",
         2011,112,8.5,"🤝","A paralysed aristocrat and his ex-convict caretaker form an unlikely, life-changing friendship.",
         "Netflix","Feel-Good|Inspiring|Funny","friendship,comedy,heartwarming",260,"UA",
         "Cesar Award: Best Actor | European Film Award | Japan Academy Award","$426M",9.1,"2011-11-02"),

        # JAPANESE
        ("Spirited Away","Japanese","Animation|Adventure|Fantasy","Hayao Miyazaki","Daveigh Chase",
         2001,125,8.6,"🌊","A girl becomes trapped in a mysterious supernatural world and must find courage to free herself.",
         "Netflix","Magical|Emotional|Family","anime,fantasy,miyazaki,studio-ghibli",280,"U",
         "Oscar: Best Animated Film | Berlin Golden Bear | Annie Award","$395M",9.5,"2001-07-20"),
    ]

    for m in movies:
        try:
            conn.execute("""INSERT INTO movies (title,language,genres,director,cast_members,year,duration_min,
                rating,poster_emoji,description,streaming,mood,tags,ticket_price,is_now_playing,
                age_rating,awards,box_office,trending_score,release_date)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?,?,?,?)""", m)
        except Exception as e:
            print(f"  Movie skip: {m[0]} — {e}")

    # Venues
    venues = [
        ("PVR INOX — Forum Mall","theater","Bengaluru","Koramangala, Bengaluru","IMAX|4DX|Dolby Atmos|Bar|Valet|Gold Class Lounge",300,4.6),
        ("PVR INOX — GT World Mall","theater","Bengaluru","Rajajinagar, Bengaluru","LUXE Recliners|Dolby|Food Court|Parking",250,4.3),
        ("Cinepolis — Nexus Shantiniketan","theater","Bengaluru","Whitefield, Bengaluru","RPX|4K|DBOX|Dolby|Cafe|Parking",220,4.4),
        ("PVR — Phoenix Palassio","theater","Bengaluru","Outer Ring Road, Bengaluru","IMAX|ScreenX|Gold Class|Bar|Valet",280,4.5),
        ("PVR — Phoenix Mall","theater","Mumbai","Lower Parel, Mumbai","IMAX|4DX|Dolby|Food Court|Parking",300,4.5),
        ("INOX — Seawoods Grand Central","theater","Mumbai","Navi Mumbai","LUXE|Recliners|Food Court|Valet",250,4.3),
        ("PVR — Seasons Mall","theater","Pune","Magarpatta, Pune","IMAX|4DX|Dolby|Food Court",260,4.3),
        ("SPI Cinemas — The Forum","theater","Chennai","Vadapalani, Chennai","Dolby|Recliners|Food Court",200,4.2),
        ("Nexus Shantiniketan — Dining Hub","mall","Bengaluru","Whitefield, Bengaluru","Fine Dining|Food Court|Bar|Events|Rooftop",400,4.7),
        ("Phoenix MarketCity Experience","mall","Mumbai","Whitefield, Mumbai","Food Court|Gaming|VR Zone|Kids Play",500,4.6),
        ("UB City — Bengaluru","mall","Bengaluru","Vittal Mallya Road, Bengaluru","Fine Dining|Luxury|Events|Rooftop Bar",350,4.8),
        ("Forum Nexus — Bengaluru","mall","Bengaluru","Koramangala, Bengaluru","Food Court|Gaming|IMAX|Events",450,4.5),
    ]
    for v in venues:
        try:
            conn.execute("INSERT INTO venues (name,type,city,address,amenities,total_seats,rating) VALUES (?,?,?,?,?,?,?)", v)
        except: pass

    for vid in range(1, 9):
        for sname, stype, rows, cols in [("Screen 1","IMAX",12,15),("Screen 2","Dolby Atmos",11,14),("Screen 3","Standard",10,13)]:
            try:
                conn.execute("INSERT INTO screens (venue_id,name,screen_type,total_rows,seats_per_row) VALUES (?,?,?,?,?)",
                             (vid, sname, stype, rows, cols))
            except: pass

    import random; random.seed(42)
    times = ["10:00 AM","1:00 PM","4:00 PM","7:00 PM","10:00 PM"]
    today = datetime.now()
    mids = [r[0] for r in conn.execute("SELECT id FROM movies LIMIT 30").fetchall()]
    vs = [(r[0],r[1]) for r in conn.execute("SELECT s.id,s.venue_id FROM screens s").fetchall()]
    for day in range(7):
        date = (today + timedelta(days=day)).strftime("%Y-%m-%d")
        for mid in mids:
            picks = random.sample(vs, min(5, len(vs)))
            for scr_id, ven_id in picks:
                price = conn.execute("SELECT ticket_price FROM movies WHERE id=?", (mid,)).fetchone()[0]
                try:
                    conn.execute("INSERT INTO showtimes (movie_id,venue_id,screen_id,show_date,show_time,price,available_seats,total_seats) VALUES (?,?,?,?,?,?,?,?)",
                                 (mid, ven_id, scr_id, date, random.choice(times), price, random.randint(80,150), 150))
                except: pass

    conn.commit(); conn.close()
    movie_count = conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] if False else 0
    print("  Seed complete — movies (incl. 8 Kannada), venues, showtimes inserted.")


# ── Auth ──────────────────────────────────────────────────────────
def register_user(username, email, password, full_name="", phone="", preferred_languages="English"):
    conn = get_db()
    try:
        salt = secrets.token_hex(16)
        conn.execute("""INSERT INTO users (username,email,password_hash,salt,full_name,phone,
            preferred_languages,wallet_balance,loyalty_points,membership_tier)
            VALUES (?,?,?,?,?,?,?,1000,0,'Silver')""",
            (username.lower(), email.lower(), _hash_pwd(password,salt), salt, full_name, phone, preferred_languages))
        conn.commit()
        return conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    except sqlite3.IntegrityError:
        raise ValueError("Username or email already exists.")
    finally:
        conn.close()

def login_user(username_or_email, password):
    conn = get_db()
    try:
        u = conn.execute("SELECT * FROM users WHERE (username=? OR email=?) AND is_active=1",
                         (username_or_email.lower(), username_or_email.lower())).fetchone()
        if not u: raise ValueError("Invalid credentials.")
        if _hash_pwd(password, u["salt"]) != u["password_hash"]: raise ValueError("Invalid credentials.")
        token = secrets.token_hex(32)
        conn.execute("INSERT INTO sessions (token,user_id,expires_at) VALUES (?,?,datetime('now','+7 day'))", (token, u["id"]))
        conn.execute("UPDATE users SET last_login=datetime('now') WHERE id=?", (u["id"],))
        conn.commit()
        return token, dict(u)
    finally:
        conn.close()

def get_user_by_token(token):
    conn = get_db()
    try:
        s = conn.execute("SELECT * FROM sessions WHERE token=? AND expires_at>datetime('now')", (token,)).fetchone()
        if not s: return None
        u = conn.execute("SELECT * FROM users WHERE id=? AND is_active=1", (s["user_id"],)).fetchone()
        return dict(u) if u else None
    finally:
        conn.close()

def logout_user(token):
    conn = get_db(); conn.execute("DELETE FROM sessions WHERE token=?", (token,)); conn.commit(); conn.close()

def update_user_profile(user_id, full_name, phone, preferred_languages, preferred_genres=""):
    conn = get_db()
    conn.execute("UPDATE users SET full_name=?,phone=?,preferred_languages=?,preferred_genres=? WHERE id=?",
                 (full_name,phone,preferred_languages,preferred_genres,user_id))
    conn.commit(); conn.close()

def change_password(user_id, old_pwd, new_pwd):
    conn = get_db()
    try:
        u = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if _hash_pwd(old_pwd, u["salt"]) != u["password_hash"]: raise ValueError("Incorrect current password.")
        salt = secrets.token_hex(16)
        conn.execute("UPDATE users SET password_hash=?,salt=? WHERE id=?", (_hash_pwd(new_pwd,salt),salt,user_id))
        conn.commit()
    finally:
        conn.close()

# ── Movies ────────────────────────────────────────────────────────
def get_movies(language=None, genre=None, search=None, now_playing=True, limit=60, offset=0, sort_by="rating"):
    conn = get_db()
    q = "SELECT * FROM movies WHERE 1=1"
    params = []
    if now_playing: q += " AND is_now_playing=1"
    if language: q += " AND language=?"; params.append(language)
    if genre: q += " AND genres LIKE ?"; params.append(f"%{genre}%")
    if search: q += " AND (title LIKE ? OR tags LIKE ? OR director LIKE ? OR cast_members LIKE ?)"; params.extend([f"%{search}%"]*4)
    order = {"rating":"rating DESC","trending":"trending_score DESC","year":"year DESC","price":"ticket_price ASC"}.get(sort_by,"rating DESC")
    q += f" ORDER BY {order} LIMIT {limit} OFFSET {offset}"
    rows = conn.execute(q, params).fetchall(); conn.close()
    return [dict(r) for r in rows]

def get_movie(movie_id):
    conn = get_db()
    r = conn.execute("SELECT * FROM movies WHERE id=?", (movie_id,)).fetchone()
    conn.close()
    return dict(r) if r else None

def get_showtimes(movie_id, city=None, date=None):
    conn = get_db()
    today = datetime.now().strftime("%Y-%m-%d")
    q = """SELECT s.*, v.name as venue_name, v.city, v.amenities, v.address, v.rating as venue_rating,
           sc.screen_type, sc.name as screen_name, sc.total_rows, sc.seats_per_row,
           m.title as movie_title, m.duration_min, m.poster_emoji, m.language, m.age_rating
           FROM showtimes s JOIN venues v ON s.venue_id=v.id JOIN screens sc ON s.screen_id=sc.id JOIN movies m ON s.movie_id=m.id
           WHERE s.movie_id=? AND s.show_date>=? AND v.type='theater'"""
    params = [movie_id, today]
    if city: q += " AND v.city=?"; params.append(city)
    if date: q += " AND s.show_date=?"; params.append(date)
    q += " ORDER BY s.show_date, s.show_time"
    rows = conn.execute(q, params).fetchall(); conn.close()
    return [dict(r) for r in rows]

def get_venues(city=None, vtype=None):
    conn = get_db()
    q = "SELECT * FROM venues WHERE 1=1"; params = []
    if city: q += " AND city=?"; params.append(city)
    if vtype: q += " AND type=?"; params.append(vtype)
    rows = conn.execute(q, params).fetchall(); conn.close()
    return [dict(r) for r in rows]

# ── Watchlist ─────────────────────────────────────────────────────
def toggle_watchlist(user_id, movie_id):
    conn = get_db()
    try:
        existing = conn.execute("SELECT id FROM watchlist WHERE user_id=? AND movie_id=?", (user_id, movie_id)).fetchone()
        if existing:
            conn.execute("DELETE FROM watchlist WHERE user_id=? AND movie_id=?", (user_id, movie_id))
            conn.commit(); return "removed"
        conn.execute("INSERT INTO watchlist (user_id,movie_id) VALUES (?,?)", (user_id, movie_id))
        conn.commit(); return "added"
    finally:
        conn.close()

def get_watchlist(user_id):
    conn = get_db()
    rows = conn.execute("""SELECT m.*, w.added_at FROM watchlist w JOIN movies m ON w.movie_id=m.id
                           WHERE w.user_id=? ORDER BY w.added_at DESC""", (user_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def is_in_watchlist(user_id, movie_id):
    conn = get_db()
    r = conn.execute("SELECT id FROM watchlist WHERE user_id=? AND movie_id=?", (user_id, movie_id)).fetchone()
    conn.close(); return r is not None

# ── Bookings ──────────────────────────────────────────────────────
def create_booking(user_id, showtime_id, seats, num_seats, total_amount, payment_method="wallet", snacks=""):
    conn = get_db()
    try:
        st = conn.execute("SELECT * FROM showtimes WHERE id=?", (showtime_id,)).fetchone()
        if not st or st["available_seats"] < num_seats: raise ValueError("Not enough seats available.")
        if payment_method == "wallet":
            u = conn.execute("SELECT wallet_balance FROM users WHERE id=?", (user_id,)).fetchone()
            if u["wallet_balance"] < total_amount:
                raise ValueError(f"Insufficient wallet balance. Available: Rs{u['wallet_balance']:.0f}")
            conn.execute("UPDATE users SET wallet_balance=wallet_balance-? WHERE id=?", (total_amount, user_id))
        ref = "BK" + secrets.token_hex(4).upper()
        loyalty = int(total_amount * 0.1)
        conn.execute("""INSERT INTO bookings (booking_ref,user_id,showtime_id,seats_booked,num_seats,
            total_amount,payment_method,snacks_order,loyalty_earned) VALUES (?,?,?,?,?,?,?,?,?)""",
            (ref, user_id, showtime_id, ",".join(seats), num_seats, total_amount, payment_method, snacks, loyalty))
        conn.execute("UPDATE showtimes SET available_seats=available_seats-? WHERE id=?", (num_seats, showtime_id))
        conn.execute("UPDATE users SET loyalty_points=loyalty_points+? WHERE id=?", (loyalty, user_id))
        pts = conn.execute("SELECT loyalty_points FROM users WHERE id=?", (user_id,)).fetchone()[0]
        tier = "Platinum" if pts>=2000 else "Gold" if pts>=500 else "Silver"
        conn.execute("UPDATE users SET membership_tier=? WHERE id=?", (tier, user_id))
        bid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        for seat in seats:
            try:
                conn.execute("INSERT INTO seat_reservations (showtime_id,seat_label,user_id,booking_id,status) VALUES (?,?,?,?,'booked')",
                             (showtime_id, seat, user_id, bid))
            except:
                conn.execute("UPDATE seat_reservations SET status='booked',user_id=?,booking_id=? WHERE showtime_id=? AND seat_label=?",
                             (user_id, bid, showtime_id, seat))
        conn.execute("INSERT INTO notifications (user_id,message,type) VALUES (?,?,?)",
                     (user_id, f"Booking confirmed! Ref: {ref} | +{loyalty} Loyalty Points earned!", "success"))
        conn.commit(); return ref, loyalty
    finally:
        conn.close()

def get_booked_seats(showtime_id):
    conn = get_db()
    rows = conn.execute("SELECT seat_label FROM seat_reservations WHERE showtime_id=? AND status='booked'", (showtime_id,)).fetchall()
    conn.close(); return [r["seat_label"] for r in rows]

def get_user_bookings(user_id):
    conn = get_db()
    rows = conn.execute("""SELECT b.*, s.show_date, s.show_time, s.price, v.name as venue_name, v.city, v.address,
                           sc.screen_type, m.title as movie_title, m.poster_emoji, m.duration_min, m.language
                           FROM bookings b JOIN showtimes s ON b.showtime_id=s.id JOIN venues v ON s.venue_id=v.id
                           JOIN screens sc ON s.screen_id=sc.id JOIN movies m ON s.movie_id=m.id
                           WHERE b.user_id=? ORDER BY b.booked_at DESC""", (user_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def cancel_booking(booking_ref, user_id):
    conn = get_db()
    try:
        b = conn.execute("SELECT * FROM bookings WHERE booking_ref=? AND user_id=?", (booking_ref, user_id)).fetchone()
        if not b: raise ValueError("Booking not found.")
        if b["booking_status"] == "cancelled": raise ValueError("Already cancelled.")
        refund = b["total_amount"] * 0.85
        conn.execute("UPDATE bookings SET booking_status='cancelled' WHERE booking_ref=?", (booking_ref,))
        conn.execute("UPDATE users SET wallet_balance=wallet_balance+? WHERE id=?", (refund, user_id))
        conn.execute("UPDATE users SET loyalty_points=MAX(0,loyalty_points-?) WHERE id=?", (b["loyalty_earned"], user_id))
        conn.execute("UPDATE showtimes SET available_seats=available_seats+? WHERE id=?", (b["num_seats"], b["showtime_id"]))
        conn.execute("UPDATE seat_reservations SET status='available' WHERE booking_id=?", (b["id"],))
        conn.execute("INSERT INTO notifications (user_id,message,type) VALUES (?,?,?)",
                     (user_id, f"Booking {booking_ref} cancelled. Rs{refund:.0f} refunded to wallet.", "info"))
        conn.commit(); return round(refund, 2)
    finally:
        conn.close()

def create_mall_booking(user_id, venue_id, experience_type, date_time, num_persons, total_amount, notes=""):
    conn = get_db()
    try:
        u = conn.execute("SELECT wallet_balance FROM users WHERE id=?", (user_id,)).fetchone()
        if u["wallet_balance"] < total_amount:
            raise ValueError(f"Insufficient wallet balance. Available: Rs{u['wallet_balance']:.0f}")
        ref = "MB" + secrets.token_hex(4).upper()
        conn.execute("UPDATE users SET wallet_balance=wallet_balance-? WHERE id=?", (total_amount, user_id))
        conn.execute("""INSERT INTO mall_bookings (booking_ref,user_id,venue_id,experience_type,date_time,num_persons,total_amount,notes)
            VALUES (?,?,?,?,?,?,?,?)""", (ref, user_id, venue_id, experience_type, date_time, num_persons, total_amount, notes))
        conn.execute("INSERT INTO notifications (user_id,message,type) VALUES (?,?,?)",
                     (user_id, f"Mall experience booked! Ref: {ref}", "success"))
        conn.commit(); return ref
    finally:
        conn.close()

def get_user_mall_bookings(user_id):
    conn = get_db()
    rows = conn.execute("""SELECT mb.*, v.name as venue_name, v.city, v.address, v.amenities
                           FROM mall_bookings mb JOIN venues v ON mb.venue_id=v.id
                           WHERE mb.user_id=? ORDER BY mb.booked_at DESC""", (user_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def save_rating(user_id, movie_id, rating, review=""):
    conn = get_db()
    conn.execute("""INSERT INTO movie_ratings (user_id,movie_id,rating,review) VALUES (?,?,?,?)
        ON CONFLICT(user_id,movie_id) DO UPDATE SET rating=excluded.rating,review=excluded.review,rated_at=datetime('now')""",
        (user_id, movie_id, rating, review))
    conn.commit(); conn.close()

def get_user_ratings(user_id):
    conn = get_db()
    rows = conn.execute("""SELECT mr.*, m.title, m.poster_emoji, m.language, m.genres, m.year
                           FROM movie_ratings mr JOIN movies m ON mr.movie_id=m.id
                           WHERE mr.user_id=? ORDER BY mr.rated_at DESC""", (user_id,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_wallet_balance(user_id):
    conn = get_db()
    r = conn.execute("SELECT wallet_balance,loyalty_points,membership_tier FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close(); return dict(r) if r else {"wallet_balance":0,"loyalty_points":0,"membership_tier":"Silver"}

def add_wallet_money(user_id, amount):
    conn = get_db()
    conn.execute("UPDATE users SET wallet_balance=wallet_balance+? WHERE id=?", (amount, user_id))
    conn.execute("INSERT INTO notifications (user_id,message,type) VALUES (?,?,?)",
                 (user_id, f"Rs{amount:.0f} added to your CineAI wallet!", "success"))
    conn.commit(); conn.close()

def get_notifications(user_id, limit=10):
    conn = get_db()
    rows = conn.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
                        (user_id, limit)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def mark_notifications_read(user_id):
    conn = get_db()
    conn.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (user_id,))
    conn.commit(); conn.close()

def get_all_users():
    conn = get_db()
    rows = conn.execute("""SELECT u.id,u.username,u.email,u.full_name,u.role,u.wallet_balance,
                           u.loyalty_points,u.membership_tier,u.created_at,u.last_login,
                           COUNT(DISTINCT b.id) as total_bookings, COUNT(DISTINCT mr.id) as total_ratings
                           FROM users u LEFT JOIN bookings b ON u.id=b.user_id
                           LEFT JOIN movie_ratings mr ON u.id=mr.user_id
                           GROUP BY u.id ORDER BY u.id""").fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_booking_stats():
    conn = get_db()
    stats = {
        "total_bookings": conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "total_revenue":  conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM bookings WHERE booking_status='confirmed'").fetchone()[0],
        "total_users":    conn.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        "total_movies":   conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0],
        "total_venues":   conn.execute("SELECT COUNT(*) FROM venues").fetchone()[0],
        "total_ratings":  conn.execute("SELECT COUNT(*) FROM movie_ratings").fetchone()[0],
        "total_languages":conn.execute("SELECT COUNT(DISTINCT language) FROM movies").fetchone()[0],
        "kannada_movies": conn.execute("SELECT COUNT(*) FROM movies WHERE language='Kannada'").fetchone()[0],
        "loyalty_given":  conn.execute("SELECT COALESCE(SUM(loyalty_earned),0) FROM bookings").fetchone()[0],
    }
    conn.close(); return stats

if __name__ == "__main__":
    init_db(); print("Database ready.")
