#!/usr/bin/env python3
"""
NJ Devils Live NHL Data Fetcher
Fetches current standings, roster stats, schedule, and league-wide leaderboards
from the public NHL Web API (api-web.nhle.com) and writes a clean data.json file
for the NJ Devils Analytics & Playoff Odds Explorer on GitHub Pages.

Uses only Python's standard library (zero external pip dependencies).
"""

import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TEAM_ABBR = "NJD"
USER_AGENT = "NJDevilsAnalyticsExplorer/1.0 (+https://github.com/codysteffen-sys/nj-devils-playoff-explorer)"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data.json"


def fetch_json(url: str, timeout: int = 25) -> dict:
    """Fetch and parse JSON from a URL with a standard User-Agent header."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_text(val) -> str:
    """Extract default localized string from NHL API objects."""
    if isinstance(val, dict):
        return str(val.get("default") or next(iter(val.values()), ""))
    return str(val) if val is not None else ""


def safe_int(val, default: int = 0) -> int:
    """Safely coerce an API value to int, handling None values."""
    try:
        return int(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def safe_float(val, default: float = 0.0) -> float:
    """Safely coerce an API value to float, handling None values."""
    try:
        return float(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def ordinal(n: int) -> str:
    """Convert integer to ordinal string (1 -> 1st, 2 -> 2nd, etc.)."""
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def map_position(code: str) -> str:
    """Normalize NHL API position codes to display labels."""
    return {"L": "LW", "R": "RW", "C": "C", "D": "D", "G": "G"}.get(code, code or "F")


def format_rank_label(rank: int, tied: bool) -> str:
    """Format competition rank string like 'T-6th' or '2nd'."""
    prefix = "T-" if tied else ""
    return f"{prefix}{ordinal(rank)}"


def find_player_rank(leader_list: list, player_id: int):
    """
    Find a player's competition rank (1-based) and whether they are tied
    within an NHL stats-leaders list.
    """
def find_player_rank(leader_list: list, player_id: int, ascending: bool = False):
    """
    Find a player's competition rank (1-based) and whether they are tied
    within an NHL stats-leaders list.
    """
    if not leader_list:
        return None, False, None

    target_val = None
    for item in leader_list:
        if item.get("id") == player_id or item.get("playerId") == player_id:
            target_val = item.get("value")
            break
    if target_val is None:
        return None, False, None

    better_count = 0
    same_count = 0
    for item in leader_list:
        v = item.get("value")
        if v is None:
            continue
        if v == target_val:
            same_count += 1
        elif (ascending and v < target_val) or (not ascending and v > target_val):
            better_count += 1

    return better_count + 1, same_count > 1, target_val


def format_date_short(iso_date: str) -> str:
    """Format YYYY-MM-DD as 'Dec 29'."""
    try:
        dt = datetime.strptime(iso_date[:10], "%Y-%m-%d")
        return dt.strftime("%b %d").replace(" 0", " ")
    except Exception:
        return iso_date


def format_next_game_date(iso_date: str) -> str:
    """Format YYYY-MM-DD as 'Fri, Jan 1'."""
    try:
        dt = datetime.strptime(iso_date[:10], "%Y-%m-%d")
        return dt.strftime("%a, %b %d").replace(" 0", " ")
    except Exception:
        return iso_date


def parse_schedule(schedule_data: dict):
    """Extract the most recent completed game and next scheduled game."""
    games = [g for g in schedule_data.get("games", []) if g.get("gameType") == 2]
    last_game_str = ""
    next_game_str = "Season Complete"

    completed = [g for g in games if g.get("gameState") in ("OFF", "FINAL")]
    upcoming = [g for g in games if g.get("gameState") in ("FUT", "PRE", "LIVE", "CRIT")]

    if completed:
        g = completed[-1]
        home = g.get("homeTeam", {})
        away = g.get("awayTeam", {})
        is_home = home.get("abbrev") == TEAM_ABBR
        opp = away.get("abbrev") if is_home else home.get("abbrev")
        njd_score = home.get("score", 0) if is_home else away.get("score", 0)
        opp_score = away.get("score", 0) if is_home else home.get("score", 0)
        loc = "vs." if is_home else "@"
        period_type = g.get("gameOutcome", {}).get("lastPeriodType", "REG")

        if njd_score > opp_score:
            res = "W"
        elif period_type in ("OT", "SO"):
            res = period_type + "L"
        else:
            res = "L"

        dt_str = format_date_short(g.get("gameDate", ""))
        last_game_str = f"Thru {dt_str} {loc} {opp} ({res} {njd_score}\u2013{opp_score})"

    if upcoming:
        g = upcoming[0]
        home = g.get("homeTeam", {})
        away = g.get("awayTeam", {})
        is_home = home.get("abbrev") == TEAM_ABBR
        opp = away.get("abbrev") if is_home else home.get("abbrev")
        loc = "vs." if is_home else "@"
        dt_str = format_next_game_date(g.get("gameDate", ""))
        next_game_str = f"{dt_str} {loc} {opp}"

    return last_game_str, next_game_str


def fetch_rest_leaders(season_id: int, sort_prop: str, extra_filter: str = "", limit: int = 40) -> list:
    """
    Fetch sorted skater leaders from api.nhle.com/stats/rest/en/skater/summary
    for categories not included in the compact web leaders endpoint (e.g., GWG, D-Men Goals, Shots).
    """
    sort_param = json.dumps([{"property": sort_prop, "direction": "DESC"}])
    cayenne = f"gameTypeId=2 and seasonId={season_id}"
    if extra_filter:
        cayenne += f" and {extra_filter}"

    query = urllib.parse.urlencode(
        {
            "isAggregate": "false",
            "isGame": "false",
            "sort": sort_param,
            "start": 0,
            "limit": limit,
            "cayenneExp": cayenne,
        }
    )
    url = f"https://api.nhle.com/stats/rest/en/skater/summary?{query}"
    data = fetch_json(url, timeout=20)
    return data.get("data", [])


def build_benchmark_items(raw_list: list, value_getter, label_getter, is_njd_getter, max_items: int = 8) -> list:
    """Build top benchmark bar items and ensure top NJD player is included."""
    items = []
    has_njd = False
    for entry in raw_list[:max_items]:
        is_njd = is_njd_getter(entry)
        if is_njd:
            has_njd = True
        items.append(
            {
                "label": label_getter(entry),
                "val": value_getter(entry),
                "njd": is_njd,
            }
        )

    if not has_njd:
        for entry in raw_list[max_items:]:
            if is_njd_getter(entry):
                items.append(
                    {
                        "label": label_getter(entry),
                        "val": value_getter(entry),
                        "njd": True,
                    }
                )
                break
    return items


def main():
    print("Fetching NHL standings...")
    standings_resp = fetch_json("https://api-web.nhle.com/v1/standings/now")
    all_teams = standings_resp.get("standings", [])
    if not all_teams:
        raise RuntimeError("Standings API returned no teams.")

    njd_team = next((t for t in all_teams if get_text(t.get("teamAbbrev")) == TEAM_ABBR), None)
    if not njd_team:
        raise RuntimeError(f"Could not find {TEAM_ABBR} in standings.")

    season_id = int(njd_team.get("seasonId") or 20262027)
    s_start = str(season_id)[:4]
    s_end = str(season_id)[6:8]
    season_label = f"{s_start}\u2013{s_end}"
    season_table_key = f"{s_start}-{s_end}*"

    # Compute 32-team league ranks for NJD
    def league_rank(metric_fn, reverse=True):
        njd_val = metric_fn(njd_team)
        better = sum(
            1
            for t in all_teams
            if (metric_fn(t) > njd_val if reverse else metric_fn(t) < njd_val)
        )
        return better + 1

    gf_rank = league_rank(lambda t: t.get("goalFor", 0), reverse=True)
    ga_rank = league_rank(lambda t: t.get("goalAgainst", 0), reverse=False)
    diff_rank = league_rank(lambda t: t.get("goalDifferential", 0), reverse=True)
    ptspct_rank = league_rank(lambda t: float(t.get("pointPctg", 0)), reverse=True)

    gp = int(njd_team.get("gamesPlayed", 0))
    rem_gp = max(0, 82 - gp)
    w = int(njd_team.get("wins", 0))
    l = int(njd_team.get("losses", 0))
    otl = int(njd_team.get("otLosses", 0))
    pts = int(njd_team.get("points", 0))
    gf = int(njd_team.get("goalFor", 0))
    ga = int(njd_team.get("goalAgainst", 0))
    diff = int(njd_team.get("goalDifferential", gf - ga))
    pts_pct = round(float(njd_team.get("pointPctg", pts / max(gp * 2, 1))), 3)
    pace_pts = int(round((pts / max(gp, 1)) * 82))
    gfg = round(gf / max(gp, 1), 2)
    gag = round(ga / max(gp, 1), 2)
    div_rank = int(njd_team.get("divisionSequence", 1))
    streak = f"{njd_team.get('streakCode', '')}{njd_team.get('streakCount', '')}" or "--"

    # Metropolitan Division Standings
    metro_raw = [t for t in all_teams if t.get("divisionName") == "Metropolitan"]
    metro_raw.sort(key=lambda t: int(t.get("divisionSequence", 99)))
    metro_standings = [
        {
            "rk": idx + 1,
            "abbr": get_text(t.get("teamAbbrev")),
            "name": get_text(t.get("teamName")),
            "gp": int(t.get("gamesPlayed", 0)),
            "w": int(t.get("wins", 0)),
            "l": int(t.get("losses", 0)),
            "otl": int(t.get("otLosses", 0)),
            "pts": int(t.get("points", 0)),
            "diff": int(t.get("goalDifferential", 0)),
            "isNJD": get_text(t.get("teamAbbrev")) == TEAM_ABBR,
        }
        for idx, t in enumerate(metro_raw)
    ]

    print("Fetching NJD schedule, roster numbers, and club stats...")
    schedule_resp = fetch_json(f"https://api-web.nhle.com/v1/club-schedule-season/{TEAM_ABBR}/now")
    last_game_str, next_game_str = parse_schedule(schedule_resp)

    # Jersey numbers from current roster
    jersey_map = {}
    try:
        roster_resp = fetch_json(f"https://api-web.nhle.com/v1/roster/{TEAM_ABBR}/current")
        for group_key in ("forwards", "defensemen", "goalies"):
            for p in roster_resp.get(group_key, []):
                pid = p.get("id")
                num = p.get("sweaterNumber")
                if pid is not None and num is not None:
                    jersey_map[pid] = str(num)
    except Exception as exc:
        print(f"Warning: could not fetch jersey numbers ({exc})", file=sys.stderr)

    club_stats = fetch_json(f"https://api-web.nhle.com/v1/club-stats/{TEAM_ABBR}/now")

    # Parse NJD Skaters
    skaters = []
    for s in club_stats.get("skaters", []):
        pid = s.get("playerId")
        fname = get_text(s.get("firstName"))
        lname = get_text(s.get("lastName"))
        pos_code = s.get("positionCode", "F")
        pos = map_position(pos_code)
        s_gp = safe_int(s.get("gamesPlayed"))
        if s_gp == 0:
            continue
        s_g = safe_int(s.get("goals"))
        s_a = safe_int(s.get("assists"))
        s_pts = safe_int(s.get("points"), s_g + s_a)
        s_pm = safe_int(s.get("plusMinus"))
        skaters.append(
            {
                "id": pid,
                "num": jersey_map.get(pid, "--"),
                "name": f"{fname} {lname}".strip(),
                "pos": pos,
                "group": "D" if pos == "D" else "F",
                "gp": s_gp,
                "g": s_g,
                "a": s_a,
                "pts": s_pts,
                "pm": s_pm,
                "pgp": round(s_pts / max(s_gp, 1), 2),
                "ppg": safe_int(s.get("powerPlayGoals")),
                "gwg": safe_int(s.get("gameWinningGoals")),
                "shots": safe_int(s.get("shots")),
                "foPct": round(safe_float(s.get("faceoffWinPctg")) * 100, 1)
                if s.get("faceoffWinPctg") is not None
                else None,
            }
        )
    skaters.sort(key=lambda x: (-x["pts"], -x["g"], x["gp"]))

    # Parse NJD Goalies
    goalies = []
    for g in club_stats.get("goalies", []):
        pid = g.get("playerId")
        g_gp = safe_int(g.get("gamesPlayed"))
        if g_gp == 0:
            continue
        fname = get_text(g.get("firstName"))
        lname = get_text(g.get("lastName"))
        goalies.append(
            {
                "id": pid,
                "num": jersey_map.get(pid, "--"),
                "name": f"{fname} {lname}".strip(),
                "gp": g_gp,
                "w": safe_int(g.get("wins")),
                "l": safe_int(g.get("losses")),
                "otl": safe_int(g.get("overtimeLosses")),
                "gaa": round(safe_float(g.get("goalsAgainstAverage")), 2),
                "svPct": round(safe_float(g.get("savePercentage")), 3),
                "so": safe_int(g.get("shutouts")),
            }
        )
    goalies.sort(key=lambda x: (-x["gp"], -x["w"]))

    # Fetch NHL-wide Skater & Goalie Leaders
    print("Fetching NHL-wide leaderboards...")
    skater_leaders = fetch_json("https://api-web.nhle.com/v1/skater-stats-leaders/current?limit=250")
    goalie_leaders = fetch_json("https://api-web.nhle.com/v1/goalie-stats-leaders/current?limit=60")

    pts_leaders = skater_leaders.get("points", [])
    goals_leaders = skater_leaders.get("goals", [])
    assists_leaders = skater_leaders.get("assists", [])
    pm_leaders = skater_leaders.get("plusMinus", [])
    ppg_leaders = skater_leaders.get("goalsPp", [])

    wins_leaders = goalie_leaders.get("wins", [])
    gaa_leaders = goalie_leaders.get("goalsAgainstAverage", [])
    sv_leaders = goalie_leaders.get("savePctg", [])

    # Fetch specialized leaderboards (Defensemen Goals, GWG, Shots) from NHL Stats REST API
    dgoals_rest, gwg_rest, shots_rest = [], [], []
    try:
        dgoals_rest = fetch_rest_leaders(season_id, "goals", extra_filter="positionCode='D'", limit=40)
        gwg_rest = fetch_rest_leaders(season_id, "gameWinningGoals", limit=40)
        shots_rest = fetch_rest_leaders(season_id, "shots", limit=40)
    except Exception as exc:
        print(f"Warning: optional NHL REST stats fetch skipped ({exc})", file=sys.stderr)

    # Helper to rank in REST summary list
    def find_rest_rank(rows: list, player_id: int, field: str):
        target = next((r.get(field) for r in rows if r.get("playerId") == player_id), None)
        if target is None:
            return None, False, None
        better = sum(1 for r in rows if (r.get(field) or 0) > target)
        same = sum(1 for r in rows if (r.get(field) or 0) == target)
        return better + 1, same > 1, target

    # Build Dynamic Top Devils vs. NHL Spotlight Cards (6 featured players)
    featured_cards = []
    used_ids = set()

    def build_skater_card(p: dict, role_title: str) -> dict:
        ranks = []
        r_pts, t_pts, _ = find_player_rank(pts_leaders, p["id"])
        r_g, t_g, _ = find_player_rank(goals_leaders, p["id"])
        r_a, t_a, _ = find_player_rank(assists_leaders, p["id"])
        r_pm, t_pm, _ = find_player_rank(pm_leaders, p["id"])
        r_ppg, t_ppg, _ = find_player_rank(ppg_leaders, p["id"])
        r_gwg, t_gwg, _ = find_rest_rank(gwg_rest, p["id"], "gameWinningGoals")
        r_shots, t_shots, _ = find_rest_rank(shots_rest, p["id"], "shots")

        if p["group"] == "D":
            r_dg, t_dg, _ = find_rest_rank(dgoals_rest, p["id"], "goals")
            if r_dg and r_dg <= 25:
                ranks.append({"label": f"{format_rank_label(r_dg, t_dg)} NHL D-Men Goals ({p['g']})", "gold": r_dg <= 10})

        if r_pts and r_pts <= 50:
            ranks.append({"label": f"{format_rank_label(r_pts, t_pts)} NHL Points ({p['pts']})", "gold": r_pts <= 15})
        if r_g and r_g <= 35:
            ranks.append({"label": f"{format_rank_label(r_g, t_g)} NHL Goals ({p['g']})", "gold": r_g <= 15})
        if r_gwg and r_gwg <= 20:
            ranks.append({"label": f"{format_rank_label(r_gwg, t_gwg)} NHL GWG ({p['gwg']})", "gold": r_gwg <= 10})
        if r_pm and r_pm <= 25 and p["pm"] > 0:
            ranks.append({"label": f"{format_rank_label(r_pm, t_pm)} NHL +/- (+{p['pm']})", "gold": r_pm <= 10})
        if r_a and r_a <= 30:
            ranks.append({"label": f"{format_rank_label(r_a, t_a)} NHL Assists ({p['a']})", "gold": r_a <= 10})
        if r_ppg and r_ppg <= 20 and p["ppg"] > 0:
            ranks.append({"label": f"{format_rank_label(r_ppg, t_ppg)} NHL PP Goals ({p['ppg']})", "gold": r_ppg <= 10})
        if r_shots and r_shots <= 25:
            ranks.append({"label": f"{format_rank_label(r_shots, t_shots)} NHL Shots ({p['shots']})", "gold": r_shots <= 15})

        if not ranks:
            ranks.append({"label": f"{p['pgp']:.2f} Points / Game", "gold": True})
            ranks.append({"label": f"{p['shots']} Shots on Goal", "gold": False})

        # Keep top 4 badges sorted with gold first
        ranks.sort(key=lambda x: (not x["gold"],))
        ranks = ranks[:4]

        pm_fmt = f"+{p['pm']}" if p["pm"] > 0 else str(p["pm"])
        top_pts_leader = pts_leaders[0] if pts_leaders else None
        if p["group"] == "D" and dgoals_rest:
            d1 = dgoals_rest[0]
            bench = f"NHL #1 D-Men Goals: {d1.get('skaterFullName', 'Leader')} ({d1.get('goals', 0)})"
        elif top_pts_leader:
            l_name = f"{get_text(top_pts_leader.get('firstName'))[:1]}. {get_text(top_pts_leader.get('lastName'))}"
            bench = f"NHL #1 Points: {l_name} ({top_pts_leader.get('value', 0)}) \u00b7 {p['pgp']:.2f} P/GP"
        else:
            bench = f"Pacing {round(p['pgp'] * 82)} points over 82 games"

        return {
            "num": p["num"],
            "name": p["name"],
            "role": f"{p['pos']} \u00b7 {role_title}",
            "cat": p["group"],
            "statLine": f"{p['gp']} GP | {p['g']} G, {p['a']} A, {p['pts']} PTS ({pm_fmt})",
            "ranks": ranks,
            "benchmark": bench,
        }

    # Pick top 3 forwards, top 1 defenseman, top 1 goalie, plus next best skater
    forwards = [s for s in skaters if s["group"] == "F"]
    defensemen = [s for s in skaters if s["group"] == "D"]

    for idx, f_player in enumerate(forwards[:3]):
        title = ["Team Scoring Leader", "Top-Six Catalyst", "Core Forward"][idx]
        featured_cards.append(build_skater_card(f_player, title))
        used_ids.add(f_player["id"])

    if defensemen:
        top_d = defensemen[0]
        featured_cards.append(build_skater_card(top_d, "Top Defenseman"))
        used_ids.add(top_d["id"])

    if goalies:
        g1 = goalies[0]
        sv_str = f"{g1['svPct']:.3f}".lstrip("0")
        g_ranks = []
        r_w, t_w, _ = find_player_rank(wins_leaders, g1["id"])
        r_gaa, t_gaa, _ = find_player_rank(gaa_leaders, g1["id"], ascending=True)
        r_sv, t_sv, _ = find_player_rank(sv_leaders, g1["id"])
        if r_w and r_w <= 25:
            g_ranks.append({"label": f"{format_rank_label(r_w, t_w)} NHL Wins ({g1['w']})", "gold": r_w <= 10})
        if r_gaa and r_gaa <= 25:
            g_ranks.append({"label": f"{format_rank_label(r_gaa, t_gaa)} NHL GAA ({g1['gaa']:.2f})", "gold": r_gaa <= 15})
        if r_sv and r_sv <= 25:
            g_ranks.append({"label": f"{format_rank_label(r_sv, t_sv)} NHL SV% ({sv_str})", "gold": r_sv <= 15})
        if not g_ranks:
            g_ranks.append({"label": f"{g1['w']}-{g1['l']}-{g1['otl']} Record", "gold": True})
            g_ranks.append({"label": f"{g1['gaa']:.2f} GAA", "gold": False})

        w1_name = ""
        if wins_leaders:
            wl = wins_leaders[0]
            w1_name = f"NHL #1 Wins: {get_text(wl.get('lastName'))} ({wl.get('value', 0)}) \u00b7 "
        featured_cards.append(
            {
                "num": g1["num"],
                "name": g1["name"],
                "role": "G \u00b7 Starting Goalie",
                "cat": "G",
                "statLine": f"{g1['gp']} GP | {g1['w']}-{g1['l']}-{g1['otl']} | {g1['gaa']:.2f} GAA | {sv_str} SV% | {g1['so']} SO",
                "ranks": g_ranks,
                "benchmark": f"{w1_name}NJD #1 Starter ({g1['gp']} GP)",
            }
        )

    # 6th card: next highest scoring skater not yet included
    remaining_skaters = [s for s in skaters if s["id"] not in used_ids]
    if remaining_skaters:
        featured_cards.append(build_skater_card(remaining_skaters[0], "Key Contributor"))

    # Build the 4 Interactive NHL Leader Benchmark Datasets
    def web_leader_label(entry: dict) -> str:
        name = f"{get_text(entry.get('firstName'))} {get_text(entry.get('lastName'))}".strip()
        abbr = get_text(entry.get("teamAbbrev"))
        return f"{name} ({abbr})"

    bench_points = build_benchmark_items(
        pts_leaders,
        value_getter=lambda e: int(e.get("value", 0)),
        label_getter=web_leader_label,
        is_njd_getter=lambda e: get_text(e.get("teamAbbrev")) == TEAM_ABBR,
        max_items=8,
    )

    bench_wins = build_benchmark_items(
        wins_leaders,
        value_getter=lambda e: int(e.get("value", 0)),
        label_getter=web_leader_label,
        is_njd_getter=lambda e: get_text(e.get("teamAbbrev")) == TEAM_ABBR,
        max_items=6,
    )

    if dgoals_rest:
        bench_dgoals = build_benchmark_items(
            dgoals_rest,
            value_getter=lambda e: int(e.get("goals", 0)),
            label_getter=lambda e: f"{e.get('skaterFullName', '')} ({e.get('teamAbbrevs', '').split(',')[-1]})",
            is_njd_getter=lambda e: TEAM_ABBR in str(e.get("teamAbbrevs", "")).split(","),
            max_items=6,
        )
    else:
        d_only = [e for e in goals_leaders if e.get("position") == "D"]
        bench_dgoals = build_benchmark_items(
            d_only,
            value_getter=lambda e: int(e.get("value", 0)),
            label_getter=web_leader_label,
            is_njd_getter=lambda e: get_text(e.get("teamAbbrev")) == TEAM_ABBR,
            max_items=6,
        )

    if gwg_rest:
        bench_gwg = build_benchmark_items(
            gwg_rest,
            value_getter=lambda e: int(e.get("gameWinningGoals", 0)),
            label_getter=lambda e: f"{e.get('skaterFullName', '')} ({e.get('teamAbbrevs', '').split(',')[-1]})",
            is_njd_getter=lambda e: TEAM_ABBR in str(e.get("teamAbbrevs", "")).split(","),
            max_items=7,
        )
    else:
        bench_gwg = build_benchmark_items(
            goals_leaders,
            value_getter=lambda e: int(e.get("value", 0)),
            label_getter=web_leader_label,
            is_njd_getter=lambda e: get_text(e.get("teamAbbrev")) == TEAM_ABBR,
            max_items=7,
        )

    now_utc = datetime.now(timezone.utc)
    snapshot_date = now_utc.strftime("%b %d, %Y").replace(" 0", " ")

    payload = {
        "meta": {
            "updatedAtUtc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "snapshotDate": snapshot_date,
            "seasonLabel": season_label,
            "seasonTableKey": season_table_key,
            "lastGame": last_game_str or f"Updated {snapshot_date}",
            "nextGame": next_game_str,
            "source": "NHL Web API (api-web.nhle.com)",
        },
        "njd": {
            "gp": gp,
            "remGp": rem_gp,
            "w": w,
            "l": l,
            "otl": otl,
            "pts": pts,
            "ptsPct": pts_pct,
            "pacePts": pace_pts,
            "gf": gf,
            "ga": ga,
            "gfg": gfg,
            "gag": gag,
            "diff": diff,
            "divRank": div_rank,
            "divRankOrdinal": ordinal(div_rank),
            "streak": streak,
            "gfRank": gf_rank,
            "gfRankOrdinal": ordinal(gf_rank),
            "gaRank": ga_rank,
            "gaRankOrdinal": ordinal(ga_rank),
            "diffRank": diff_rank,
            "diffRankOrdinal": ordinal(diff_rank),
            "ptsPctRank": ptspct_rank,
            "ptsPctRankOrdinal": ordinal(ptspct_rank),
        },
        "metroStandings": metro_standings,
        "skaters": [
            {
                "name": s["name"],
                "pos": s["pos"],
                "group": s["group"],
                "gp": s["gp"],
                "g": s["g"],
                "a": s["a"],
                "pts": s["pts"],
                "pm": s["pm"],
                "pgp": s["pgp"],
            }
            for s in skaters[:20]
        ],
        "goalies": [
            {
                "num": g["num"],
                "name": g["name"],
                "gp": g["gp"],
                "w": g["w"],
                "l": g["l"],
                "otl": g["otl"],
                "gaa": g["gaa"],
                "svPct": g["svPct"],
                "so": g["so"],
            }
            for g in goalies
        ],
        "nhlStarCards": featured_cards,
        "nhlBenchmarks": {
            "points": {
                "title": "Devils vs. NHL Leader Benchmark \u2014 NHL Points Race",
                "sub": "Live NHL points leaderboard with NJ Devils highlighted in Devils Red (#CE1126).",
                "unit": "PTS",
                "items": bench_points,
            },
            "dgoals": {
                "title": "Devils vs. NHL Leader Benchmark \u2014 Defensemen Goals Race",
                "sub": "Top goal-scoring NHL defensemen compared directly against New Jersey's blue line.",
                "unit": "G",
                "items": bench_dgoals,
            },
            "gwg": {
                "title": "Devils vs. NHL Leader Benchmark \u2014 Game-Winning Goals",
                "sub": "Clutch NHL leaders in game-winning goals across the 32-team league.",
                "unit": "GWG",
                "items": bench_gwg,
            },
            "wins": {
                "title": "Devils vs. NHL Leader Benchmark \u2014 Goalie Wins Race",
                "sub": "League-wide goaltending wins leaders alongside New Jersey's starter.",
                "unit": "W",
                "items": bench_wins,
            },
        },
    }

    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Successfully wrote live NHL stats ({gp} GP, {w}-{l}-{otl}, {pts} PTS) to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
