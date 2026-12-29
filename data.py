from squads import (
    SQUADS,
    CAPTAINS,
    TEAM_COLORS,
    get_player_names
)

from probable_xi import (
    PROBABLE_XI,
    ALIASES,
    select_probable_xi,
    get_probable_xi_details
)


# ==========================================
# IPL TEAMS
# ==========================================

TEAMS = [
    "CSK", "MI", "RCB", "KKR", "SRH",
    "RR", "DC", "PBKS", "GT", "LSG"
]

TEAM_NAMES = {
    "CSK": "Chennai Super Kings",
    "MI": "Mumbai Indians",
    "RCB": "Royal Challengers Bengaluru",
    "KKR": "Kolkata Knight Riders",
    "SRH": "Sunrisers Hyderabad",
    "RR": "Rajasthan Royals",
    "DC": "Delhi Capitals",
    "PBKS": "Punjab Kings",
    "GT": "Gujarat Titans",
    "LSG": "Lucknow Super Giants"
}

# Compatibility with app.py
COLORS = TEAM_COLORS

TEAM_SECONDARY_COLORS = {
    "CSK": "#0081E9",
    "MI": "#D4AF37",
    "RCB": "#D4AF37",
    "KKR": "#D4AF37",
    "SRH": "#000000",
    "RR": "#17458F",
    "DC": "#EF1C25",
    "PBKS": "#C0C0C0",
    "GT": "#D4AF37",
    "LSG": "#FFFFFF"
}


# ==========================================
# IPL STADIUMS
# ==========================================

STADIUMS = {
    "CSK": {
        "name": "M. A. Chidambaram Stadium",
        "city": "Chennai",
        "pitch": "Spin Friendly",
        "home_team": "CSK",
        "image": "images/stadiums/chepauk.jpg"
    },
    "MI": {
        "name": "Wankhede Stadium",
        "city": "Mumbai",
        "pitch": "Batting Friendly",
        "home_team": "MI",
        "image": "images/stadiums/wankhede.jpg"
    },
    "RCB": {
        "name": "M. Chinnaswamy Stadium",
        "city": "Bengaluru",
        "pitch": "Batting Friendly",
        "home_team": "RCB",
        "image": "images/stadiums/chinnaswamy.jpg"
    },
    "KKR": {
        "name": "Eden Gardens",
        "city": "Kolkata",
        "pitch": "Batting Friendly",
        "home_team": "KKR",
        "image": "images/stadiums/eden_gardens.jpg"
    },
    "SRH": {
        "name": "Rajiv Gandhi International Stadium",
        "city": "Hyderabad",
        "pitch": "Batting Friendly",
        "home_team": "SRH",
        "image": "images/stadiums/hyderabad.jpg"
    },
    "RR": {
        "name": "Sawai Mansingh Stadium",
        "city": "Jaipur",
        "pitch": "Balanced",
        "home_team": "RR",
        "image": "images/stadiums/jaipur.jpg"
    },
    "DC": {
        "name": "Arun Jaitley Stadium",
        "city": "Delhi",
        "pitch": "Batting Friendly",
        "home_team": "DC",
        "image": "images/stadiums/delhi.jpg"
    },
    "PBKS": {
        "name": "Maharaja Yadavindra Singh Stadium",
        "city": "Mullanpur",
        "pitch": "Balanced",
        "home_team": "PBKS",
        "image": "images/stadiums/mullanpur.jpg"
    },
    "GT": {
        "name": "Narendra Modi Stadium",
        "city": "Ahmedabad",
        "pitch": "Balanced",
        "home_team": "GT",
        "image": "images/stadiums/ahmedabad.jpg"
    },
    "LSG": {
        "name": "Ekana Cricket Stadium",
        "city": "Lucknow",
        "pitch": "Spin Friendly",
        "home_team": "LSG",
        "image": "images/stadiums/ekana.jpg"
    }
}


# ==========================================
# SQUAD PLAYER DETAILS
# ==========================================

def get_squad(team):
    return get_player_names(team)


def get_player(team, player_name):
    for player in SQUADS.get(team, []):
        if player[0] == player_name:
            return player
    return None


def role(player_name, team=None):
    teams = [team] if team else TEAMS

    for team_name in teams:
        player = get_player(team_name, player_name)

        if player:
            return player[2]

    return "Batter"


def nationality(player_name, team=None):
    teams = [team] if team else TEAMS

    for team_name in teams:
        player = get_player(team_name, player_name)

        if player:
            return player[1]

    return "Unknown"


# ==========================================
# PLAYER ROLE FUNCTIONS
# ==========================================

def is_keeper(player_role):
    player_role = player_role.lower()

    return (
        "keeper" in player_role
        or "wicket" in player_role
    )


def is_allrounder(player_role):
    player_role = player_role.lower()

    return (
        "all-rounder" in player_role
        or "allrounder" in player_role
        or "all rounder" in player_role
    )


def is_bowler(player_role):
    player_role = player_role.lower()

    return (
        "bowler" in player_role
        or "bowling" in player_role
        or "pace" in player_role
        or "spin" in player_role
    )


def is_fast_bowler(player_role):
    return "fast" in player_role.lower()


def is_spin_bowler(player_role):
    return "spin" in player_role.lower()


# ==========================================
# OVERSEAS PLAYERS
# ==========================================

OVERSEAS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if player[1].lower() not in ("indian", "india")
}


# ==========================================
# WICKETKEEPERS
# ==========================================

KEEPERS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if is_keeper(player[2])
}


# ==========================================
# BOWLERS
# ==========================================

BOWLERS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if is_bowler(player[2]) or is_allrounder(player[2])
}


# ==========================================
# FAST BOWLERS
# ==========================================

FAST_BOWLERS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if is_fast_bowler(player[2])
}


# ==========================================
# SPIN BOWLERS
# ==========================================

SPIN_BOWLERS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if is_spin_bowler(player[2])
}


# ==========================================
# ALL ROUNDERS
# ==========================================

ALLROUNDERS = {
    player[0]
    for team in TEAMS
    for player in SQUADS.get(team, [])
    if is_allrounder(player[2])
}


# ==========================================
# PREFERRED PLAYING XI
# ==========================================

PREFERRED_XI = PROBABLE_XI


# ==========================================
# PLAYER NAME ALIASES
# ==========================================

def actual_name(player_name):
    return ALIASES.get(player_name, player_name)


# ==========================================
# VALIDATE PLAYING XI
# ==========================================

def valid_xi(team, players):
    squad = get_squad(team)

    if len(players) != 11:
        return False

    if len(set(players)) != 11:
        return False

    if not all(player in squad for player in players):
        return False

    if CAPTAINS.get(team) not in players:
        return False

    overseas_count = sum(
        nationality(player, team).lower()
        not in ("indian", "india")
        for player in players
    )

    if overseas_count > 4:
        return False

    keeper_available = any(
        is_keeper(role(player, team))
        for player in players[:6]
    )

    if not keeper_available:
        return False

    return True


# ==========================================
# AI OPPONENT PLAYING XI
# ==========================================

def ai_xi(team):
    if team not in TEAMS:
        raise ValueError(f"Invalid IPL team: {team}")

    selected_players = select_probable_xi(team)

    if not valid_xi(team, selected_players):
        raise ValueError(f"Invalid Playing XI for {team}")

    return selected_players


# ==========================================
# AVAILABLE BOWLERS
# ==========================================

def bowlers(players):
    return [
        player for player in players
        if player in BOWLERS
    ]


def fast_bowlers(players):
    return [
        player for player in players
        if player in FAST_BOWLERS
    ]


def spin_bowlers(players):
    return [
        player for player in players
        if player in SPIN_BOWLERS
    ]


# ==========================================
# IMPACT PLAYER OPTIONS
# ==========================================

def impact_options(team, playing_xi):
    return [
        player
        for player in get_squad(team)
        if player not in playing_xi
    ]


def can_use_impact(
    team,
    playing_xi,
    impact_player,
    replaced_player=None
):
    if impact_player not in get_squad(team):
        return False

    if impact_player in playing_xi:
        return False

    if replaced_player is None:
        return True

    if replaced_player not in playing_xi:
        return False

    updated_xi = [
        player
        for player in playing_xi
        if player != replaced_player
    ]

    updated_xi.append(impact_player)

    overseas_count = sum(
        nationality(player, team).lower()
        not in ("indian", "india")
        for player in updated_xi
    )

    return overseas_count <= 4


# ==========================================
# PLAYER DETAILS
# ==========================================

def player_details(team, player_name):
    player = get_player(team, player_name)

    if not player:
        return None

    return {
        "name": player[0],
        "team": team,
        "role": player[2],
        "nationality": player[1],
        "captain": player[0] == CAPTAINS.get(team),
        "wicketkeeper": is_keeper(player[2]),
        "overseas": player[1].lower()
                    not in ("indian", "india"),
        "bowler": is_bowler(player[2])
                  or is_allrounder(player[2]),
        "allrounder": is_allrounder(player[2])
    }


# ==========================================
# TEAM STADIUM
# ==========================================

def get_stadium(team):
    return STADIUMS.get(team)


def get_match_stadiums(team1, team2):
    if team1 not in STADIUMS:
        return []

    if team2 not in STADIUMS:
        return []

    return [
        STADIUMS[team1],
        STADIUMS[team2]
    ]


# ==========================================
# TEST ALL 10 TEAMS
# ==========================================

if __name__ == "__main__":

    for team in TEAMS:

        print("\n" + "=" * 50)
        print(TEAM_NAMES[team])
        print("Captain:", CAPTAINS.get(team))
        print("Squad Count:", len(get_squad(team)))
        print("AI Playing XI:")

        try:
            players = ai_xi(team)

            for index, player in enumerate(
                players,
                start=1
            ):
                print(
                    index,
                    player,
                    "-",
                    role(player, team)
                )

            print(
                "Overseas:",
                sum(
                    player in OVERSEAS
                    for player in players
                )
            )

        except ValueError as error:
            print("ERROR:", error)
