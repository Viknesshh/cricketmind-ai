"""IPL 2027 probable XI selector based on the user's team references."""
from squads import SQUADS, CAPTAINS

ALIASES = {
    "Rasikh Salam Dar": "Rasikh Dar",
    "Auqib Nabi": "Auqib Dar",
    "B Yeswanth": "Bailapudi Yeswanth",
    "Nitish Reddy": "Nitish Kumar Reddy",
    "Gurnoor Brar": "Gurnoor Singh Brar",
    "Sai Kishore": "R Sai Kishore",
}

# Fixed XI order for CSK, MI and RCB; option/core pools for other teams.
PROBABLE_XI = {
    "CSK": ["Ruturaj Gaikwad", "Ayush Mhatre", "Sanju Samson", "Dewald Brevis", "Shivam Dube", "Nitish Rana", "Jamie Overton", "Rahul Chahar", "Noor Ahmad", "Avesh Khan", "Tushar Deshpande"],
    "MI": ["Rohit Sharma", "Ryan Rickelton", "Will Jacks", "Suryakumar Yadav", "Tilak Varma", "Naman Dhir", "Mitchell Santner", "Shardul Thakur", "Jasprit Bumrah", "Arshdeep Singh", "Matheesha Pathirana"],
    "RCB": ["Virat Kohli", "Phil Salt", "Devdutt Padikkal", "Rajat Patidar", "Tim David","Jitesh Sharma","Romario Shepherd", "Krunal Pandya",   "Rasikh Salam Dar", "Bhuvneshwar Kumar", "Josh Hazlewood"],
    # KKR has five marked overseas options. Dan Lawrence is left out to respect IPL's four-overseas limit.
    "KKR": ["Finn Allen","Ben Stokes", "Angkrish Raghuvanshi", "Cameron Green","Nehal Wadhera","Rinku Singh", "Sunil Narine", "Harshit Rana", "Varun c", "Vaibhav Arora", "Kartik Tyagi", ],
    "SRH": ["Abhishek Sharma","Shai hope", "Ishan Kishan", "Heinrich Klaasen", "NKR", "Eshan Malinga",  "Pat Cummins", "B Yeswanth", "T Natarajan",  "Harsh Dubey", "Nathan Ellis"],
    "RR": ["Vaibhav Sooryavanshi", "Yashasvi Jaiswal", "Dhruv Jurel", "Riyan Parag", "Ravindra Jadeja","Donovan Ferreira", "Jofra Archer",  "Nahid Rana", "Sandeep Sharma", "Yash Raj Punja", "Brijesh Sharma", "Ravi Bishnoi"],
    "DC": ["KL Rahul", "Rishabh Pant", "Sameer Rizvi","Tristan Stubbs","Axar Patel",  "David Miller","Ashutosh Sharma","Vipraj Nigam","Auqib Nabi", "Sonny Baker",  "Jaydev Unadkat",  "Mukesh Kumar", ],
    "PBKS": ["Priyansh Arya", "Prabhsimran Singh", "Cooper Connolly","Shreyas Iyer","Hardik Pandya", "Shashank Singh", "Marcus Stoinis","Yuzvendra Chahal",  "Trent Boult", "Yash Thakur", "Gurnoor Brar", "Akash Deep"],
    "GT": ["Shubman Gill", "Sai Sudharsan", "Jos Buttler","Kumar Kushagra","Suryansh Shedge" ,"Washington Sundar","Jason Holder", "Rahul Tewatia", "Rashid Khan","Kagiso Rabada",  "Sai Kishore", "Mohammad Siraj", "Harshal Patel"],
    "LSG": ["Siddharth Joon", "Aiden Markram", "Nicholas Pooran","Josh Inglis", "Uday Saharan", "Sam Curran","Shahbaz Ahmed", "Deepak Chahar", "Kuldeep Yadav",  "Prince Yadav", "Mayank Yadav", "Digvesh Rathi", "Mohsin Khan"],
}


def _actual(name):
    return ALIASES.get(name, name)


def _player(team, name):
    actual = _actual(name)
    return next((p for p in SQUADS.get(team, []) if p[0] == actual), None)


def _is_keeper(player):
    role = player[2].lower()
    return "keeper" in role or "wicket" in role


def _is_overseas(player):
    return player[1].lower() not in ("indian", "india")


def select_probable_xi(team):
    """Return an ordered, valid XI; batting order follows the supplied priority."""
    if team not in SQUADS:
        raise ValueError(f"Unknown IPL team: {team}")

    squad = SQUADS[team]
    squad_by_name = {p[0]: p for p in squad}
    selected = []
    overseas = 0

    def add(candidate):
        nonlocal overseas
        name = _actual(candidate)
        player = squad_by_name.get(name)
        if not player or name in selected or len(selected) >= 11:
            return False
        if _is_overseas(player) and overseas >= 4:
            return False
        selected.append(name)
        overseas += int(_is_overseas(player))
        return True

    priority = PROBABLE_XI.get(team, [])
    # Preserve the user's listed order, subject to squad membership and overseas limit.
    for name in priority:
        add(name)
        if len(selected) == 11:
            break

    # Ensure captain is present; if the priority list was truncated, replace last non-captain.
    captain = CAPTAINS.get(team)
    if captain in squad_by_name and captain not in selected:
        if len(selected) == 11:
            outgoing = next((n for n in reversed(selected) if n != captain and not _is_overseas(squad_by_name[n])), selected[-1])
            selected.remove(outgoing)
            overseas -= int(_is_overseas(squad_by_name[outgoing]))
        add(captain)

    # If no keeper was selected, place the first eligible keeper in the top six.
    if not any(_is_keeper(squad_by_name[n]) for n in selected):
        keeper = next((p[0] for p in squad if _is_keeper(p)), None)
        if keeper:
            if len(selected) == 11:
                outgoing = selected[5]
                selected.remove(outgoing)
                overseas -= int(_is_overseas(squad_by_name[outgoing]))
            add(keeper)

    # Fill the XI with a balanced spread of role types, keeping squad order as tie-breaker.
    role_groups = [
        lambda r: "all-rounder" in r or "allrounder" in r or "all rounder" in r,
        lambda r: "bowler" in r or "bowling" in r or "pace" in r or "spin" in r,
        lambda r: "batter" in r or "batsman" in r or "opener" in r,
    ]
    for matches in role_groups:
        for player in squad:
            if len(selected) >= 11:
                break
            if matches(player[2].lower()):
                add(player[0])
    for player in squad:
        if len(selected) >= 11:
            break
        add(player[0])

    # Keep wicketkeeper within batting positions 1-6.
    keeper_index = next((i for i, n in enumerate(selected) if _is_keeper(squad_by_name[n])), None)
    if keeper_index is None:
        raise ValueError(f"No wicketkeeper available for {team}.")
    if keeper_index > 5:
        keeper = selected.pop(keeper_index)
        selected.insert(2, keeper)

    if len(selected) != 11:
        raise ValueError(f"Could not create 11 valid players for {team}; got {len(selected)}.")
    if sum(_is_overseas(squad_by_name[n]) for n in selected) > 4:
        raise ValueError(f"Overseas limit exceeded for {team}.")
    return selected


def get_probable_captain(team):
    return CAPTAINS.get(team)


def get_probable_xi_details(team):
    details = []
    for position, name in enumerate(select_probable_xi(team), 1):
        player = _player(team, name)
        details.append({
            "position": position,
            "name": name,
            "nationality": player[1],
            "role": player[2],
            "overseas": _is_overseas(player),
            "wicketkeeper": _is_keeper(player),
            "captain": name == CAPTAINS.get(team),
        })
    return details


if __name__ == "__main__":
    for team in SQUADS:
        xi = select_probable_xi(team)
        overseas = sum(_is_overseas(_player(team, n)) for n in xi)
        keeper = next(n for n in xi if _is_keeper(_player(team, n)))
        print(f"{team}: {len(xi)} players | {overseas} overseas | WK: {keeper}")
        print("  " + ", ".join(xi))

