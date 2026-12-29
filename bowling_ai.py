"""
CricketMind AI - Intelligent Bowling Recommendation System
"""

MAX_OVERS = 4
MAX_BALLS = 24


# -------------------------------------------------
# GET PLAYER NAME
# -------------------------------------------------

def get_name(player):

    if isinstance(player, dict):
        return player.get("name", "")

    if isinstance(player, (tuple, list)):
        return player[0]

    return str(player)


# -------------------------------------------------
# GET PLAYER ROLE
# -------------------------------------------------

def get_role(player):

    if isinstance(player, dict):
        return str(player.get("role", ""))

    if isinstance(player, (tuple, list)):

        if len(player) >= 3:
            return str(player[2])

        if len(player) >= 2:
            return str(player[1])

    return ""


# -------------------------------------------------
# IDENTIFY BOWLING TYPE
# -------------------------------------------------

def bowling_type(role):

    role = role.lower()

    if any(word in role for word in [
        "spin",
        "spinner",
        "leg break",
        "off break",
        "legbreak",
        "offbreak",
        "orthodox",
        "googly",
        "chinaman"
    ]):
        return "spin"

    if any(word in role for word in [
        "fast",
        "pace",
        "medium",
        "seam",
        "swing"
    ]):
        return "pace"

    if any(word in role for word in [
        "all-rounder",
        "all rounder",
        "allrounder"
    ]):
        return "allrounder"

    if "bowler" in role:
        return "bowler"

    return "unknown"


# -------------------------------------------------
# MATCH PHASE
# -------------------------------------------------

def match_phase(over_number):

    if over_number <= 6:
        return "powerplay"

    if over_number <= 15:
        return "middle"

    return "death"


# -------------------------------------------------
# BOWLING STATISTICS
# -------------------------------------------------

def get_stats(stats, name):

    player_stats = stats.get(name, {})

    if not isinstance(player_stats, dict):
        player_stats = {}

    balls = int(player_stats.get("balls", 0))
    runs = int(player_stats.get("runs", 0))
    wickets = int(player_stats.get("wickets", 0))

    economy = 0

    if balls > 0:
        economy = runs * 6 / balls

    return balls, runs, wickets, economy


# -------------------------------------------------
# PHASE SUITABILITY
# -------------------------------------------------

def phase_score(bowling_style, phase):

    if phase == "powerplay":

        if bowling_style == "pace":
            return 18, "Pace is effective with the new ball."

        if bowling_style == "spin":
            return 6, "Spin can exploit attacking field restrictions."

        if bowling_style == "allrounder":
            return 8, "Useful bowling variation in the powerplay."

        return 7, "Provides a flexible powerplay bowling option."

    if phase == "middle":

        if bowling_style == "spin":
            return 18, "Spin is suitable for controlling the middle overs."

        if bowling_style == "allrounder":
            return 12, "Useful variation during the middle overs."

        if bowling_style == "pace":
            return 9, "Pace variation can create wicket opportunities."

        return 8, "Suitable for maintaining pressure in the middle overs."

    if phase == "death":

        if bowling_style == "pace":
            return 18, "Pace is suitable for death-over bowling."

        if bowling_style == "spin":
            return 5, "Spin provides an alternative death-over strategy."

        if bowling_style == "allrounder":
            return 7, "Provides an additional death-over bowling option."

        return 6, "Available for the remaining death overs."

    return 0, ""


# -------------------------------------------------
# PITCH SUITABILITY
# -------------------------------------------------

def pitch_score(bowling_style, pitch_type):

    pitch = str(pitch_type).lower()

    if any(word in pitch for word in [
        "spin",
        "slow",
        "turning",
        "dry"
    ]):

        if bowling_style == "spin":
            return 15, "The pitch offers assistance to spin bowlers."

        if bowling_style == "pace":
            return 4, "Pace variations may be effective on this surface."

        return 5, "Provides useful bowling variation on this pitch."

    if any(word in pitch for word in [
        "pace",
        "fast",
        "green",
        "bouncy"
    ]):

        if bowling_style == "pace":
            return 15, "The pitch offers assistance to pace bowlers."

        if bowling_style == "spin":
            return 4, "Spin may benefit from bounce variation."

        return 5, "Provides an alternative option on this surface."

    if any(word in pitch for word in [
        "batting",
        "flat",
        "high scoring"
    ]):

        if bowling_style == "pace":
            return 8, "Pace variations can limit scoring opportunities."

        if bowling_style == "spin":
            return 8, "Spin variation can disrupt batting rhythm."

        return 5, "Useful variation on a batting-friendly pitch."

    if "balanced" in pitch:

        if bowling_style in ("pace", "spin"):
            return 10, "The balanced pitch supports this bowling style."

        return 7, "The balanced pitch allows flexible bowling strategies."

    return 5, "Provides a suitable bowling option for this surface."


# -------------------------------------------------
# PREVIOUS PERFORMANCE
# -------------------------------------------------

def performance_score(balls, wickets, economy):

    score = 0
    reasons = []

    if balls == 0:

        reasons.append(
            "The bowler has a fresh four-over quota."
        )

        return 6, reasons

    if economy <= 6:

        score += 15

        reasons.append(
            "Excellent economy rate in this match."
        )

    elif economy <= 8:

        score += 11

        reasons.append(
            "Good economy rate in this match."
        )

    elif economy <= 10:

        score += 6

        reasons.append(
            "Acceptable economy rate in this match."
        )

    else:

        score -= 4

        reasons.append(
            "The bowler has conceded runs at a higher rate."
        )

    if wickets >= 3:

        score += 15

        reasons.append(
            "Strong wicket-taking performance in this match."
        )

    elif wickets == 2:

        score += 11

        reasons.append(
            "The bowler has already taken two wickets."
        )

    elif wickets == 1:

        score += 6

        reasons.append(
            "The bowler has already taken a wicket."
        )

    return score, reasons


# -------------------------------------------------
# MAIN AI RECOMMENDATION FUNCTION
# -------------------------------------------------

def suggest_bowlers(
    players,
    stats,
    previous,
    over,
    pitch
):

    recommendations = []

    stats = stats or {}

    try:
        over = int(over)
    except (TypeError, ValueError):
        over = 1

    over = max(1, min(20, over))

    phase = match_phase(over)

    for player in players:

        name = get_name(player)

        if not name:
            continue

        # Same bowler cannot bowl consecutive overs.
        if name == previous:
            continue

        role = get_role(player)

        style = bowling_type(role)

        balls, runs, wickets, economy = get_stats(
            stats,
            name
        )

        # Maximum four overs per bowler.
        if balls >= MAX_BALLS:
            continue

        # A bowler who already started an over should
        # complete that over before changing bowlers.
        if balls % 6 != 0:
            continue

        score = 45
        reasons = []

        # Match phase analysis.
        phase_points, phase_reason = phase_score(
            style,
            phase
        )

        score += phase_points
        reasons.append(phase_reason)

        # Stadium pitch analysis.
        pitch_points, pitch_reason = pitch_score(
            style,
            pitch
        )

        score += pitch_points
        reasons.append(pitch_reason)

        # Previous match performance.
        performance_points, performance_reasons = (
            performance_score(
                balls,
                wickets,
                economy
            )
        )

        score += performance_points

        reasons.extend(performance_reasons)

        # Prefer players with more overs available.
        remaining = (MAX_BALLS - balls) // 6

        if remaining >= 3:

            score += 4

            reasons.append(
                "Sufficient overs remain in the bowling quota."
            )

        elif remaining == 1:

            score += 2

            reasons.append(
                "One over remains in the bowling quota."
            )

        # Keep suitability within percentage range.
        score = max(1, min(99, round(score)))

        recommendations.append({
            "name": name,
            "role": role,
            "style": style,
            "score": score,
            "reasons": reasons,
            "remaining": remaining,
            "balls": balls,
            "runs": runs,
            "wickets": wickets,
            "economy": round(economy, 2)
        })

    # Highest suitability first.
    recommendations.sort(
        key=lambda player: player["score"],
        reverse=True
    )

    # Return best three bowlers.
    return recommendations[:3]