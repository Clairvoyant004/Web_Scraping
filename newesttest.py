import requests
import json
import os
from collections import defaultdict

STATE_FILE = "new_team_stats.json"
API_BASE = "https://vgls-vs001.akamaized.net/vfl/feeds/?/bet9javirtuals/en/Africa:Lagos/gismo"
TOURNAMENT_ID = 13

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {
        "season_id": 2997741,  # Initial season ID
        "last_round": 0,
        "teams": {}
    }

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def get_api_url(season_id):
    return f"{API_BASE}/stats_season_fixtures2/{season_id}"

def fetch_latest_matchday(season_id):
    response = requests.get(get_api_url(season_id), headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    matches = response.json()["doc"][0]["data"]["matches"]
    matchdays = defaultdict(list)
    for match in matches:
        round_number = match["round"]
        matchdays[round_number].append(match)
    latest_round = max(matchdays.keys())
    return latest_round, matchdays[latest_round]

def detect_next_season(current_season_id):
    url = f"{API_BASE}/stats_season_nextx/{current_season_id}/{TOURNAMENT_ID}"
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    data = response.json()
    next_id = data["doc"][0]["data"]["season"]["_id"]
    if next_id == current_season_id:
        print("⚠️ No new season available yet.")
        return None
    return next_id

def update_stats(match, team_stats):
    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    home_goals = int(match["result"]["home"])
    away_goals = int(match["result"]["away"])

    for team in [home, away]:
        if team not in team_stats:
            team_stats[team] = {"wins": 0, "losses": 0, "draws": 0, "streak": 0}

    if home_goals == away_goals:
        team_stats[home]["draws"] += 1
        team_stats[away]["draws"] += 1
        team_stats[home]["streak"] = 0
        team_stats[away]["streak"] = 0
    elif home_goals > away_goals:
        team_stats[home]["wins"] += 1
        team_stats[away]["losses"] += 1
        team_stats[home]["streak"] += 1
        team_stats[away]["streak"] += 1
    else:
        team_stats[away]["wins"] += 1
        team_stats[home]["losses"] += 1
        team_stats[home]["streak"] += 1
        team_stats[away]["streak"] += 1

    return team_stats

def run_tracker():
    state = load_state()
    season_id = state["season_id"]
    last_round = state["last_round"]
    team_stats = state["teams"]

    try:
        round_number, matches = fetch_latest_matchday(season_id)
    except Exception as e:
        print("⚠️ Failed to fetch matchday:", e)
        return

    if round_number <= last_round:
        print(f"⏸ No new matchday yet (last processed round: {last_round})")
        return

    if round_number == 30:
        print("🏁 Season complete. Checking for next season...")
        new_season_id = detect_next_season(season_id)
        if new_season_id:
            state["season_id"] = new_season_id
            state["last_round"] = 0
            state["teams"] = {}
            save_state(state)
            print(f"✅ Switched to new season: {new_season_id}")
        else:
            print("⏸ Still waiting for next season to begin.")
        return

    print(f"\n⚽ Processing Round {round_number} ({len(matches)} matches)")
    for match in matches:
        print(f" {match['teams']['home']['name']} {match['result']['home']} - {match['result']['away']} {match['teams']['away']['name']}")
        team_stats = update_stats(match, team_stats)

    state["teams"] = team_stats
    state["last_round"] = round_number
    save_state(state)

    print("\n📊 Current team streaks:")
    for team, stats in team_stats.items():
        print(f" {team} → W: {stats['wins']} L: {stats['losses']} D: {stats['draws']} Streak: {stats['streak']}")

if __name__ == "__main__":
    run_tracker()
