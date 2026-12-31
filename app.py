from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from squads import SQUADS, CAPTAINS, TEAM_COLORS
from probable_xi import select_probable_xi
from flask_session import Session
from database import get_db_connection

from mysql.connector import Error, IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

import random
import os


app = Flask(__name__)
# Render must provide a private SECRET_KEY through environment variables.
secret_key = os.environ.get("SECRET_KEY")
if os.environ.get("RENDER") and not secret_key:
    raise RuntimeError("SECRET_KEY must be configured on Render")
app.secret_key = secret_key or "cricketmind_ipl_2027_secret_key"

SESSION_FOLDER = os.environ.get(
    "SESSION_FILE_DIR", os.path.join(app.root_path, ".flask_session")
)
os.makedirs(SESSION_FOLDER, exist_ok=True)

app.config.update(
    SESSION_TYPE="filesystem",
    SESSION_FILE_DIR=SESSION_FOLDER,
    SESSION_FILE_THRESHOLD=500,
    SESSION_PERMANENT=False,
    SESSION_USE_SIGNER=True,
    SESSION_KEY_PREFIX="cricketmind:",
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER"))
)

Session(app)

TEAMS = list(SQUADS.keys())

MAX_OVERS = 20
MAX_BOWLER_OVERS = 4
MAX_BOWLER_BALLS = MAX_BOWLER_OVERS * 6


# =========================================================
# STADIUMS
# =========================================================

STADIUMS = {
    "CSK": ("M. A. Chidambaram Stadium", "Chennai", "Spin-friendly"),
    "MI": ("Wankhede Stadium", "Mumbai", "Batting-friendly"),
    "RCB": ("M. Chinnaswamy Stadium", "Bengaluru", "Batting-friendly"),
    "KKR": ("Eden Gardens", "Kolkata", "Balanced"),
    "SRH": ("Rajiv Gandhi International Stadium", "Hyderabad", "Batting-friendly"),
    "RR": ("Sawai Mansingh Stadium", "Jaipur", "Balanced"),
    "DC": ("Arun Jaitley Stadium", "Delhi", "Spin-friendly"),
    "PBKS": ("Maharaja Yadavindra Singh Stadium", "Mullanpur", "Balanced"),
    "GT": ("Narendra Modi Stadium", "Ahmedabad", "Balanced"),
    "LSG": ("BRSABV Ekana Cricket Stadium", "Lucknow", "Spin-friendly")
}


# =========================================================
# DATABASE
# =========================================================

def user_db():
    return get_db_connection()


@app.before_request
def protect_pages():

    if (
        request.endpoint
        and request.endpoint not in {"login", "register", "static"}
        and not session.get("user_id")
    ):
        return redirect(url_for("login"))

    if (
        request.endpoint in {"toss", "play_toss"}
        and not session.get("stadium")
    ):
        return redirect(url_for("stadium"))


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if (
            not username
            or len(username) > 100
            or "@" not in email
            or len(email) > 150
            or len(password) < 6
        ):

            flash("Enter valid registration details.", "error")

        elif password != confirm:

            flash("Passwords do not match.", "error")

        else:

            db = None
            cursor = None

            try:

                db = user_db()
                cursor = db.cursor()

                hashed_password = generate_password_hash(password)

                cursor.execute(
                    """
                    INSERT INTO users(username, email, password)
                    VALUES (%s, %s, %s)
                    """,
                    (username, email, hashed_password)
                )

                db.commit()

                flash(
                    "Registration successful! Login now.",
                    "success"
                )

                return redirect(url_for("login"))

            except IntegrityError:

                if db:
                    db.rollback()

                flash("Email already registered.", "error")

            except Error as error:

                if db:
                    db.rollback()

                app.logger.error("Registration error: %s", error)

                flash("Database connection error.", "error")

            finally:

                if cursor:
                    cursor.close()

                if db:
                    db.close()

    return render_template("auth.html", register=True)


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = None
        cursor = None

        try:

            db = user_db()
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT id, username, password
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password"], password
            ):

                session.clear()

                session["user_id"] = user["id"]
                session["username"] = user["username"]

                return redirect(url_for("index"))

            flash("Invalid email or password.", "error")

        except Error as error:

            app.logger.error("Login error: %s", error)

            flash("Database connection error.", "error")

        finally:

            if cursor:
                cursor.close()

            if db:
                db.close()

    return render_template("auth.html", register=False)


@app.route("/logout")
def logout():

    session.clear()

    flash("Logout successful.", "success")

    return redirect(url_for("login"))


@app.context_processor
def global_match_data():

    return {
        "selected_stadium": session.get("stadium"),
        "logged_in_name": session.get("username")
    }


# =========================================================
# PLAYER HELPERS
# =========================================================

def get_player(team, name):

    return next(
        (p for p in SQUADS.get(team, []) if p[0] == name),
        None
    )


def get_player_role(team, name):

    player = get_player(team, name)

    return str(player[2]).lower() if player else ""


def get_player_nationality(team, name):

    player = get_player(team, name)

    return str(player[1]).lower() if player else ""


def is_overseas(team, name):

    return get_player_nationality(team, name) not in (
        "indian", "india", ""
    )


def overseas_count(team, players):

    return sum(is_overseas(team, p) for p in players)


def is_wicketkeeper(role):

    role = str(role).lower()

    return "wicket" in role or "keeper" in role


def is_batter(role):

    role = str(role).lower()

    return any(
        x in role for x in (
            "batter", "batsman", "opener",
            "keeper", "wicket"
        )
    )


def is_bowler(role):

    role = str(role).lower()

    return any(
        x in role for x in (
            "bowler", "bowling", "fast",
            "pace", "spin", "seam"
        )
    )


def is_allrounder(role):

    role = str(role).lower()

    return any(
        x in role for x in (
            "all-rounder", "allrounder", "all rounder"
        )
    )


def is_spinner(role):

    return "spin" in str(role).lower()


def is_fast_bowler(role):

    role = str(role).lower()

    return any(x in role for x in ("fast", "pace", "seam"))


def is_bowling_option(team, name):

    role = get_player_role(team, name)

    return is_bowler(role) or is_allrounder(role)


# =========================================================
# PLAYING XI VALIDATION
# =========================================================

def validate_user_xi(team, players):

    if team not in SQUADS:
        return False, "Invalid team."

    if len(players) != 11:
        return False, "Select exactly 11 players."

    if len(set(players)) != 11:
        return False, "Duplicate players are not allowed."

    names = [p[0] for p in SQUADS[team]]

    if any(p not in names for p in players):
        return False, "Selected player is not in the squad."

    if overseas_count(team, players) > 4:
        return False, "Maximum 4 overseas players allowed."

    if not any(
        is_wicketkeeper(get_player_role(team, p))
        for p in players
    ):
        return False, "Playing XI must include a wicketkeeper."

    return True, "Playing XI confirmed!"


# =========================================================
# AI PLAYING XI
# =========================================================

def select_ai_xi(team):

    squad = SQUADS[team]

    keepers = [
        p[0] for p in squad
        if is_wicketkeeper(p[2])
    ]

    if not keepers:
        raise ValueError("No wicketkeeper available.")

    random.shuffle(keepers)

    selected = [keepers[0]]

    captain = CAPTAINS.get(team)

    if captain and captain not in selected:
        selected.insert(0, captain)

    categories = [
        [p[0] for p in squad if is_batter(p[2])],
        [p[0] for p in squad if is_allrounder(p[2])],
        [p[0] for p in squad if is_bowler(p[2])]
    ]

    for group in categories:

        random.shuffle(group)

        for name in group:

            if name in selected:
                continue

            if is_overseas(team, name) and overseas_count(
                team, selected
            ) >= 4:
                continue

            selected.append(name)

            if len(selected) == 11:
                break

        if len(selected) == 11:
            break

    if len(selected) < 11:

        remaining = [p[0] for p in squad]

        random.shuffle(remaining)

        for name in remaining:

            if name in selected:
                continue

            if is_overseas(team, name) and overseas_count(
                team, selected
            ) >= 4:
                continue

            selected.append(name)

            if len(selected) == 11:
                break

    valid, message = validate_user_xi(team, selected)

    if not valid:
        raise ValueError(message)

    return selected


def analyse_ai_xi(team, xi):

    keepers = [
        p for p in xi
        if is_wicketkeeper(get_player_role(team, p))
    ]

    batters = [
        p for p in xi
        if is_batter(get_player_role(team, p))
    ]

    allrounders = [
        p for p in xi
        if is_allrounder(get_player_role(team, p))
    ]

    bowlers = [
        p for p in xi
        if is_bowling_option(team, p)
    ]

    pacers = [
        p for p in xi
        if is_fast_bowler(get_player_role(team, p))
    ]

    spinners = [
        p for p in xi
        if is_spinner(get_player_role(team, p))
    ]

    return [
        {
            "heading": "Batting Strength",
            "detail": f"{len(batters)} batting options selected."
        },
        {
            "heading": "Wicketkeeper",
            "detail": ", ".join(keepers)
        },
        {
            "heading": "All-rounders",
            "detail": f"{len(allrounders)} all-rounders selected."
        },
        {
            "heading": "Fast Bowling",
            "detail": f"{len(pacers)} fast bowling options."
        },
        {
            "heading": "Spin Bowling",
            "detail": f"{len(spinners)} spin bowling options."
        },
        {
            "heading": "Bowling Depth",
            "detail": f"{len(bowlers)} bowling options."
        },
        {
            "heading": "Overseas Balance",
            "detail": f"{overseas_count(team, xi)} overseas players."
        }
    ]


# =========================================================
# SCOREBOARD HELPERS
# =========================================================

def format_overs(balls):

    return f"{balls // 6}.{balls % 6}"


def current_run_rate(innings):

    balls = innings["legal_balls"]

    if balls == 0:
        return 0.0

    return round(innings["runs"] / (balls / 6), 2)


def projected_score(innings):

    if innings["legal_balls"] == 0:
        return 0

    return round(current_run_rate(innings) * 20)


def economy(stats):

    if stats["balls"] == 0:
        return 0.0

    return round(stats["runs"] / (stats["balls"] / 6), 2)


def strike_rate(stats):

    if stats["balls"] == 0:
        return 0.0

    return round(stats["runs"] * 100 / stats["balls"], 2)


def innings_complete(innings):

    return (
        innings["legal_balls"] >= MAX_OVERS * 6
        or innings["wickets"] >= 10
        or innings.get("finished", False)
    )


# =========================================================
# BOWLER MANAGEMENT
# =========================================================

def get_bowling_options(team, playing_xi, bowling_stats):

    options = []

    for name in playing_xi:

        if not is_bowling_option(team, name):
            continue

        if name not in bowling_stats:
            continue

        if bowling_stats[name]["balls"] < MAX_BOWLER_BALLS:
            options.append(name)

    return options


def eligible_bowlers(innings):

    options = get_bowling_options(
        innings["bowling_team"],
        innings["bowling_xi"],
        innings["bowling_stats"]
    )

    last_bowler = innings.get("last_bowler")

    if last_bowler in options:
        options.remove(last_bowler)

    return options


def recommend_bowler(
    team, playing_xi, bowling_stats,
    over_number, last_bowler=None, striker_role=""
):

    options = get_bowling_options(
        team, playing_xi, bowling_stats
    )

    if last_bowler in options:
        options.remove(last_bowler)

    if not options:
        return None, "No eligible bowler available."

    if 6 <= over_number <= 15:

        preferred = [
            p for p in options
            if is_spinner(get_player_role(team, p))
        ]

        reason = "AI recommends spin for middle overs."

    else:

        preferred = [
            p for p in options
            if is_fast_bowler(get_player_role(team, p))
        ]

        reason = "AI recommends pace for this over."

    if not preferred:

        preferred = options
        reason = "Best available bowler selected."

    preferred.sort(
        key=lambda p: (
            bowling_stats[p]["balls"],
            bowling_stats[p]["runs"]
        )
    )

    return preferred[0], reason


def setup_bowler(innings, user_team, automatic=False):

    if innings["current_bowler"]:
        return

    if innings["bowling_team"] == user_team and not automatic:
        return

    options = eligible_bowlers(innings)

    if not options:

        innings["finished"] = True
        innings["message"] = "No eligible bowler available."

        return

    recommendation, _ = recommend_bowler(
        innings["bowling_team"],
        innings["bowling_xi"],
        innings["bowling_stats"],
        innings["legal_balls"] // 6 + 1,
        innings["last_bowler"]
    )

    innings["current_bowler"] = (
        recommendation if recommendation in options
        else options[0]
    )


# =========================================================
# BATTER MANAGEMENT
# =========================================================

def get_available_batters(innings):

    return [
        name for name in innings["batting_xi"]
        if name not in innings["dismissed"]
        and name not in (
            innings["striker"],
            innings["non_striker"]
        )
    ]


def recommend_next_batter(innings):

    available = get_available_batters(innings)

    if not available:
        return None, "No batter available."

    team = innings["batting_team"]

    available.sort(
        key=lambda p: (
            not is_batter(get_player_role(team, p)),
            innings["batting_xi"].index(p)
        )
    )

    return available[0], "AI recommends the next available batter."


def introduce_next_batter(innings, batter):

    if innings["striker"] is None:

        innings["striker"] = batter

    elif innings["non_striker"] is None:

        innings["non_striker"] = batter

    innings["pending_batter"] = False


# =========================================================
# CREATE INNINGS
# =========================================================

def create_innings(
    batting_team, bowling_team,
    batting_xi, bowling_xi
):

    batting_stats = {
        name: {
            "runs": 0,
            "balls": 0,
            "fours": 0,
            "sixes": 0,
            "out": False,
            "dismissal": "Not Out"
        }
        for name in batting_xi
    }

    bowling_stats = {
        name: {
            "balls": 0,
            "runs": 0,
            "wickets": 0,
            "maidens": 0
        }
        for name in bowling_xi
    }

    return {
        "batting_team": batting_team,
        "bowling_team": bowling_team,
        "batting_xi": list(batting_xi),
        "bowling_xi": list(bowling_xi),
        "runs": 0,
        "wickets": 0,
        "legal_balls": 0,
        "extras": 0,
        "striker": batting_xi[0],
        "non_striker": batting_xi[1],
        "current_bowler": None,
        "last_bowler": None,
        "batting_stats": batting_stats,
        "bowling_stats": bowling_stats,
        "dismissed": [],
        "fall_of_wickets": [],
        "over_runs": 0,
        "over_wickets": 0,
        "over_legal_balls": 0,
        "ball_history": [],
        "over_history": [],
        "pending_batter": False,
        "finished": False,
        "message": "Innings started!"
    }


# =========================================================
# FINISH OVER
# =========================================================

def finish_over_if_needed(innings):

    if innings["over_legal_balls"] < 6:
        return

    bowler = innings["current_bowler"]

    if not bowler:
        return

    if innings["over_runs"] == 0:

        innings["bowling_stats"][bowler]["maidens"] += 1

    innings["striker"], innings["non_striker"] = (
        innings["non_striker"],
        innings["striker"]
    )

    innings["over_history"].append({
        "over": innings["legal_balls"] // 6,
        "bowler": bowler,
        "runs": innings["over_runs"],
        "wickets": innings["over_wickets"],
        "score": innings["runs"],
        "total_wickets": innings["wickets"]
    })

    innings["last_bowler"] = bowler
    innings["current_bowler"] = None

    innings["over_runs"] = 0
    innings["over_wickets"] = 0
    innings["over_legal_balls"] = 0


# =========================================================
# SCORECARD
# =========================================================

def get_scorecard_rows(innings):

    batting_rows = []

    for name in innings["batting_xi"]:

        stats = innings["batting_stats"][name]

        batting_rows.append({
            "name": name,
            **stats,
            "strike_rate": strike_rate(stats)
        })

    bowling_rows = []

    for name in innings["bowling_xi"]:

        stats = innings["bowling_stats"][name]

        # Show only bowlers who have bowled legal balls.
        if stats["balls"] == 0:
            continue

        bowling_rows.append({
            "name": name,
            "overs": format_overs(stats["balls"]),
            "runs": stats["runs"],
            "wickets": stats["wickets"],
            "maidens": stats["maidens"],
            "economy": economy(stats)
        })

    return batting_rows, bowling_rows


# =========================================================
# BALL SIMULATION
# =========================================================

def play_one_ball(innings, user_team, automatic=False):

    if innings_complete(innings):

        innings["finished"] = True
        return

    if innings["pending_batter"]:
        return

    setup_bowler(innings, user_team, automatic)

    if not innings["current_bowler"]:
        return

    striker = innings["striker"]
    bowler = innings["current_bowler"]

    batter_stats = innings["batting_stats"][striker]
    bowler_stats = innings["bowling_stats"][bowler]

    stadium = session.get("stadium") or ("", "", "Balanced")
    pitch = stadium[2]

    weights = [25, 32, 12, 3, 15, 6, 4, 2, 1]

    if pitch == "Batting-friendly":

        weights = [23, 31, 12, 3, 17, 8, 3, 2, 1]

    elif pitch == "Spin-friendly":

        weights = [28, 32, 12, 3, 13, 5, 4, 2, 1]

    outcome = random.choices(
        ["0", "1", "2", "3", "4", "6", "W", "WD", "NB"],
        weights=weights,
        k=1
    )[0]

    runs_scored = 0
    legal_delivery = True
    wicket = False

    if outcome in ("WD", "NB"):

        runs_scored = 1
        legal_delivery = False

        innings["runs"] += 1
        innings["extras"] += 1
        innings["over_runs"] += 1
        bowler_stats["runs"] += 1

        innings["message"] = (
            "Wide! One extra run."
            if outcome == "WD"
            else "No Ball! One extra run."
        )

    else:

        innings["legal_balls"] += 1
        innings["over_legal_balls"] += 1

        bowler_stats["balls"] += 1
        batter_stats["balls"] += 1

        if outcome == "W":

            wicket = True

            batter_stats["out"] = True
            batter_stats["dismissal"] = f"Out - {bowler}"

            innings["dismissed"].append(striker)
            innings["wickets"] += 1
            innings["over_wickets"] += 1

            bowler_stats["wickets"] += 1

            innings["fall_of_wickets"].append({
                "score": innings["runs"],
                "wicket": innings["wickets"],
                "over": format_overs(innings["legal_balls"])
            })

            innings["message"] = f"WICKET! {striker} is out!"

            innings["striker"] = None

            if innings["wickets"] < 10:
                innings["pending_batter"] = True

        else:

            runs_scored = int(outcome)

            batter_stats["runs"] += runs_scored
            innings["runs"] += runs_scored
            innings["over_runs"] += runs_scored
            bowler_stats["runs"] += runs_scored

            if runs_scored == 4:
                batter_stats["fours"] += 1

            elif runs_scored == 6:
                batter_stats["sixes"] += 1

            innings["message"] = f"{runs_scored} run(s) scored."

            if runs_scored % 2 == 1:

                innings["striker"], innings["non_striker"] = (
                    innings["non_striker"],
                    innings["striker"]
                )

    innings["ball_history"].append({
        "over": (
            (innings["legal_balls"] - 1) // 6 + 1
            if legal_delivery
            else innings["legal_balls"] // 6 + 1
        ),
        "ball": innings["over_legal_balls"],
        "batter": striker,
        "bowler": bowler,
        "outcome": outcome,
        "runs": runs_scored,
        "legal": legal_delivery,
        "wicket": wicket,
        "score": innings["runs"],
        "wickets": innings["wickets"]
    })

    finish_over_if_needed(innings)

    if innings_complete(innings):

        innings["finished"] = True
        innings["pending_batter"] = False
        innings["message"] += " Innings completed!"

    elif (
        innings["pending_batter"]
        and innings["batting_team"] != user_team
    ):

        next_name, _ = recommend_next_batter(innings)

        if next_name:
            introduce_next_batter(innings, next_name)


# =========================================================
# QUICK SIMULATION
# =========================================================

def simulate_until_over(
    innings, user_team,
    target_over=None, chase_target=None
):

    while not innings_complete(innings):

        if (
            chase_target is not None
            and innings["runs"] >= chase_target
        ):

            innings["finished"] = True
            innings["message"] = "Target chased successfully!"
            break

        current_over = innings["legal_balls"] // 6 + 1

        if target_over is not None and current_over > target_over:
            break

        if innings["pending_batter"]:

            if innings["batting_team"] == user_team:

                innings["message"] = (
                    "Wicket! Select your next batter."
                )

                break

            next_batter, _ = recommend_next_batter(innings)

            if not next_batter:

                innings["finished"] = True
                innings["message"] = "All batters dismissed."

                break

            introduce_next_batter(innings, next_batter)

        if not innings["current_bowler"]:

            setup_bowler(innings, user_team, automatic=True)

        if not innings["current_bowler"]:
            break

        play_one_ball(innings, user_team, automatic=True)

        if (
            innings["pending_batter"]
            and innings["batting_team"] == user_team
        ):
            break

        if (
            chase_target is not None
            and innings["runs"] >= chase_target
        ):

            innings["finished"] = True
            innings["message"] = "Target chased successfully!"

            break

        if (
            target_over is not None
            and innings["legal_balls"] >= target_over * 6
        ):
            break

    if innings_complete(innings):

        innings["finished"] = True

        if innings["wickets"] >= 10:
            innings["message"] = "All out! Innings completed."

        elif innings["legal_balls"] >= MAX_OVERS * 6:
            innings["message"] = "20 overs completed."


# =========================================================
# IMPACT PLAYER
# =========================================================

def is_valid_impact_swap(team, xi, outgoing, incoming):
    """Use the original XI overseas count for Impact Player eligibility."""
    squad_names = {p[0] for p in SQUADS.get(team, [])}
    if (len(xi) != 11 or len(set(xi)) != 11
            or outgoing not in xi or incoming not in squad_names
            or incoming in xi):
        return False

    initial_overseas = overseas_count(team, xi)
    if initial_overseas > 4:
        return False

    # Four overseas starters: the incoming player must be Indian,
    # even when an overseas starter is being replaced.
    if initial_overseas == 4 and is_overseas(team, incoming):
        return False

    new_xi = [p for p in xi if p != outgoing] + [incoming]
    return overseas_count(team, new_xi) <= 4


def is_impact_batter(team, name):
    role = get_player_role(team, name)
    return is_batter(role) or is_allrounder(role)


def is_impact_bowler(team, name):
    return is_bowling_option(team, name)


def impact_candidate_pool(team, xi, innings_role):
    """innings_role is the team's role in the FIRST innings."""
    remaining = [p[0] for p in SQUADS.get(team, []) if p[0] not in xi]
    if innings_role == "batting":
        return [p for p in remaining if is_impact_bowler(team, p)]
    if innings_role == "bowling":
        return [p for p in remaining if is_impact_batter(team, p)]
    return []


def get_impact_options(team, xi, innings_role):
    # Incoming choices are the union of legal replacements for all 11.
    return [
        incoming for incoming in impact_candidate_pool(team, xi, innings_role)
        if any(is_valid_impact_swap(team, xi, outgoing, incoming)
               for outgoing in xi)
    ]


def get_replace_options(team, xi, innings_role):
    # Show every starter who has at least one legal incoming replacement.
    return list(xi)


def make_impact_recommendation(team, xi, innings_role):
    incoming = get_impact_options(team, xi, innings_role)
    outgoing = get_replace_options(team, xi, innings_role)
    if not incoming or not outgoing:
        return None, None, "No suitable Impact Player available."

    # Prefer a specialist for the second innings, then a player suited
    # to the first innings as the outgoing player. All-rounders are
    # eligible in both directions, but are not a separate category.
    if innings_role == "batting":
        incoming.sort(key=lambda p: not is_bowler(get_player_role(team, p)))
        outgoing.sort(key=lambda p: not is_impact_batter(team, p))
        purpose = "bowler for the second innings"
    else:
        incoming.sort(key=lambda p: not is_batter(get_player_role(team, p)))
        outgoing.sort(key=lambda p: not is_impact_bowler(team, p))
        purpose = "batter for the second innings"

    for candidate in incoming:
        for old_player in outgoing:
            if is_valid_impact_swap(team, xi, old_player, candidate):
                return (old_player, candidate,
                        f"AI recommends {candidate} as a {purpose}.")
    return None, None, "No eligible Impact Player found."


def apply_team_impact(team, xi, outgoing, incoming):
    if not is_valid_impact_swap(team, xi, outgoing, incoming):
        raise ValueError(
            "Invalid Impact Player substitution. If your starting XI has "
            "4 overseas players, the incoming Impact Player must be Indian. "
            "Maximum 4 overseas players are allowed."
        )
    return [incoming if p == outgoing else p for p in xi]


def apply_ai_impact():

    opponent = session["opponent"]
    xi = session["opponent_xi"]
    first = session["innings"]

    innings_role = (
        "batting"
        if first["batting_team"] == opponent
        else "bowling"
    )

    outgoing, incoming, reason = make_impact_recommendation(
        opponent, xi, innings_role
    )

    if incoming and outgoing:

        session["opponent_xi"] = apply_team_impact(
            opponent, xi, outgoing, incoming
        )

    session["ai_impact_out"] = outgoing
    session["ai_impact_in"] = incoming
    session["ai_impact_reason"] = reason


# =========================================================
# COMMON INNINGS PAGE DATA
# =========================================================

def innings_page_data(innings):

    batting_rows, bowling_rows = get_scorecard_rows(innings)

    recommendation, reason = recommend_bowler(
        innings["bowling_team"],
        innings["bowling_xi"],
        innings["bowling_stats"],
        innings["legal_balls"] // 6 + 1,
        innings["last_bowler"],
        get_player_role(
            innings["batting_team"],
            innings["striker"]
        )
    )

    next_batter, batter_reason = recommend_next_batter(innings)

    recommendation_stats = None

    if recommendation:

        stats = innings["bowling_stats"][recommendation]
        balls = stats["balls"]

        recommendation_stats = {
            "overs": format_overs(balls),
            "runs": stats["runs"],
            "wickets": stats["wickets"],
            "economy": economy(stats),
            "remaining_overs": max(
                0, MAX_BOWLER_OVERS - balls // 6
            )
        }

    return {
        "innings": innings,
        "batting_team": innings["batting_team"],
        "bowling_team": innings["bowling_team"],
        "batting_rows": batting_rows,
        "bowling_rows": bowling_rows,
        "overs": format_overs(innings["legal_balls"]),
        "run_rate": current_run_rate(innings),
        "projected": projected_score(innings),
        "recommended_bowler": recommendation,
        "recommendation_reason": reason,
        "recommended_bowler_stats": recommendation_stats,
        "next_batter_recommendation": next_batter,
        "batter_reason": batter_reason,
        "bowling_options": eligible_bowlers(innings),
        "batter_options": get_available_batters(innings),
        "user_is_batting": (
            innings["batting_team"] == session["my_team"]
        ),
        "user_is_bowling": (
            innings["bowling_team"] == session["my_team"]
        ),
        "striker": innings["striker"],
        "non_striker": innings["non_striker"],
        "current_bowler": innings["current_bowler"],
        "team_colors": TEAM_COLORS,
        "TEAM_COLORS": TEAM_COLORS
    }


# =========================================================
# HOME AND TEAM SELECTION
# =========================================================

@app.route("/")
def index():

    return render_template(
        "index.html",
        teams=TEAMS,
        team_colors=TEAM_COLORS,
        SQUADS=SQUADS,
        my_team=session.get("my_team"),
        opponent=session.get("opponent")
    )


@app.route("/select-team", methods=["POST"])
def select_team():

    my_team = request.form.get("my_team")
    opponent = request.form.get("opponent")

    if my_team not in SQUADS or opponent not in SQUADS:

        flash("Invalid team selection.")

        return redirect(url_for("index"))

    if my_team == opponent:

        flash("Select two different teams.")

        return redirect(url_for("index"))

    uid = session.get("user_id")
    uname = session.get("username")

    session.clear()

    session["user_id"] = uid
    session["username"] = uname

    session["my_team"] = my_team
    session["opponent"] = opponent

    return redirect(url_for("stadium"))


# =========================================================
# STADIUM
# =========================================================

@app.route("/stadium", methods=["GET", "POST"])
def stadium():

    if "my_team" not in session or "opponent" not in session:
        return redirect(url_for("index"))

    choices = {
        team: STADIUMS[team]
        for team in (
            session["my_team"],
            session["opponent"]
        )
        if team in STADIUMS
    }

    if request.method == "POST":

        team = request.form.get("stadium")

        if team not in choices:

            flash("Select one of the two home grounds.")

        else:

            session["stadium"] = choices[team]

            return redirect(url_for("toss"))

    return render_template(
        "stadium.html",
        choices=choices,
        team_colors=TEAM_COLORS
    )


# =========================================================
# TOSS
# =========================================================

@app.route("/toss")
def toss():

    if "my_team" not in session:
        return redirect(url_for("index"))

    return render_template(
        "toss.html",
        my_team=session["my_team"],
        opponent=session["opponent"],
        team_colors=TEAM_COLORS
    )


@app.route("/play-toss", methods=["POST"])
def play_toss():

    choice = request.form.get("choice")

    if choice not in ("Heads", "Tails"):

        flash("Select Heads or Tails.")

        return redirect(url_for("toss"))

    result = random.choice(["Heads", "Tails"])

    session["toss_result"] = result
    session["user_choice"] = choice

    if choice == result:

        session["toss_winner"] = session["my_team"]
        session["user_won_toss"] = True
        session.pop("decision", None)
        session.pop("ai_toss_decision", None)

    else:

        session["toss_winner"] = session["opponent"]
        session["user_won_toss"] = False
        # Store the user's decision, not the AI winner's decision.
        ai_decision = random.choice(["Bat", "Bowl"])
        session["ai_toss_decision"] = ai_decision
        session["decision"] = "Bowl" if ai_decision == "Bat" else "Bat"

    return redirect(url_for("toss_result"))


@app.route("/toss-result")
def toss_result():

    if "toss_result" not in session:
        return redirect(url_for("toss"))

    return render_template(
        "toss_result.html",
        my_team=session["my_team"],
        opponent=session["opponent"],
        toss_result=session["toss_result"],
        toss_winner=session["toss_winner"],
        user_won_toss=session["user_won_toss"],
        decision=session.get("ai_toss_decision", session.get("decision")),
        team_colors=TEAM_COLORS
    )


@app.route("/toss-decision", methods=["POST"])
def toss_decision():

    if "toss_winner" not in session:
        return redirect(url_for("toss"))

    if session["user_won_toss"]:

        decision = request.form.get("decision")

        if decision not in ("Bat", "Bowl"):

            flash("Select Bat or Bowl.")

            return redirect(url_for("toss_result"))

        session["decision"] = decision

    session.pop("user_xi", None)
    session.pop("opponent_xi", None)
    session.pop("innings", None)

    return redirect(url_for("playing_xi"))


# =========================================================
# PLAYING XI
# =========================================================

@app.route("/playing-xi")
def playing_xi():

    if "my_team" not in session:
        return redirect(url_for("index"))

    if "decision" not in session:
        return redirect(url_for("toss"))

    my_team = session["my_team"]
    opponent = session["opponent"]

    if "opponent_xi" not in session:

        session["opponent_xi"] = select_probable_xi(opponent)

    return render_template(
        "playing_xi.html",
        my_team=my_team,
        opponent=opponent,
        squad=SQUADS[my_team],
        SQUADS=SQUADS,
        opponent_xi=session["opponent_xi"],
        opponent_captain=CAPTAINS.get(opponent),
        decision=session["decision"],
        user_xi=session.get("user_xi"),
        CAPTAINS=CAPTAINS,
        TEAM_COLORS=TEAM_COLORS,
        team_colors=TEAM_COLORS,
        ai_analysis=analyse_ai_xi(
            opponent,
            session["opponent_xi"]
        ),
        ai_suggestion=session.get("ai_suggestion")
    )


@app.route("/ai-suggest-xi", methods=["POST"])
def ai_suggest_xi():

    if "my_team" not in session:
        return redirect(url_for("index"))

    team = session["my_team"]

    try:

        suggestion = select_ai_xi(team)

    except ValueError as error:

        flash(str(error))

        return redirect(url_for("playing_xi"))

    session["ai_suggestion"] = suggestion
    session["user_xi"] = suggestion

    flash("AI suggested Playing XI applied!")

    return redirect(url_for("playing_xi"))


@app.route("/save-xi", methods=["POST"])
def save_xi():

    my_team = session.get("my_team")

    if not my_team:
        return redirect(url_for("index"))

    players = [
        request.form.get(f"player_{i}", "")
        for i in range(1, 12)
    ]

    valid, message = validate_user_xi(my_team, players)

    if not valid:

        flash(message)

        return redirect(url_for("playing_xi"))

    session["user_xi"] = players

    flash(message)

    return redirect(url_for("playing_xi"))


# =========================================================
# START MATCH
# =========================================================

@app.route("/start-match", methods=["GET", "POST"])
def start_match():

    my_team = session.get("my_team")
    opponent = session.get("opponent")
    decision = session.get("decision")
    user_xi = session.get("user_xi")
    opponent_xi = session.get("opponent_xi")

    if not my_team or not opponent:

        flash("Select both teams first.")

        return redirect(url_for("index"))

    if not decision:

        flash("Complete the toss first.")

        return redirect(url_for("toss"))

    if not user_xi:

        flash("Confirm your Playing XI first.")

        return redirect(url_for("playing_xi"))

    if not opponent_xi:

        opponent_xi = select_probable_xi(opponent)
        session["opponent_xi"] = opponent_xi

    valid, message = validate_user_xi(my_team, user_xi)

    if not valid:

        flash(message)

        return redirect(url_for("playing_xi"))

    if decision == "Bat":

        batting_team = my_team
        bowling_team = opponent
        batting_xi = user_xi
        bowling_xi = opponent_xi

    else:

        batting_team = opponent
        bowling_team = my_team
        batting_xi = opponent_xi
        bowling_xi = user_xi

    session["batting_first"] = batting_team
    session["bowling_first"] = bowling_team

    session["innings"] = create_innings(
        batting_team,
        bowling_team,
        batting_xi,
        bowling_xi
    )

    session["innings_number"] = 1
    session["impact_done"] = False

    return redirect(url_for("first_innings"))


# =========================================================
# FIRST INNINGS
# =========================================================

@app.route("/first-innings")
def first_innings():

    if "innings" not in session:
        return redirect(url_for("playing_xi"))

    if session.get("innings_number") != 1:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if innings_complete(innings):
        innings["finished"] = True

    if not innings["finished"]:

        setup_bowler(innings, session["my_team"])

    session["innings"] = innings
    session.modified = True

    return render_template(
        "first_innings.html",
        **innings_page_data(innings)
    )


@app.route("/choose-bowler", methods=["POST"])
def choose_bowler():

    if "innings" not in session:
        return redirect(url_for("playing_xi"))

    innings = session["innings"]

    if innings["bowling_team"] != session["my_team"]:
        return redirect(url_for("first_innings"))

    if innings["current_bowler"]:
        return redirect(url_for("first_innings"))

    bowler = request.form.get("bowler")

    if bowler not in eligible_bowlers(innings):

        flash("Invalid bowler or over limit reached.")

        return redirect(url_for("first_innings"))

    innings["current_bowler"] = bowler

    session["innings"] = innings

    return redirect(url_for("first_innings"))


@app.route("/play-ball", methods=["POST"])
def play_ball():

    if session.get("innings_number") != 1:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if innings_complete(innings):
        return redirect(url_for("first_innings"))

    if innings["pending_batter"]:

        flash("Select the next batter first.")

        return redirect(url_for("first_innings"))

    if (
        innings["bowling_team"] == session["my_team"]
        and not innings["current_bowler"]
    ):

        flash("Select your bowler first.")

        return redirect(url_for("first_innings"))

    play_one_ball(innings, session["my_team"])

    session["innings"] = innings

    return redirect(url_for("first_innings"))


@app.route("/simulate-over/<int:over_number>", methods=["POST"])
def simulate_over(over_number):

    if session.get("innings_number") != 1:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if not 1 <= over_number <= MAX_OVERS:

        flash("Invalid over number.")

        return redirect(url_for("first_innings"))

    completed = innings["legal_balls"] // 6

    if innings_complete(innings):
        return redirect(url_for("first_innings"))

    if over_number != completed + 1:

        flash("Complete the previous overs first.")

        return redirect(url_for("first_innings"))

    simulate_until_over(
        innings,
        session["my_team"],
        target_over=over_number
    )

    session["innings"] = innings

    return redirect(url_for("first_innings"))


@app.route("/simulate-full-innings", methods=["POST"])
def simulate_full_innings():

    if session.get("innings_number") != 1:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    simulate_until_over(
        innings,
        session["my_team"]
    )

    session["innings"] = innings

    return redirect(url_for("first_innings"))


@app.route("/choose-batter", methods=["POST"])
def choose_batter():

    if session.get("innings_number") != 1:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if (
        innings["batting_team"] != session["my_team"]
        or not innings["pending_batter"]
    ):

        return redirect(url_for("first_innings"))

    batter = request.form.get("batter")

    if batter not in get_available_batters(innings):

        flash("Select a valid batter.")

        return redirect(url_for("first_innings"))

    introduce_next_batter(innings, batter)

    session["innings"] = innings

    return redirect(url_for("first_innings"))


# =========================================================
# IMPACT PLAYER PAGE
# =========================================================

@app.route("/impact-player")
def impact_player():

    if "innings" not in session:
        return redirect(url_for("playing_xi"))

    innings = session["innings"]

    if not innings_complete(innings):
        return redirect(url_for("first_innings"))

    my_team = session["my_team"]
    opponent = session["opponent"]
    user_xi = session["user_xi"]

    if session.get("impact_done"):

        return render_template(
            "impact_player.html",
            my_team=my_team,
            opponent=opponent,
            impact_done=True,
            active_xi=user_xi,
            impact_out=session.get("impact_out"),
            impact_in=session.get("impact_in"),
            current_overseas_count=overseas_count(
                my_team, user_xi
            ),
            TEAM_COLORS=TEAM_COLORS
        )

    innings_role = (
        "batting"
        if innings["batting_team"] == my_team
        else "bowling"
    )

    recommendation_out, recommendation_in, reason = (
        make_impact_recommendation(
            my_team, user_xi, innings_role
        )
    )

    return render_template(
        "impact_player.html",
        my_team=my_team,
        opponent=opponent,
        innings_role=innings_role,
        replace_options=get_replace_options(
            my_team, user_xi, innings_role
        ),
        impact_options=get_impact_options(
            my_team, user_xi, innings_role
        ),
        impact_recommendation=recommendation_in,
        impact_recommendation_out=recommendation_out,
        impact_reason=reason,
        current_overseas_count=overseas_count(
            my_team, user_xi
        ),
        TEAM_COLORS=TEAM_COLORS,
        impact_done=False
    )


@app.route("/apply-impact-player", methods=["POST"])
def apply_impact_player():

    if "innings" not in session:
        return redirect(url_for("playing_xi"))

    if not innings_complete(session["innings"]):
        return redirect(url_for("first_innings"))

    if session.get("impact_done"):
        return redirect(url_for("impact_player"))

    my_team = session["my_team"]
    xi = session["user_xi"]
    innings = session["innings"]

    innings_role = (
        "batting"
        if innings["batting_team"] == my_team
        else "bowling"
    )

    out_player = request.form.get("out_player")
    in_player = request.form.get("in_player")

    if out_player not in get_replace_options(
        my_team, xi, innings_role
    ):

        flash("Invalid outgoing player.")

        return redirect(url_for("impact_player"))

    if in_player not in get_impact_options(
        my_team, xi, innings_role
    ):

        flash("Invalid incoming player.")

        return redirect(url_for("impact_player"))

    try:

        new_xi = apply_team_impact(
            my_team, xi, out_player, in_player
        )

    except ValueError as error:

        flash(str(error))

        return redirect(url_for("impact_player"))

    session["user_xi"] = new_xi
    session["impact_done"] = True
    session["impact_out"] = out_player
    session["impact_in"] = in_player

    flash(f"{in_player} replaces {out_player}!")

    return redirect(url_for("impact_player"))


# =========================================================
# START SECOND INNINGS
# =========================================================

@app.route("/start-second-innings", methods=["POST"])
def start_second_innings():

    if "innings" not in session:
        return redirect(url_for("playing_xi"))

    if session.get("innings_number") == 2:
        return redirect(url_for("second_innings"))

    if not innings_complete(session["innings"]):
        return redirect(url_for("first_innings"))

    if not session.get("impact_done"):

        flash("Complete your Impact Player selection first.")

        return redirect(url_for("impact_player"))

    first = session["innings"]

    session["first_innings_score"] = first
    session["target"] = first["runs"] + 1

    batting_team = first["bowling_team"]
    bowling_team = first["batting_team"]

    apply_ai_impact()

    if batting_team == session["my_team"]:

        batting_xi = session["user_xi"]
        bowling_xi = session["opponent_xi"]

    else:

        batting_xi = session["opponent_xi"]
        bowling_xi = session["user_xi"]

    session["innings"] = create_innings(
        batting_team,
        bowling_team,
        batting_xi,
        bowling_xi
    )

    session["innings_number"] = 2

    return redirect(url_for("second_innings"))


# =========================================================
# SECOND INNINGS
# =========================================================

@app.route("/second-innings")
def second_innings():

    if session.get("innings_number") != 2:
        return redirect(url_for("first_innings"))

    innings = session["innings"]
    target = session["target"]

    if innings["runs"] >= target or innings_complete(innings):
        innings["finished"] = True

    if not innings["finished"]:

        setup_bowler(innings, session["my_team"])

    session["innings"] = innings
    session.modified = True

    data = innings_page_data(innings)

    remaining_runs = max(0, target - innings["runs"])

    remaining_balls = max(
        0, MAX_OVERS * 6 - innings["legal_balls"]
    )

    required_rate = 0

    if remaining_balls:

        required_rate = round(
            remaining_runs / (remaining_balls / 6),
            2
        )

    data.update({
        "target": target,
        "required_rate": required_rate,
        "remaining_runs": remaining_runs,
        "remaining_balls": remaining_balls,
        "ai_impact_in": session.get("ai_impact_in"),
        "ai_impact_out": session.get("ai_impact_out")
    })

    return render_template("second_innings.html", **data)


@app.route("/second-choose-bowler", methods=["POST"])
def second_choose_bowler():

    if session.get("innings_number") != 2:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if (
        innings["bowling_team"] != session["my_team"]
        or innings["current_bowler"]
    ):

        return redirect(url_for("second_innings"))

    bowler = request.form.get("bowler")

    if bowler not in eligible_bowlers(innings):

        flash("Choose another eligible bowler.")

        return redirect(url_for("second_innings"))

    innings["current_bowler"] = bowler

    session["innings"] = innings

    return redirect(url_for("second_innings"))


@app.route("/second-play-ball", methods=["POST"])
def second_play_ball():

    if session.get("innings_number") != 2:
        return redirect(url_for("first_innings"))

    innings = session["innings"]
    target = session["target"]

    if innings["runs"] >= target or innings_complete(innings):

        innings["finished"] = True
        session["innings"] = innings

        return redirect(url_for("match_result"))

    if innings["pending_batter"]:

        flash("Select the next batter first.")

        return redirect(url_for("second_innings"))

    if (
        innings["bowling_team"] == session["my_team"]
        and not innings["current_bowler"]
    ):

        flash("Select your bowler first.")

        return redirect(url_for("second_innings"))

    play_one_ball(innings, session["my_team"])

    if innings["runs"] >= target:

        innings["finished"] = True
        innings["message"] = "Target chased successfully!"

    session["innings"] = innings

    if innings["finished"]:
        return redirect(url_for("match_result"))

    return redirect(url_for("second_innings"))


@app.route("/second-simulate-over/<int:over_number>", methods=["POST"])
def second_simulate_over(over_number):

    if session.get("innings_number") != 2:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if not 1 <= over_number <= MAX_OVERS:

        flash("Invalid over number.")

        return redirect(url_for("second_innings"))

    completed = innings["legal_balls"] // 6

    if over_number != completed + 1:

        flash("Complete the previous overs first.")

        return redirect(url_for("second_innings"))

    simulate_until_over(
        innings,
        session["my_team"],
        target_over=over_number,
        chase_target=session["target"]
    )

    session["innings"] = innings

    if innings["finished"]:
        return redirect(url_for("match_result"))

    if innings["pending_batter"]:
        flash("Wicket! Select your next batter.")

    return redirect(url_for("second_innings"))


@app.route("/second-simulate-full-innings", methods=["POST"])
def second_simulate_full_innings():

    if session.get("innings_number") != 2:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    simulate_until_over(
        innings,
        session["my_team"],
        chase_target=session["target"]
    )

    session["innings"] = innings

    if innings["finished"]:
        return redirect(url_for("match_result"))

    if innings["pending_batter"]:
        flash("Wicket! Select your next batter.")

    return redirect(url_for("second_innings"))


@app.route("/second-choose-batter", methods=["POST"])
def second_choose_batter():

    if session.get("innings_number") != 2:
        return redirect(url_for("second_innings"))

    innings = session["innings"]

    if (
        innings["batting_team"] != session["my_team"]
        or not innings["pending_batter"]
    ):

        return redirect(url_for("second_innings"))

    batter = request.form.get("batter")

    if batter not in get_available_batters(innings):

        flash("Choose an available batter.")

        return redirect(url_for("second_innings"))

    introduce_next_batter(innings, batter)

    session["innings"] = innings

    return redirect(url_for("second_innings"))


# =========================================================
# MATCH RESULT
# =========================================================

@app.route("/match-result")
def match_result():

    if session.get("innings_number") != 2:
        return redirect(url_for("second_innings"))

    first = session.get("first_innings_score")
    second = session["innings"]

    if not first:

        flash("First innings score unavailable.")

        return redirect(url_for("index"))

    if (
        not innings_complete(second)
        and second["runs"] < session["target"]
    ):

        return redirect(url_for("second_innings"))

    target = session["target"]

    my_team = session["my_team"]
    opponent = session["opponent"]

    if second["runs"] >= target:

        winner = second["batting_team"]
        wickets_left = 10 - second["wickets"]

        result_text = (
            f"{winner} won by {wickets_left} wickets!"
        )

    elif second["runs"] == first["runs"]:

        winner = "Tie"
        result_text = "Match Tied!"

    else:

        winner = second["bowling_team"]
        difference = first["runs"] - second["runs"]

        result_text = f"{winner} won by {difference} runs!"

    first_batting_rows, first_bowling_rows = (
        get_scorecard_rows(first)
    )

    second_batting_rows, second_bowling_rows = (
        get_scorecard_rows(second)
    )

    return render_template(
        "result.html",
        winner=winner,
        result_text=result_text,
        first=first,
        second=second,
        first_batting_rows=first_batting_rows,
        first_bowling_rows=first_bowling_rows,
        second_batting_rows=second_batting_rows,
        second_bowling_rows=second_bowling_rows,
        my_team=my_team,
        opponent=opponent,
        TEAM_COLORS=TEAM_COLORS,
        team_colors=TEAM_COLORS
    )


# =========================================================
# RESET MATCH
# =========================================================

@app.route("/reset")
def reset():

    uid = session.get("user_id")
    uname = session.get("username")

    session.clear()

    session["user_id"] = uid
    session["username"] = uname

    return redirect(url_for("index"))


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=False,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000"))
    )



