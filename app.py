from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import os
import json
import csv
import io
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', os.urandom(24).hex())

DATABASE = "database.db"

# ── DB SETUP ──────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        password TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS results(
        id INTEGER PRIMARY KEY,
        username TEXT,
        wpm INTEGER,
        accuracy INTEGER,
        difficulty TEXT DEFAULT 'medium',
        time_mode INTEGER DEFAULT 60,
        test_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(username) REFERENCES users(username)
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS achievements(
        id INTEGER PRIMARY KEY,
        username TEXT,
        badge_id TEXT,
        earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(username, badge_id)
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS weak_keys(
        id INTEGER PRIMARY KEY,
        username TEXT,
        key_char TEXT,
        error_count INTEGER DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")

    conn.commit()

    # Migrate old databases
    cur.execute("PRAGMA table_info(results)")
    existing = [row[1] for row in cur.fetchall()]
    migrations = {
        'test_date':  "ALTER TABLE results ADD COLUMN test_date TIMESTAMP",
        'difficulty': "ALTER TABLE results ADD COLUMN difficulty TEXT DEFAULT 'medium'",
        'time_mode':  "ALTER TABLE results ADD COLUMN time_mode INTEGER DEFAULT 60",
    }
    for col, sql in migrations.items():
        if col not in existing:
            cur.execute(sql)
    conn.commit()

    # Seed test user
    cur.execute("SELECT * FROM users WHERE username=?", ("testuser",))
    if not cur.fetchone():
        cur.execute("INSERT INTO users(username, password) VALUES(?, ?)",
                    ("testuser", generate_password_hash("testpass123")))
        conn.commit()

    conn.close()

init_db()


# ── HELPERS ───────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ── BADGE DEFINITIONS ─────────────────────────────────────
BADGES = {
    'first_test':    {'name': 'First Keystroke', 'icon': '🎉', 'desc': 'Complete your first test'},
    'speed_30':      {'name': 'Beginner Typist',  'icon': '🐢', 'desc': 'Reach 30 WPM'},
    'speed_50':      {'name': 'Steady Fingers',   'icon': '✋', 'desc': 'Reach 50 WPM'},
    'speed_70':      {'name': 'Speed Demon',      'icon': '⚡', 'desc': 'Reach 70 WPM'},
    'speed_100':     {'name': 'Century Club',     'icon': '💯', 'desc': 'Reach 100 WPM'},
    'accuracy_100':  {'name': 'Perfectionist',    'icon': '🎯', 'desc': 'Get 100% accuracy'},
    'accuracy_95':   {'name': 'Sharp Shooter',    'icon': '🏹', 'desc': 'Get 95%+ accuracy'},
    'tests_10':      {'name': 'Dedicated',        'icon': '📚', 'desc': 'Complete 10 tests'},
    'tests_50':      {'name': 'Veteran',          'icon': '🏆', 'desc': 'Complete 50 tests'},
    'hard_mode':     {'name': 'Hard Boiled',      'icon': '🔥', 'desc': 'Complete a hard difficulty test'},
    'streak_3':      {'name': 'On a Roll',        'icon': '🎲', 'desc': 'Improve WPM 3 tests in a row'},
}

def check_and_award_badges(username, wpm, accuracy, difficulty):
    conn = get_db()
    earned = []

    # Fetch test count and previous WPMs
    count = conn.execute("SELECT COUNT(*) FROM results WHERE username=?", (username,)).fetchone()[0]
    recent_wpms = [r[0] for r in conn.execute(
        "SELECT wpm FROM results WHERE username=? ORDER BY test_date DESC LIMIT 4", (username,)
    ).fetchall()]

    already = {r[0] for r in conn.execute(
        "SELECT badge_id FROM achievements WHERE username=?", (username,)
    ).fetchall()}

    def award(badge_id):
        if badge_id not in already:
            conn.execute("INSERT OR IGNORE INTO achievements(username, badge_id) VALUES(?,?)",
                         (username, badge_id))
            earned.append(badge_id)

    if count == 1:          award('first_test')
    if wpm >= 30:           award('speed_30')
    if wpm >= 50:           award('speed_50')
    if wpm >= 70:           award('speed_70')
    if wpm >= 100:          award('speed_100')
    if accuracy == 100:     award('accuracy_100')
    if accuracy >= 95:      award('accuracy_95')
    if count >= 10:         award('tests_10')
    if count >= 50:         award('tests_50')
    if difficulty == 'hard':award('hard_mode')
    # Streak: last 3 tests (including this one) each better than previous
    if len(recent_wpms) >= 3:
        if recent_wpms[0] > recent_wpms[1] > recent_wpms[2]:
            award('streak_3')

    conn.commit()
    conn.close()
    return earned


# ── ROUTES ────────────────────────────────────────────────
@app.route('/')
def home():
    return redirect('/dashboard' if 'user' in session else '/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username', '').strip()
        p = request.form.get('password', '')
        if not u or not p:
            return render_template('login.html', error="Username and password required")
        conn = get_db()
        row = conn.execute("SELECT password FROM users WHERE username=?", (u,)).fetchone()
        conn.close()
        if row and check_password_hash(row['password'], p):
            session['user'] = u
            return redirect('/dashboard')
        return render_template('login.html', error="Invalid username or password")
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = request.form.get('username', '').strip()
        p = request.form.get('password', '')
        pc = request.form.get('password_confirm', '')
        if not u or not p:
            return render_template('register.html', error="All fields are required")
        if len(u) < 3:
            return render_template('register.html', error="Username must be at least 3 characters")
        if len(p) < 6:
            return render_template('register.html', error="Password must be at least 6 characters")
        if p != pc:
            return render_template('register.html', error="Passwords do not match")
        conn = get_db()
        if conn.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone():
            conn.close()
            return render_template('register.html', error="Username already exists")
        conn.execute("INSERT INTO users(username, password) VALUES(?, ?)",
                     (u, generate_password_hash(p)))
        conn.commit()
        conn.close()
        return render_template('register.html', success="Account created! Please login.")
    return render_template('register.html')


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    conn = get_db()
    u = session['user']
    test_count = conn.execute("SELECT COUNT(*) FROM results WHERE username=?", (u,)).fetchone()[0]
    stats = conn.execute("SELECT AVG(wpm), AVG(accuracy) FROM results WHERE username=?", (u,)).fetchone()
    best = conn.execute("SELECT MAX(wpm) FROM results WHERE username=?", (u,)).fetchone()[0] or 0
    # Badge count
    badge_count = conn.execute("SELECT COUNT(*) FROM achievements WHERE username=?", (u,)).fetchone()[0]
    conn.close()
    return render_template('dashboard.html',
                           username=u,
                           test_count=test_count,
                           avg_wpm=round(stats[0]) if stats[0] else 0,
                           avg_accuracy=round(stats[1]) if stats[1] else 0,
                           best_wpm=best,
                           badge_count=badge_count)


@app.route('/test')
def test():
    if 'user' not in session:
        return redirect('/login')
    return render_template('test.html')


@app.route('/save_result', methods=['POST'])
def save_result():
    if 'user' not in session:
        return redirect('/login')
    try:
        wpm        = int(request.form.get('wpm', 0))
        acc        = int(request.form.get('accuracy', 0))
        difficulty = request.form.get('difficulty', 'medium')
        time_mode  = int(request.form.get('time_mode', 60))
        weak_keys_json = request.form.get('weak_keys', '{}')

        conn = get_db()
        conn.execute(
            "INSERT INTO results(username, wpm, accuracy, difficulty, time_mode, test_date) "
            "VALUES(?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (session['user'], wpm, acc, difficulty, time_mode)
        )

        # Save weak keys
        try:
            weak_keys = json.loads(weak_keys_json)
            for char, count in weak_keys.items():
                existing = conn.execute(
                    "SELECT id, error_count FROM weak_keys WHERE username=? AND key_char=?",
                    (session['user'], char)
                ).fetchone()
                if existing:
                    conn.execute(
                        "UPDATE weak_keys SET error_count=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (existing['error_count'] + count, existing['id'])
                    )
                else:
                    conn.execute(
                        "INSERT INTO weak_keys(username, key_char, error_count) VALUES(?,?,?)",
                        (session['user'], char, count)
                    )
        except Exception:
            pass

        conn.commit()
        conn.close()

        # Check badges
        new_badges = check_and_award_badges(session['user'], wpm, acc, difficulty)
        session['new_badges'] = new_badges

        return redirect('/result')
    except Exception:
        return redirect('/test')


@app.route('/result')
def result():
    if 'user' not in session:
        return redirect('/login')
    u = session['user']
    conn = get_db()
    last = conn.execute(
        "SELECT wpm, accuracy, test_date, difficulty, time_mode FROM results "
        "WHERE username=? ORDER BY test_date DESC LIMIT 1", (u,)
    ).fetchone()
    all_r = conn.execute(
        "SELECT wpm, accuracy, difficulty, time_mode FROM results "
        "WHERE username=? ORDER BY test_date DESC", (u,)
    ).fetchall()
    conn.close()

    new_badges = session.pop('new_badges', [])
    new_badge_data = [{'id': b, **BADGES[b]} for b in new_badges if b in BADGES]

    return render_template('result.html', last_result=last, all_results=all_r,
                           new_badges=new_badge_data)


@app.route('/leaderboard')
def leaderboard():
    conn = get_db()
    top = conn.execute("""
        SELECT username, MAX(wpm) as best_wpm,
               ROUND(AVG(accuracy)) as avg_acc,
               COUNT(*) as tests
        FROM results
        GROUP BY username
        ORDER BY best_wpm DESC
        LIMIT 20
    """).fetchall()
    diff_tops = {}
    for d in ('easy', 'medium', 'hard'):
        diff_tops[d] = conn.execute("""
            SELECT username, MAX(wpm) as best_wpm
            FROM results WHERE difficulty=?
            GROUP BY username
            ORDER BY best_wpm DESC LIMIT 5
        """, (d,)).fetchall()
    conn.close()
    return render_template('leaderboard.html', top=top, diff_tops=diff_tops,
                           current_user=session.get('user'))


@app.route('/achievements')
def achievements():
    if 'user' not in session:
        return redirect('/login')
    u = session['user']
    conn = get_db()
    earned_rows = conn.execute(
        "SELECT badge_id, earned_at FROM achievements WHERE username=? ORDER BY earned_at DESC", (u,)
    ).fetchall()
    conn.close()
    earned_ids = {r['badge_id'] for r in earned_rows}
    earned_map = {r['badge_id']: r['earned_at'] for r in earned_rows}

    all_badges = []
    for bid, bdata in BADGES.items():
        all_badges.append({
            'id': bid,
            'earned': bid in earned_ids,
            'earned_at': earned_map.get(bid, ''),
            **bdata
        })
    return render_template('achievements.html', badges=all_badges,
                           earned_count=len(earned_ids), total=len(BADGES),
                           username=u)


@app.route('/weak_keys')
def weak_keys():
    if 'user' not in session:
        return redirect('/login')
    u = session['user']
    conn = get_db()
    keys = conn.execute(
        "SELECT key_char, error_count FROM weak_keys WHERE username=? ORDER BY error_count DESC",
        (u,)
    ).fetchall()
    conn.close()
    return render_template('weak_keys.html', keys=keys, username=u)


@app.route('/coach')
def coach():
    if 'user' not in session:
        return redirect('/login')
    u = session['user']
    conn = get_db()
    stats = conn.execute(
        "SELECT AVG(wpm), AVG(accuracy), MAX(wpm), COUNT(*) FROM results WHERE username=?", (u,)
    ).fetchone()
    weak = conn.execute(
        "SELECT key_char, error_count FROM weak_keys WHERE username=? ORDER BY error_count DESC LIMIT 5",
        (u,)
    ).fetchall()
    recent = conn.execute(
        "SELECT wpm, accuracy, difficulty FROM results WHERE username=? ORDER BY test_date DESC LIMIT 5",
        (u,)
    ).fetchall()
    conn.close()
    return render_template('coach.html',
                           username=u,
                           avg_wpm=round(stats[0]) if stats[0] else 0,
                           avg_accuracy=round(stats[1]) if stats[1] else 0,
                           best_wpm=stats[2] or 0,
                           test_count=stats[3] or 0,
                           weak_keys=weak,
                           recent=recent)


@app.route('/race')
def race():
    if 'user' not in session:
        return redirect('/login')
    return render_template('race.html', username=session['user'])


@app.route('/stats')
def stats():
    if 'user' not in session:
        return redirect('/login')
    u = session['user']
    conn = get_db()
    data = conn.execute(
        "SELECT wpm, accuracy FROM results WHERE username=? ORDER BY test_date ASC", (u,)
    ).fetchall()
    conn.close()
    return jsonify({'wpm': [d[0] for d in data], 'accuracy': [d[1] for d in data], 'count': len(data)})


@app.route('/export')
def export():
    if 'user' not in session:
        return redirect('/login')
    fmt = request.args.get('format', 'csv')
    u = session['user']
    conn = get_db()
    rows = conn.execute(
        "SELECT wpm, accuracy, difficulty, time_mode, test_date FROM results "
        "WHERE username=? ORDER BY test_date DESC", (u,)
    ).fetchall()
    conn.close()

    if fmt == 'json':
        data = [{'wpm': r[0], 'accuracy': r[1], 'difficulty': r[2],
                 'time_mode': r[3], 'date': r[4]} for r in rows]
        from flask import Response
        return Response(json.dumps(data, indent=2),
                        mimetype='application/json',
                        headers={'Content-Disposition': f'attachment;filename={u}_results.json'})
    else:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['WPM', 'Accuracy', 'Difficulty', 'Time Mode', 'Date'])
        for r in rows:
            writer.writerow(r)
        from flask import Response
        return Response(output.getvalue(),
                        mimetype='text/csv',
                        headers={'Content-Disposition': f'attachment;filename={u}_results.csv'})



@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == "__main__":
    app.run(debug=True)


# ── AI PASSAGE GENERATOR ─────────────────────────────────────
@app.route('/generate_passage', methods=['POST'])
def generate_passage():
    if 'user' not in session:
        return jsonify({'error': 'not logged in'}), 401
    try:
        import anthropic
        data       = request.get_json()
        topic      = data.get('topic', '').strip()
        difficulty = data.get('difficulty', 'medium')

        if topic:
            prompt = (f"Write a single typing test passage about \"{topic}\" for {difficulty} difficulty. "
                      f"Easy: simple words, ~150 chars. Medium: natural prose, ~250 chars. "
                      f"Hard: complex vocabulary, ~350 chars. "
                      f"Return ONLY the passage text, no quotes, no explanation.")
        else:
            prompt = (f"Write a single typing test passage for {difficulty} difficulty on any interesting topic. "
                      f"Easy: simple words, ~150 chars. Medium: natural prose, ~250 chars. "
                      f"Hard: complex vocabulary, ~350 chars. "
                      f"Return ONLY the passage text, no quotes, no explanation.")

        client  = anthropic.Anthropic(api_key=os.environ.get('ANTHROPIC_API_KEY', ''))
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        text = message.content[0].text.strip()
        return jsonify({'passage': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500