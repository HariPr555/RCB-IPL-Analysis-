"""Build RCB IPL 2025-2026 analytics tables from Cricsheet JSON and 2026 community CSV.

Run: python -m pip install -r requirements.txt
     python scripts/build_dataset.py

The 2025 source is Cricsheet. The 2026 CSV is community-maintained and remains
COMMUNITY_CSV_UNVERIFIED until independently reconciled with official scorecards.
"""
from __future__ import annotations
import io, json, re, zipfile
from pathlib import Path
import requests
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
RCB = {"royal challengers bengaluru", "royal challengers bangalore", "rcb"}
CRICSHEET = "https://cricsheet.org/downloads/ipl_json.zip"
CSV_2026 = "https://raw.githubusercontent.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/main/ipl_2026_ball_by_ball.csv"
TIMEOUT = 120

def get(url: str) -> bytes:
    response = requests.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    return response.content

def is_rcb(value) -> bool:
    return str(value or "").strip().lower() in RCB

def parse_cricsheet(blob: bytes):
    delivery_rows, match_rows = [], []
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        for filename in archive.namelist():
            if not filename.lower().endswith(".json"):
                continue
            try:
                match = json.loads(archive.read(filename))
            except Exception as exc:
                print(f"Skipping unreadable JSON {filename}: {exc}")
                continue
            info = match.get("info", {})
            dates = info.get("dates") or []
            season = int(str(info.get("season", str(dates[0])[:4] if dates else "0"))[:4])
            teams = info.get("teams") or []
            if season != 2025 or info.get("gender") != "male" or not any(is_rcb(t) for t in teams):
                continue
            match_id = str(info.get("registry", {}).get("people", {}).get("__match_id__", Path(filename).stem))
            # File stem is a stable source identifier; event match numbers can repeat by season.
            match_id = Path(filename).stem
            toss, outcome = info.get("toss", {}), info.get("outcome", {})
            by = outcome.get("by", {})
            match_rows.append({
                "season": 2025, "match_id": match_id, "match_date": str(dates[0]) if dates else "",
                "venue": info.get("venue", ""), "city": info.get("city", ""),
                "team1": teams[0] if len(teams)>0 else "", "team2": teams[1] if len(teams)>1 else "",
                "toss_winner": toss.get("winner", ""), "toss_decision": toss.get("decision", ""),
                "winner": outcome.get("winner", ""), "result_type": "runs" if "runs" in by else ("wickets" if "wickets" in by else ""),
                "result_margin": by.get("runs", by.get("wickets", "")),
                "player_of_match": "|".join(info.get("player_of_match", [])),
                "source_name": "Cricsheet IPL JSON", "data_status": "PRIMARY_OPEN_DATA_PARSED"
            })
            for innings_no, innings in enumerate(match.get("innings", []), start=1):
                batting = innings.get("team", "")
                bowling = next((team for team in teams if team != batting), "")
                sequence = 0
                for over in innings.get("overs", []):
                    over_no = int(over.get("over", 0))
                    for ball_idx, delivery in enumerate(over.get("deliveries", []), start=1):
                        sequence += 1
                        runs = delivery.get("runs", {})
                        extras_map = delivery.get("extras", {})
                        wickets = delivery.get("wickets", []) or []
                        first_wicket = wickets[0] if wickets else {}
                        fielders = []
                        for wicket in wickets:
                            fielders.extend(f.get("name", "") for f in wicket.get("fielders", []) if f.get("name"))
                        delivery_rows.append({
                            "season": 2025, "match_id": match_id, "match_date": str(dates[0]) if dates else "",
                            "venue": info.get("venue", ""), "innings": innings_no,
                            "batting_team": batting, "bowling_team": bowling, "over_number": over_no,
                            "ball_in_over": ball_idx, "delivery_number": sequence,
                            "batter": delivery.get("batter", ""), "non_striker": delivery.get("non_striker", ""),
                            "bowler": delivery.get("bowler", ""), "runs_batter": int(runs.get("batter", 0)),
                            "extras": int(runs.get("extras", 0)), "runs_total": int(runs.get("total", 0)),
                            "wide": int(extras_map.get("wides", 0)), "noball": int(extras_map.get("noballs", 0)),
                            "bye": int(extras_map.get("byes", 0)), "legbye": int(extras_map.get("legbyes", 0)),
                            "penalty": int(extras_map.get("penalty", 0)), "wicket_flag": len(wickets),
                            "wicket_type": "|".join(w.get("kind", "") for w in wickets),
                            "dismissed_player": "|".join(w.get("player_out", "") for w in wickets),
                            "fielder": "|".join(fielders), "source_name": "Cricsheet IPL JSON",
                            "data_status": "PRIMARY_OPEN_DATA_PARSED", "source_team_score": ""
                        })
    return pd.DataFrame(delivery_rows), pd.DataFrame(match_rows)

def parse_2026_csv(blob: bytes):
    df = pd.read_csv(io.BytesIO(blob))
    required = {"season", "match_id", "start_date", "venue", "innings", "ball", "batting_team",
                "bowling_team", "striker", "non_striker", "bowler", "runs_off_bat", "extras"}
    missing = required - {c.strip().lower() for c in df.columns}
    if missing:
        raise ValueError(f"2026 source schema changed; missing required columns: {sorted(missing)}")
    # Source currently uses these exact column names.
    df.columns = [c.strip().lower() for c in df.columns]
    ball_parts = df["ball"].astype(str).str.extract(r"(?P<over>\d+)\.(?P<ball>\d+)")
    out = pd.DataFrame({
        "season": 2026, "match_id": df["match_id"].astype(str),
        "match_date": df["start_date"].fillna(""), "venue": df["venue"].fillna(""),
        "innings": pd.to_numeric(df["innings"], errors="coerce"),
        "batting_team": df["batting_team"].fillna(""), "bowling_team": df["bowling_team"].fillna(""),
        "over_number": pd.to_numeric(ball_parts["over"], errors="coerce"),
        "ball_in_over": pd.to_numeric(ball_parts["ball"], errors="coerce"),
        "delivery_number": df.groupby(["match_id", "innings"]).cumcount()+1,
        "batter": df["striker"].fillna(""), "non_striker": df["non_striker"].fillna(""),
        "bowler": df["bowler"].fillna(""),
        "runs_batter": pd.to_numeric(df["runs_off_bat"], errors="coerce").fillna(0),
        "extras": pd.to_numeric(df["extras"], errors="coerce").fillna(0),
        "wide": pd.to_numeric(df.get("wides", 0), errors="coerce").fillna(0),
        "noball": pd.to_numeric(df.get("noballs", 0), errors="coerce").fillna(0),
        "bye": pd.to_numeric(df.get("byes", 0), errors="coerce").fillna(0),
        "legbye": pd.to_numeric(df.get("legbyes", 0), errors="coerce").fillna(0),
        "penalty": pd.to_numeric(df.get("penalty", 0), errors="coerce").fillna(0),
        "wicket_type": df.get("wicket_type", pd.Series("", index=df.index)).fillna(""),
        "dismissed_player": df.get("player_dismissed", pd.Series("", index=df.index)).fillna(""),
        "fielder": "", "source_name": "IPL 2026 community CSV",
        "data_status": "COMMUNITY_CSV_UNVERIFIED",
        "source_team_score": df.get("team_score", pd.Series("", index=df.index)).fillna("").astype(str)
    })
    out["runs_total"] = out["runs_batter"] + out["extras"]
    second_type = df.get("other_wicket_type", pd.Series("", index=df.index)).fillna("").astype(str)
    second_player = df.get("other_player_dismissed", pd.Series("", index=df.index)).fillna("").astype(str)
    has_first = out["wicket_type"].astype(str).str.strip().ne("")
    has_second = second_type.str.strip().ne("")
    out["wicket_type"] = out["wicket_type"].astype(str).where(~has_second, out["wicket_type"].astype(str) + "|" + second_type)
    out["dismissed_player"] = out["dismissed_player"].where(~has_second, out["dismissed_player"] + "|" + second_player)
    out["wicket_flag"] = has_first.astype(int) + has_second.astype(int)
    return out

def build_aggregates(deliveries: pd.DataFrame):
    d = deliveries.copy()
    numeric = ["runs_batter","runs_total","extras","wide","noball","bye","legbye","wicket_flag","over_number"]
    for col in numeric:
        d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0)
    d["is_rcb_batting"] = d["batting_team"].map(is_rcb)
    d["is_rcb_bowling"] = d["bowling_team"].map(is_rcb)
    d["phase"] = pd.cut(d["over_number"], [-1,5,14,19], labels=["Powerplay","Middle","Death"]).astype("string").fillna("Other")
    # Ball faced excludes wides; no-balls count as balls faced in batting scorecards.
    bat = d[d.is_rcb_batting].copy()
    bat["ball_faced"] = (bat["wide"] == 0).astype(int)
    bat["four"] = (bat.runs_batter == 4).astype(int)
    bat["six"] = (bat.runs_batter == 6).astype(int)
    batting = bat.groupby(["season","match_id","innings","batter"], dropna=False).agg(
        runs=("runs_batter","sum"), balls_faced=("ball_faced","sum"),
        fours=("four","sum"), sixes=("six","sum")
    ).reset_index()
    batting["strike_rate"] = (100*batting.runs/batting.balls_faced.replace(0, pd.NA)).round(2)
    # Bowler runs exclude byes and leg-byes. Bowler wickets exclude run outs and other non-bowler dismissals.
    bowl = d[d.is_rcb_bowling].copy()
    bowl["legal_ball"] = ((bowl.wide == 0) & (bowl.noball == 0)).astype(int)
    bowl["bowler_runs"] = bowl.runs_total - bowl.bye - bowl.legbye
    valid_wickets = {"bowled","caught","caught and bowled","lbw","stumped","hit wicket"}
    bowl["bowler_wicket"] = bowl.wicket_type.astype(str).str.lower().str.split("|").apply(lambda kinds: sum(k in valid_wickets for k in kinds))
    bowling = bowl.groupby(["season","match_id","innings","bowler"], dropna=False).agg(
        legal_balls=("legal_ball","sum"), runs_conceded=("bowler_runs","sum"),
        wickets=("bowler_wicket","sum")
    ).reset_index()
    bowling["overs"] = (bowling.legal_balls//6).astype(int).astype(str)+"."+(bowling.legal_balls%6).astype(int).astype(str)
    bowling["economy"] = (6*bowling.runs_conceded/bowling.legal_balls.replace(0, pd.NA)).round(2)
    team = d.groupby(["season","match_id","match_date","venue","innings","batting_team","bowling_team"], dropna=False).agg(
        total_runs=("runs_total","sum"), wickets=("wicket_flag","sum"),
        delivery_rows=("runs_total","size"), legal_balls=("wide", lambda s: 0)
    ).reset_index()
    # Legal balls are deliveries excluding wides and no-balls, not row count.
    legal = d.assign(legal=((d.wide == 0) & (d.noball == 0)).astype(int)).groupby(
        ["season","match_id","innings","batting_team","bowling_team"], dropna=False
    )["legal"].sum().reset_index(name="legal_balls_calc")
    team = team.drop(columns=["legal_balls"]).merge(legal, on=["season","match_id","innings","batting_team","bowling_team"], how="left")
    team = team.rename(columns={"legal_balls_calc":"legal_balls"})
    team["overs"] = (team.legal_balls//6).astype(int).astype(str)+"."+(team.legal_balls%6).astype(int).astype(str)
    team["run_rate"] = (6*team.total_runs/team.legal_balls.replace(0, pd.NA)).round(2)
    wickets = d[d.wicket_flag > 0][["season","match_id","match_date","innings","over_number","ball_in_over","batter","dismissed_player","wicket_type","fielder","source_name","data_status"]].copy()
    return batting, bowling, team, wickets

def build_validation(deliveries: pd.DataFrame, team_innings: pd.DataFrame, partnerships: pd.DataFrame):
    """Structural checks only; these do not constitute official scorecard verification."""
    rows = []
    for season, group in deliveries.groupby("season"):
        checks = [
            ("duplicate_delivery_keys", int(group.duplicated(["match_id","innings","delivery_number"]).sum()), 0),
            ("negative_runs", int((pd.to_numeric(group.runs_total, errors="coerce") < 0).sum()), 0),
            ("missing_match_id", int(group.match_id.isna().sum()), 0),
        ]
        for name, value, expected in checks:
            rows.append({"season": int(season), "check": name, "value": value,
                         "expected": expected, "status": "PASS" if value == expected else "REVIEW"})
    for season, group in team_innings.groupby("season"):
        rows.append({"season": int(season), "check": "innings_totals_derived",
                     "value": int(len(group)), "expected": "delivery-row aggregation",
                     "status": "PASS" if group.total_runs.notna().all() else "REVIEW"})

    # Reconcile RCB partnership totals to RCB team-innings totals.
    rcb_innings = team_innings[team_innings.batting_team.map(is_rcb)].copy()
    if not rcb_innings.empty:
        partner_totals = partnerships.groupby(["season", "match_id", "innings"], dropna=False).agg(partnership_runs=("runs", "sum")).reset_index()
        comparison = rcb_innings.merge(partner_totals, on=["season", "match_id", "innings"], how="left")
        comparison["partnership_runs"] = comparison["partnership_runs"].fillna(-1)
        matched = comparison.total_runs == comparison.partnership_runs
        for season, group in comparison.assign(_matched=matched).groupby("season"):
            rows.append({"season": int(season), "check": "partnership_runs_match_innings_total", "value": int(group._matched.sum()), "expected": int(len(group)), "status": "PASS" if bool(group._matched.all()) else "REVIEW"})
    for season, group in partnerships.groupby("season"):
        review_count = int(group.continuity_status.ne("OK").sum())
        rows.append({"season": int(season), "check": "partnership_pair_continuity_review_count", "value": review_count, "expected": 0, "status": "PASS" if review_count == 0 else "REVIEW"})
    # Reconcile the final cumulative source score in each 2026 innings with
    # totals independently re-derived from the delivery rows. tail(1) preserves
    # the original CSV row order, which matters for repeated over.ball labels.
    if "source_team_score" in deliveries.columns:
        source = deliveries[deliveries.season == 2026].copy()
        if not source.empty:
            source["source_team_score"] = source.source_team_score.fillna("").astype(str).str.strip()
            final_rows = source.groupby(
                ["match_id", "innings", "batting_team"], sort=False, dropna=False
            ).tail(1).copy()
            final_rows["parsed_runs"] = pd.to_numeric(
                final_rows.source_team_score.str.extract(r"^(\d+)/(\d+)$")[0],
                errors="coerce"
            )
            final_rows["parsed_wickets"] = pd.to_numeric(
                final_rows.source_team_score.str.extract(r"^(\d+)/(\d+)$")[1],
                errors="coerce"
            )
            derived = source.groupby(
                ["match_id", "innings", "batting_team"], sort=False, dropna=False
            ).agg(
                derived_runs=("runs_total", "sum"),
                derived_wickets=("wicket_flag", "sum")
            ).reset_index()
            compare = final_rows.merge(
                derived, on=["match_id", "innings", "batting_team"], how="left"
            )
            parse_ok = compare.parsed_runs.notna() & compare.parsed_wickets.notna()
            score_ok = (
                parse_ok
                & (compare.parsed_runs == compare.derived_runs)
                & (compare.parsed_wickets == compare.derived_wickets)
            )
            rows.append({
                "season": 2026, "check": "source_cumulative_score_reconciliation",
                "value": int(score_ok.sum()),
                "expected": int(len(compare)),
                "status": "PASS" if bool(score_ok.all()) else "REVIEW"
            })
            rows.append({
                "season": 2026, "check": "source_cumulative_score_unparsed",
                "value": int((~parse_ok).sum()),
                "expected": 0,
                "status": "PASS" if bool(parse_ok.all()) else "REVIEW"
            })
    return pd.DataFrame(rows)



def build_dimensions(deliveries: pd.DataFrame):
    """Create conformed player/team dimensions; names are source labels, not alias-resolved identities."""
    player_rows = []
    player_cols = ["batter", "non_striker", "bowler", "dismissed_player"]
    for col in player_cols:
        if col not in deliveries.columns:
            continue
        values = deliveries[col].fillna("").astype(str)
        if col == "dismissed_player":
            values = values.str.split("|").explode()
        for name in values:
            name = str(name).strip()
            if name:
                player_rows.append({"player_name": name, "role_seen": col})
    players = pd.DataFrame(player_rows).drop_duplicates()
    if players.empty:
        players = pd.DataFrame(columns=["player_name", "player_id", "roles_observed"])
    else:
        roles = players.groupby("player_name")["role_seen"].agg(lambda x: "|".join(sorted(set(x))))
        players = roles.reset_index(name="roles_observed").sort_values("player_name").reset_index(drop=True)
        players.insert(0, "player_id", ["P" + str(i).zfill(4) for i in range(1, len(players)+1)])

    team_names = sorted(set(deliveries.batting_team.dropna().astype(str)) |
                        set(deliveries.bowling_team.dropna().astype(str)))
    teams = pd.DataFrame({"team_id": ["T" + str(i).zfill(3) for i in range(1, len(team_names)+1)],
                          "team_name": team_names})
    return players, teams


def build_partnerships(deliveries: pd.DataFrame):
    """Derive RCB batting stands from delivery sequence; flag pair changes without a wicket."""
    rows = []
    d = deliveries[deliveries.batting_team.map(is_rcb)].copy()
    for keys, group in d.groupby(["season", "match_id", "innings", "batting_team", "bowling_team"],
                                 sort=False, dropna=False):
        group = group.sort_values("delivery_number", kind="stable")
        stand_no = 0
        current_pair = None
        runs = balls = legal = wickets = 0
        start_delivery = None
        continuity = "OK"
        last_delivery = None
        for row in group.itertuples(index=False):
            pair = tuple(sorted([str(row.batter), str(row.non_striker)]))
            if current_pair is None:
                stand_no += 1
                current_pair = pair
                start_delivery = int(row.delivery_number)
                runs = balls = legal = wickets = 0
            elif pair != current_pair:
                rows.append({"season": int(keys[0]), "match_id": keys[1], "innings": int(keys[2]),
                             "batting_team": keys[3], "bowling_team": keys[4],
                             "partnership_number": stand_no, "batter_1": current_pair[0],
                             "batter_2": current_pair[1], "runs": runs, "delivery_rows": balls,
                             "legal_balls": legal, "wickets_lost": wickets,
                             "start_delivery": start_delivery, "end_delivery": last_delivery,
                             "continuity_status": "REVIEW_PAIR_CHANGED_WITHOUT_WICKET"})
                stand_no += 1
                current_pair = pair
                start_delivery = int(row.delivery_number)
                runs = balls = legal = wickets = 0
                continuity = "REVIEW_PAIR_CHANGED_WITHOUT_WICKET"
            runs += int(row.runs_total or 0)
            balls += 1
            legal += int((int(row.wide or 0) == 0) and (int(row.noball or 0) == 0))
            wickets += int(row.wicket_flag or 0)
            last_delivery = int(row.delivery_number)
            if int(row.wicket_flag or 0) > 0:
                rows.append({"season": int(keys[0]), "match_id": keys[1], "innings": int(keys[2]),
                             "batting_team": keys[3], "bowling_team": keys[4],
                             "partnership_number": stand_no, "batter_1": current_pair[0],
                             "batter_2": current_pair[1], "runs": runs, "delivery_rows": balls,
                             "legal_balls": legal, "wickets_lost": wickets,
                             "start_delivery": start_delivery, "end_delivery": last_delivery,
                             "continuity_status": continuity})
                current_pair = None
                continuity = "OK"
        if current_pair is not None:
            rows.append({"season": int(keys[0]), "match_id": keys[1], "innings": int(keys[2]),
                         "batting_team": keys[3], "bowling_team": keys[4],
                         "partnership_number": stand_no, "batter_1": current_pair[0],
                         "batter_2": current_pair[1], "runs": runs, "delivery_rows": balls,
                         "legal_balls": legal, "wickets_lost": wickets,
                         "start_delivery": start_delivery, "end_delivery": last_delivery,
                         "continuity_status": continuity})
    return pd.DataFrame(rows)

def main():
    print("Downloading Cricsheet IPL JSON...")
    d25, m25 = parse_cricsheet(get(CRICSHEET))
    print(f"Cricsheet RCB deliveries: {len(d25):,}; matches: {len(m25):,}")
    print("Downloading 2026 community CSV...")
    d26 = parse_2026_csv(get(CSV_2026))
    d26 = d26[d26.batting_team.map(is_rcb) | d26.bowling_team.map(is_rcb)].copy()
    print(f"2026 RCB deliveries: {len(d26):,}")
    d = pd.concat([d25, d26], ignore_index=True, sort=False)
    d["is_rcb_batting"] = d.batting_team.map(is_rcb)
    d["is_rcb_bowling"] = d.bowling_team.map(is_rcb)
    d["phase"] = pd.cut(pd.to_numeric(d.over_number, errors="coerce"), [-1,5,14,19],
                        labels=["Powerplay","Middle","Death"]).astype("string").fillna("Other")
    batting, bowling, team, wickets = build_aggregates(d)
    players, teams = build_dimensions(d)
    partnerships = build_partnerships(d)
    d.to_csv(OUT/"FactDelivery_RCB.csv", index=False)
    m25.to_csv(OUT/"DimMatch_2025.csv", index=False)
    m26 = d26.groupby("match_id", dropna=False).agg(
        season=("season","first"), match_date=("match_date","first"), venue=("venue","first"),
        teams=("batting_team", lambda x: "|".join(sorted(set(x.dropna().astype(str))))),
        source_name=("source_name","first"), data_status=("data_status","first")
    ).reset_index()
    m26.to_csv(OUT/"DimMatch_2026_community.csv", index=False)
    batting.to_csv(OUT/"FactBattingInnings_RCB.csv", index=False)
    bowling.to_csv(OUT/"FactBowlingInnings_RCB.csv", index=False)
    team.to_csv(OUT/"FactTeamInnings_RCB.csv", index=False)
    wickets.to_csv(OUT/"FactWicket_RCB.csv", index=False)
    players.to_csv(OUT/"DimPlayer.csv", index=False)
    teams.to_csv(OUT/"DimTeam.csv", index=False)
    partnerships.to_csv(OUT/"FactPartnership_RCB.csv", index=False)
    quality = pd.DataFrame([
        {"season":2025,"source_name":"Cricsheet IPL JSON","records_loaded":len(d25),"matches_loaded":len(m25),
         "status":"PRIMARY_OPEN_DATA_PARSED","notes":"Reconcile against official scorecards; Cricsheet attribution and license apply."},
        {"season":2026,"source_name":"IPL 2026 community CSV","records_loaded":len(d26),
         "matches_loaded":d26.match_id.nunique(),"status":"COMMUNITY_CSV_UNVERIFIED",
         "notes":"Schema checked against source README; verify each match and innings total against official scorecards."}
    ])
    quality.to_csv(OUT/"DataQuality.csv", index=False)
    build_validation(d, team, partnerships).to_csv(OUT/"ValidationChecks.csv", index=False)
    print("Build complete:", OUT)
    print("NOTE: 2026 is community-sourced and not independently verified. Internal checks do not replace official scorecard verification. Player IDs are build-local source-label keys; alias resolution is not implemented.")

if __name__ == "__main__":
    main()
