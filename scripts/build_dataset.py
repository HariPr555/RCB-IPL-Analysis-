"""Build RCB IPL 2025-2026 analytics tables from Cricsheet JSON and 2026 community CSV.

Run: python -m pip install -r requirements.txt
     python scripts/build_dataset.py

The 2025 source is Cricsheet. The 2026 CSV is community-maintained and remains
COMMUNITY_CSV_UNVERIFIED until independently reconciled with official scorecards.
"""
from __future__ import annotations
import hashlib, io, json, re, time, zipfile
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

def get(url: str, expect_zip: bool = False) -> bytes:
    """Download with browser-like headers and validate payloads (Cricsheet may challenge generic clients)."""
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Accept": "application/zip,application/octet-stream,text/csv,*/*",
        "Referer": "https://cricsheet.org/downloads/"
    }
    last_error = None
# Cricsheet intermittently returns HTTP 415 to automated runners; use
    # a longer backoff so transient edge/CDN responses can recover.
    max_attempts = 5
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, headers=headers, timeout=TIMEOUT)
            response.raise_for_status()
            payload = response.content
            if expect_zip and not payload.startswith(b"PK\x03\x04"):
                preview = payload[:160].decode("utf-8", errors="replace").replace("\n", " ")
                raise RuntimeError(
                    "Cricsheet did not return a ZIP archive (possible anti-bot challenge). "
                    f"HTTP {response.status_code}; content-type={response.headers.get('Content-Type')}; "
                    f"body preview={preview!r}"
                )
            return payload
        except Exception as exc:
            last_error = exc
            if attempt < max_attempts:
                delay = min(30, attempt * 5)
                print(f"Download attempt {attempt}/{max_attempts} failed: {exc}. Retrying in {delay}s...")
                time.sleep(delay)
    raise RuntimeError(f"Download failed after {max_attempts} attempts for {url}: {last_error}") from last_error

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
                        actual_delivery_source_available = "actual_delivery" in delivery
                        actual_delivery = str(delivery.get("actual_delivery", f"{over_no}.{ball_idx}"))
                        actual_ball_match = re.search(r"\.(\d+)$", actual_delivery)
                        actual_ball = int(actual_ball_match.group(1)) if actual_ball_match else ball_idx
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
                            "ball_in_over": actual_ball, "actual_delivery": actual_delivery, "actual_delivery_source_available": actual_delivery_source_available, "delivery_number": sequence,
                            "batter": delivery.get("batter", ""), "non_striker": delivery.get("non_striker", ""),
                            "bowler": delivery.get("bowler", ""), "runs_batter": int(runs.get("batter", 0)),
                            "non_boundary": bool(runs.get("non_boundary", False)), "non_boundary_available": True,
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
        "actual_delivery": df["ball"].fillna("").astype(str),
        "actual_delivery_source_available": True,
        "delivery_number": df.groupby(["match_id", "innings"]).cumcount()+1,
        "batter": df["striker"].fillna(""), "non_striker": df["non_striker"].fillna(""),
        "bowler": df["bowler"].fillna(""),
        "runs_batter": pd.to_numeric(df["runs_off_bat"], errors="coerce").fillna(0),
        "non_boundary": (
            df["non_boundary"].fillna(False).astype(str).str.lower().isin(["true", "1", "yes"])
            if "non_boundary" in df.columns else pd.Series(pd.NA, index=df.index, dtype="boolean")
        ),
        "non_boundary_available": "non_boundary" in df.columns,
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
    batting = bat.groupby(["season","match_id","innings","batting_team","bowling_team","batter"], dropna=False).agg(
        runs=("runs_batter","sum"), balls_faced=("ball_faced","sum"),
        fours=("four","sum"), sixes=("six","sum")
    ).reset_index()
    batting["strike_rate"] = (100*batting.runs/batting.balls_faced.replace(0, pd.NA)).round(2)
    # Bowler runs exclude byes and leg-byes. Bowler wickets exclude run outs and other non-bowler dismissals.
    bowl = d[d.is_rcb_bowling].copy()
    bowl["legal_ball"] = ((bowl.wide == 0) & (bowl.noball == 0)).astype(int)
    bowl["bowler_runs"] = bowl.runs_total - bowl.bye - bowl.legbye - bowl.penalty
    valid_wickets = {"bowled","caught","caught and bowled","lbw","stumped","hit wicket"}
    bowl["bowler_wicket"] = bowl.wicket_type.astype(str).str.lower().str.split("|").apply(lambda kinds: sum(k in valid_wickets for k in kinds))
    bowling = bowl.groupby(["season","match_id","innings","batting_team","bowling_team","bowler"], dropna=False).agg(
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
    wicket_rows = []
    for row in d[d.wicket_flag > 0].itertuples(index=False):
        dismissed = [name for name in str(row.dismissed_player or "").split("|") if name]
        kinds = [kind for kind in str(row.wicket_type or "").split("|") if kind]
        event_count = max(int(row.wicket_flag or 0), len(dismissed), len(kinds), 1)
        for event_no in range(event_count):
            wicket_rows.append({
                "season": row.season, "match_id": row.match_id, "match_date": row.match_date,
                "innings": row.innings, "batting_team": row.batting_team, "bowling_team": row.bowling_team,
                "over_number": row.over_number, "ball_in_over": row.ball_in_over,
                "delivery_number": row.delivery_number, "wicket_number_on_delivery": event_no + 1,
                "batter": row.batter, "dismissed_player": dismissed[event_no] if event_no < len(dismissed) else "",
                "wicket_type": kinds[event_no] if event_no < len(kinds) else "",
                "fielder": row.fielder, "source_name": row.source_name, "data_status": row.data_status
            })
    wickets = pd.DataFrame(wicket_rows)
    return batting, bowling, team, wickets

def build_validation(deliveries: pd.DataFrame, team_innings: pd.DataFrame, partnerships: pd.DataFrame, batting: pd.DataFrame, bowling: pd.DataFrame, wickets: pd.DataFrame, players: pd.DataFrame, teams: pd.DataFrame, dim_match: pd.DataFrame):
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

    # Reconcile derived player aggregates back to the underlying delivery rows.
    for season, group in deliveries.groupby("season"):
        rcb_bat = group[group.is_rcb_batting]
        rcb_bowl = group[group.is_rcb_bowling]
        bat_group = batting[batting.season == season]
        bowl_group = bowling[bowling.season == season]
        wicket_group = wickets[wickets.season == season]
        comparisons = [
            ("batting_runs_reconciliation", int(bat_group.runs.sum()), int(rcb_bat.runs_batter.sum())),
            ("batting_balls_faced_reconciliation", int(bat_group.balls_faced.sum()), int((rcb_bat.wide == 0).sum())),
            ("bowling_runs_conceded_reconciliation", int(bowl_group.runs_conceded.sum()), int((rcb_bowl.runs_total - rcb_bowl.bye - rcb_bowl.legbye - rcb_bowl.penalty).sum())),
            ("bowling_legal_balls_reconciliation", int(bowl_group.legal_balls.sum()), int(((rcb_bowl.wide == 0) & (rcb_bowl.noball == 0)).sum())),
            ("bowler_wickets_reconciliation", int(bowl_group.wickets.sum()), int(rcb_bowl.bowler_wicket.sum())),
            ("wicket_event_rows_reconciliation", int(len(wicket_group)), int(group.wicket_flag.sum()))
        ]
        for check_name, actual, expected in comparisons:
            rows.append({
                "season": int(season), "check": check_name, "value": actual,
                "expected": expected, "status": "PASS" if actual == expected else "REVIEW"
            })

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
    # Validate foreign keys and dimension key uniqueness before Power BI import.
    for season, group in deliveries.groupby("season"):
        checks = [
            ("missing_delivery_player_keys", int(group[["batter_id","non_striker_id","bowler_id"]].isna().sum().sum()), 0),
            ("missing_delivery_team_keys", int(group[["batting_team_id","bowling_team_id"]].isna().sum().sum()), 0),
            ("missing_delivery_match_keys", int(group.match_key.isna().sum()), 0),
            ("missing_batting_fact_player_keys", int(batting[batting.season == season].player_id.isna().sum()), 0),
            ("missing_bowling_fact_player_keys", int(bowling[bowling.season == season].player_id.isna().sum()), 0),
            ("missing_wicket_fact_player_keys", int(wickets[wickets.season == season][["batter_id","dismissed_player_id"]].isna().sum().sum()), 0),
            ("missing_partnership_player_keys", int(partnerships[partnerships.season == season][["batter_1_id","batter_2_id"]].isna().sum().sum()), 0),
            ("missing_team_fact_keys", int(team_innings[team_innings.season == season][["batting_team_id","bowling_team_id"]].isna().sum().sum()), 0)
        ]
        for name, value, expected in checks:
            rows.append({"season": int(season), "check": name, "value": value,
                         "expected": expected, "status": "PASS" if value == expected else "REVIEW"})
    for name, frame, key in [
        ("duplicate_player_dimension_keys", players, "player_id"),
        ("duplicate_team_dimension_keys", teams, "team_id"),
        ("duplicate_match_dimension_keys", dim_match, "match_key")
    ]:
        value = int(frame[key].duplicated().sum())
        rows.append({"season": "ALL", "check": name, "value": value,
                     "expected": 0, "status": "PASS" if value == 0 else "REVIEW"})
    return pd.DataFrame(rows)



def norm_name(value):
    return re.sub(r"\\s+", " ", str(value or "").strip()).casefold()


def apply_player_aliases(deliveries: pd.DataFrame):
    """Preserve raw source labels and apply only explicit, reviewable alias mappings."""
    alias_path = ROOT / "data" / "mappings" / "player_aliases.csv"
    aliases = pd.read_csv(alias_path).fillna("")
    alias_map = {
        norm_name(row.source_player_name): str(row.canonical_player_name).strip()
        for row in aliases.itertuples(index=False)
        if str(row.source_player_name).strip() and str(row.canonical_player_name).strip()
    }
    d = deliveries.copy()
    for col in ["batter", "non_striker", "bowler"]:
        d[col + "_source"] = d[col].fillna("").astype(str)
        d[col] = d[col + "_source"].map(lambda name: alias_map.get(norm_name(name), name))
    d["dismissed_player_source"] = d["dismissed_player"].fillna("").astype(str)
    d["dismissed_player"] = d["dismissed_player_source"].map(
        lambda names: "|".join(alias_map.get(norm_name(name), name) for name in str(names).split("|") if name)
    )
    return d, alias_map


def build_dimensions(deliveries: pd.DataFrame, alias_map: dict):
    """Create stable player/team dimensions; only explicit aliases are merged."""
    role_rows = []
    source_to_canonical = {}
    for source_col, canonical_col, role in [
        ("batter_source", "batter", "batter"),
        ("non_striker_source", "non_striker", "non_striker"),
        ("bowler_source", "bowler", "bowler"),
        ("dismissed_player_source", "dismissed_player", "dismissed_player")
    ]:
        for source_value, canonical_value in zip(deliveries[source_col].fillna(""), deliveries[canonical_col].fillna("")):
            source_names = str(source_value).split("|") if role == "dismissed_player" else [str(source_value)]
            canonical_names = str(canonical_value).split("|") if role == "dismissed_player" else [str(canonical_value)]
            for source_name, canonical_name in zip(source_names, canonical_names):
                source_name, canonical_name = source_name.strip(), canonical_name.strip()
                if source_name and canonical_name:
                    source_to_canonical[source_name] = canonical_name
                    role_rows.append({"player_name": canonical_name, "role_seen": role, "source_name": source_name})
    role_df = pd.DataFrame(role_rows)
    if role_df.empty:
        players = pd.DataFrame(columns=["player_id", "player_name", "source_player_names", "roles_observed"])
    else:
        players = role_df.groupby("player_name").agg(
            source_player_names=("source_name", lambda x: "|".join(sorted(set(x)))),
            roles_observed=("role_seen", lambda x: "|".join(sorted(set(x))))
        ).reset_index().sort_values("player_name")
        players.insert(0, "player_id", players.player_name.map(
            lambda name: "PLR_" + hashlib.sha1(norm_name(name).encode("utf-8")).hexdigest()[:12].upper()
        ))
    alias_review = pd.DataFrame([
        {
            "source_player_name": source_name,
            "canonical_player_name": canonical_name,
            "mapping_status": "MANUAL_CONFIRMED" if norm_name(source_name) in alias_map else "UNMAPPED_REVIEW",
            "notes": "Explicit mapping in data/mappings/player_aliases.csv" if norm_name(source_name) in alias_map else "Retained as source label; do not merge without evidence"
        }
        for source_name, canonical_name in sorted(source_to_canonical.items())
    ])
    team_names = sorted(set(deliveries.batting_team.dropna().astype(str)) |
                        set(deliveries.bowling_team.dropna().astype(str)))
    teams = pd.DataFrame({
        "team_id": ["TEAM_" + hashlib.sha1(norm_name(name).encode("utf-8")).hexdigest()[:10].upper() for name in team_names],
        "team_name": team_names
    })
    return players, teams, alias_review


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
    d25, m25 = parse_cricsheet(get(CRICSHEET, expect_zip=True))
    print(f"Cricsheet RCB deliveries: {len(d25):,}; matches: {len(m25):,}")
    print("Downloading 2026 community CSV...")
    d26 = parse_2026_csv(get(CSV_2026))
    d26 = d26[d26.batting_team.map(is_rcb) | d26.bowling_team.map(is_rcb)].copy()
    print(f"2026 RCB deliveries: {len(d26):,}")

    d = pd.concat([d25, d26], ignore_index=True, sort=False)
    d, alias_map = apply_player_aliases(d)
    players, teams, alias_review = build_dimensions(d, alias_map)
    player_id_map = dict(zip(players.player_name, players.player_id))
    team_id_map = dict(zip(teams.team_name, teams.team_id))

    d["batter_id"] = d.batter.map(player_id_map)
    d["non_striker_id"] = d.non_striker.map(player_id_map)
    d["bowler_id"] = d.bowler.map(player_id_map)
    d["batting_team_id"] = d.batting_team.map(team_id_map)
    d["bowling_team_id"] = d.bowling_team.map(team_id_map)
    d["match_key"] = d.season.astype(str) + "-" + d.match_id.astype(str)
    d["is_rcb_batting"] = d.batting_team.map(is_rcb)
    d["is_rcb_bowling"] = d.bowling_team.map(is_rcb)
    d["phase"] = pd.cut(pd.to_numeric(d.over_number, errors="coerce"), [-1,5,14,19],
                        labels=["Powerplay","Middle","Death"]).astype("string").fillna("Other")
    valid_wickets = {"bowled","caught","caught and bowled","lbw","stumped","hit wicket"}
    d["bowler_wicket"] = d.wicket_type.fillna("").astype(str).map(
        lambda value: sum(kind.strip().lower() in valid_wickets for kind in value.split("|"))
    )

    batting, bowling, team, wickets = build_aggregates(d)
    partnerships = build_partnerships(d)
    batting["player_id"] = batting.batter.map(player_id_map)
    bowling["player_id"] = bowling.bowler.map(player_id_map)
    wickets["dismissed_player_id"] = wickets.dismissed_player.map(player_id_map)
    wickets["batter_id"] = wickets.batter.map(player_id_map)
    partnerships["batter_1_id"] = partnerships.batter_1.map(player_id_map)
    partnerships["batter_2_id"] = partnerships.batter_2.map(player_id_map)
    for frame in [batting, bowling, wickets, partnerships]:
        if "batting_team" in frame.columns:
            frame["batting_team_id"] = frame.batting_team.map(team_id_map)
        if "bowling_team" in frame.columns:
            frame["bowling_team_id"] = frame.bowling_team.map(team_id_map)
    team["batting_team_id"] = team.batting_team.map(team_id_map)
    team["bowling_team_id"] = team.bowling_team.map(team_id_map)

    # Conformed match key across both source formats and a shared calendar dimension.
    m25_out = m25.copy()
    m25_out["match_key"] = m25_out.season.astype(str) + "-" + m25_out.match_id.astype(str)
    m26 = d26.groupby("match_id", dropna=False).agg(
        season=("season","first"), match_date=("match_date","first"), venue=("venue","first"),
        teams_observed=("batting_team", lambda x: "|".join(sorted(set(x.dropna().astype(str))))),
        source_name=("source_name","first"), data_status=("data_status","first")
    ).reset_index()
    m26["match_key"] = m26.season.astype(str) + "-" + m26.match_id.astype(str)
    for col in ["city","team1","team2","toss_winner","toss_decision","winner","result_type","result_margin","player_of_match"]:
        if col not in m26.columns:
            m26[col] = ""
    if "teams_observed" not in m25_out.columns:
        m25_out["teams_observed"] = m25_out.team1.astype(str) + "|" + m25_out.team2.astype(str)
    match_cols = ["match_key","season","match_id","match_date","venue","city","team1","team2",
                  "teams_observed","toss_winner","toss_decision","winner","result_type","result_margin",
                  "player_of_match","source_name","data_status"]
    for col in match_cols:
        if col not in m25_out.columns:
            m25_out[col] = ""
        if col not in m26.columns:
            m26[col] = ""
    dim_match = pd.concat([m25_out[match_cols], m26[match_cols]], ignore_index=True, sort=False)
    parsed_dates = pd.to_datetime(dim_match.match_date, errors="coerce")
    dim_match["date_key"] = parsed_dates.dt.strftime("%Y%m%d")
    date_frame = pd.DataFrame({"full_date": parsed_dates.dropna().dt.normalize().drop_duplicates()})
    date_frame["date_key"] = date_frame.full_date.dt.strftime("%Y%m%d")
    date_frame["year"] = date_frame.full_date.dt.year
    date_frame["month_number"] = date_frame.full_date.dt.month
    date_frame["month_name"] = date_frame.full_date.dt.month_name()
    date_frame["quarter"] = "Q" + date_frame.full_date.dt.quarter.astype(str)
    date_frame["day"] = date_frame.full_date.dt.day
    date_frame["weekday"] = date_frame.full_date.dt.day_name()
    date_frame["is_weekend"] = date_frame.full_date.dt.dayofweek >= 5
    date_frame["full_date"] = date_frame.full_date.dt.strftime("%Y-%m-%d")
    dim_match["date_key"] = dim_match.date_key.fillna("")
    date_frame = date_frame.sort_values("full_date").reset_index(drop=True)

    match_lookup = dim_match[["season","match_id","match_key","date_key"]].drop_duplicates()
    def attach_match_keys(frame):
        if frame.empty:
            frame["match_key"] = pd.Series(dtype="object")
            frame["date_key"] = pd.Series(dtype="object")
            return frame
        out = frame.merge(match_lookup, on=["season","match_id"], how="left")
        return out

    d["date_key"] = pd.to_datetime(d.match_date, errors="coerce").dt.strftime("%Y%m%d").fillna("")
    batting = attach_match_keys(batting)
    bowling = attach_match_keys(bowling)
    team = attach_match_keys(team)
    wickets = attach_match_keys(wickets)
    partnerships = attach_match_keys(partnerships)

    d.to_csv(OUT/"FactDelivery_RCB.csv", index=False)
    m25_out.to_csv(OUT/"DimMatch_2025.csv", index=False)
    m26.to_csv(OUT/"DimMatch_2026_community.csv", index=False)
    dim_match.to_csv(OUT/"DimMatch_RCB.csv", index=False)
    date_frame.to_csv(OUT/"DimDate.csv", index=False)
    batting.to_csv(OUT/"FactBattingInnings_RCB.csv", index=False)
    bowling.to_csv(OUT/"FactBowlingInnings_RCB.csv", index=False)
    team.to_csv(OUT/"FactTeamInnings_RCB.csv", index=False)
    wickets.to_csv(OUT/"FactWicket_RCB.csv", index=False)
    players.to_csv(OUT/"DimPlayer.csv", index=False)
    alias_review.to_csv(OUT/"PlayerAliasReview.csv", index=False)
    teams.to_csv(OUT/"DimTeam.csv", index=False)
    partnerships.to_csv(OUT/"FactPartnership_RCB.csv", index=False)

    quality = pd.DataFrame([
        {"season":2025,"source_name":"Cricsheet IPL JSON","records_loaded":len(d25),"matches_loaded":len(m25),
         "status":"PRIMARY_OPEN_DATA_PARSED","notes":"Reconcile against official scorecards; Cricsheet attribution and license apply."},
        {"season":2026,"source_name":"IPL 2026 community CSV","records_loaded":len(d26),
         "matches_loaded":d26.match_id.nunique(),"status":"COMMUNITY_CSV_UNVERIFIED",
         "notes":"Schema and cumulative innings scores reconciled internally; independent official scorecard verification remains outstanding."}
    ])
    quality.to_csv(OUT/"DataQuality.csv", index=False)

    availability_rows = []
    for season, group in d.groupby("season"):
        match_group = dim_match[dim_match.season == season]
        wicket_group = wickets[wickets.season == season]
        delivery_total = len(group)
        specs = [
            ("actual_delivery_label", int(group.actual_delivery_source_available.sum()), delivery_total, "delivery", "Source delivery label; delivery_number preserves unique row sequence."),
            ("non_boundary_flag", int(group.non_boundary_available.sum()), delivery_total, "delivery", "Unavailable in the 2026 community source; boundary metrics exclude those rows."),
            ("fielder_name", int(wicket_group.fielder.fillna("").astype(str).str.strip().ne("").sum()), len(wicket_group), "wicket_event", "Sparse event-level field; populated where a fielder is identified."),
            ("cumulative_team_score", int(group.source_team_score.fillna("").astype(str).str.strip().ne("").sum()), delivery_total, "delivery", "Source cumulative innings score string."),
            ("match_winner", int(match_group.winner.fillna("").astype(str).str.strip().ne("").sum()), len(match_group), "match", "Match result metadata from the source."),
            ("ball_speed", 0, 1, "source_capability", "Not present in the selected ball-by-ball sources."),
            ("wagon_wheel", 0, 1, "source_capability", "Not present in the selected ball-by-ball sources."),
            ("pitch_map", 0, 1, "source_capability", "Not present in the selected ball-by-ball sources."),
            ("fielding_coordinates", 0, 1, "source_capability", "Not present in the selected ball-by-ball sources.")
        ]
        for field_name, available, denominator, grain, notes in specs:
            if available == 0:
                status = "UNAVAILABLE"
            elif available == denominator:
                status = "AVAILABLE"
            else:
                status = "PARTIAL_EVENT_FIELD" if grain == "wicket_event" else "PARTIAL"
            availability_rows.append({
                "season": int(season), "field_name": field_name, "record_grain": grain,
                "records_total": int(denominator), "records_available": available,
                "coverage_pct": round(100 * available / denominator, 2) if denominator else 0,
                "availability_status": status, "notes": notes
            })
    pd.DataFrame(availability_rows).to_csv(OUT/"FieldAvailability.csv", index=False)

    match_status = dim_match[["match_key","source_name","data_status"]].drop_duplicates()
    scorecard_template = team.merge(match_status, on="match_key", how="left")
    scorecard_template = scorecard_template.rename(columns={
        "total_runs": "source_total_runs", "wickets": "source_wickets",
        "legal_balls": "source_legal_balls", "run_rate": "source_run_rate"
    })
    scorecard_template["official_total_runs"] = ""
    scorecard_template["official_wickets"] = ""
    scorecard_template["official_scorecard_url"] = ""
    scorecard_template["review_status"] = "PENDING_OFFICIAL_SCORECARD"
    scorecard_template["review_notes"] = ""
    scorecard_template.to_csv(OUT/"ScorecardReconciliation.csv", index=False)

    bat_review = batting.rename(columns={
        "batter": "player_name", "runs": "source_runs", "balls_faced": "source_balls"
    }).copy()
    bat_review["role"] = "BATTER"
    bat_review["source_wickets"] = ""
    bowl_review = bowling.rename(columns={
        "bowler": "player_name", "runs_conceded": "source_runs",
        "legal_balls": "source_balls", "wickets": "source_wickets"
    }).copy()
    bowl_review["role"] = "BOWLER"
    player_review = pd.concat([bat_review, bowl_review], ignore_index=True, sort=False)
    player_review = player_review.merge(match_status, on="match_key", how="left")
    for col in ["official_runs","official_balls","official_wickets","official_scorecard_url"]:
        player_review[col] = ""
    player_review["review_status"] = "PENDING_OFFICIAL_SCORECARD"
    player_review["review_notes"] = ""
    player_review.to_csv(OUT/"PlayerScorecardReconciliation.csv", index=False)

    build_validation(d, team, partnerships, batting, bowling, wickets, players, teams, dim_match).to_csv(OUT/"ValidationChecks.csv", index=False)
    print("Build complete:", OUT)
    print("NOTE: 2026 remains community-sourced and not independently verified. Player IDs are deterministic from canonical names; only explicit mappings are merged, and unmapped labels remain in PlayerAliasReview.csv.")

if __name__ == "__main__":
    main()
