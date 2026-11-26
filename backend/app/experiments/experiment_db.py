import sqlite3
import json
import csv
import io
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

DB_PATH = Path("data/experiments.db")

class ExperimentDatabase:
    """
    SQLite-backed local persistence engine for search algorithm experiments.
    Stores complete operational telemetry, scenario context, and final routes.
    """
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS experiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    name TEXT,
                    algorithm TEXT NOT NULL,
                    source_node INTEGER NOT NULL,
                    destination_node INTEGER NOT NULL,
                    cost_objective TEXT NOT NULL,
                    weight REAL NOT NULL DEFAULT 1.0,
                    scenario_version INTEGER NOT NULL DEFAULT 0,
                    scenario_preset TEXT,
                    nodes_expanded INTEGER NOT NULL,
                    nodes_generated INTEGER NOT NULL,
                    max_frontier_size INTEGER NOT NULL,
                    execution_time_ms REAL NOT NULL,
                    path_distance_m REAL NOT NULL,
                    path_cost REAL NOT NULL,
                    travel_time_s REAL NOT NULL,
                    solution_found INTEGER NOT NULL,
                    hops_count INTEGER NOT NULL,
                    node_path_json TEXT NOT NULL,
                    edge_path_json TEXT NOT NULL,
                    notes TEXT
                );
            """)
            conn.commit()

    def save_experiment(self, data: Dict[str, Any]) -> int:
        timestamp = data.get("timestamp") or datetime.utcnow().isoformat() + "Z"
        node_path_json = json.dumps(data.get("node_path") or [])
        edge_path_json = json.dumps(data.get("edge_path") or [])

        with self.get_connection() as conn:
            cur = conn.execute("""
                INSERT INTO experiments (
                    timestamp, name, algorithm, source_node, destination_node,
                    cost_objective, weight, scenario_version, scenario_preset,
                    nodes_expanded, nodes_generated, max_frontier_size,
                    execution_time_ms, path_distance_m, path_cost, travel_time_s,
                    solution_found, hops_count, node_path_json, edge_path_json, notes
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                );
            """, (
                timestamp,
                data.get("name") or f"{data.get('algorithm')} ({data.get('source_node')} -> {data.get('destination_node')})",
                data.get("algorithm"),
                int(data.get("source_node")),
                int(data.get("destination_node")),
                data.get("cost_objective"),
                float(data.get("weight", 1.0)),
                int(data.get("scenario_version", 0)),
                data.get("scenario_preset"),
                int(data.get("nodes_expanded", 0)),
                int(data.get("nodes_generated", 0)),
                int(data.get("max_frontier_size", 0)),
                float(data.get("execution_time_ms", 0.0)),
                float(data.get("path_distance_m", 0.0)),
                float(data.get("path_cost", 0.0)),
                float(data.get("travel_time_s", 0.0)),
                1 if data.get("solution_found", True) else 0,
                int(data.get("hops_count", 0)),
                node_path_json,
                edge_path_json,
                data.get("notes")
            ))
            conn.commit()
            return cur.lastrowid

    def list_experiments(self, limit: Any = 100, offset: Any = 0, algorithm: Any = None) -> List[Dict[str, Any]]:
        # Coerce parameters in case called directly in tests
        limit_val = int(limit.default if hasattr(limit, "default") else (limit or 100))
        offset_val = int(offset.default if hasattr(offset, "default") else (offset or 0))
        algo_val = algorithm.default if hasattr(algorithm, "default") else algorithm
        if hasattr(algo_val, "default"):
            algo_val = algo_val.default

        with self.get_connection() as conn:
            if algo_val:
                cur = conn.execute("""
                    SELECT * FROM experiments
                    WHERE UPPER(algorithm) = UPPER(?)
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?;
                """, (str(algo_val), limit_val, offset_val))
            else:
                cur = conn.execute("""
                    SELECT * FROM experiments
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?;
                """, (limit_val, offset_val))

            rows = cur.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                d["solution_found"] = bool(d["solution_found"])
                d["node_path"] = json.loads(d.pop("node_path_json", "[]"))
                d["edge_path"] = json.loads(d.pop("edge_path_json", "[]"))
                results.append(d)
            return results

    def get_experiment(self, exp_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.execute("SELECT * FROM experiments WHERE id = ?;", (exp_id,))
            row = cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["solution_found"] = bool(d["solution_found"])
            d["node_path"] = json.loads(d.pop("node_path_json", "[]"))
            d["edge_path"] = json.loads(d.pop("edge_path_json", "[]"))
            return d

    def delete_experiment(self, exp_id: int) -> bool:
        with self.get_connection() as conn:
            cur = conn.execute("DELETE FROM experiments WHERE id = ?;", (exp_id,))
            conn.commit()
            return cur.rowcount > 0

    def clear_all(self):
        with self.get_connection() as conn:
            conn.execute("DELETE FROM experiments;")
            conn.commit()

    def export_csv_string(self) -> str:
        with self.get_connection() as conn:
            cur = conn.execute("SELECT * FROM experiments ORDER BY id ASC;")
            rows = cur.fetchall()
            if not rows:
                return "id,timestamp,name,algorithm,source_node,destination_node,cost_objective,weight,scenario_version,scenario_preset,nodes_expanded,nodes_generated,max_frontier_size,execution_time_ms,path_distance_m,path_cost,travel_time_s,solution_found,hops_count,notes\n"

            output = io.StringIO()
            writer = csv.writer(output)
            # Exclude large JSON arrays from CSV for clean spreadsheet reading
            headers = [
                "id", "timestamp", "name", "algorithm", "source_node", "destination_node",
                "cost_objective", "weight", "scenario_version", "scenario_preset",
                "nodes_expanded", "nodes_generated", "max_frontier_size",
                "execution_time_ms", "path_distance_m", "path_cost", "travel_time_s",
                "solution_found", "hops_count", "notes"
            ]
            writer.writerow(headers)
            for r in rows:
                writer.writerow([
                    r["id"], r["timestamp"], r["name"], r["algorithm"], r["source_node"], r["destination_node"],
                    r["cost_objective"], r["weight"], r["scenario_version"], r["scenario_preset"],
                    r["nodes_expanded"], r["nodes_generated"], r["max_frontier_size"],
                    r["execution_time_ms"], r["path_distance_m"], r["path_cost"], r["travel_time_s"],
                    bool(r["solution_found"]), r["hops_count"], r["notes"] or ""
                ])
            return output.getvalue()

experiment_db = ExperimentDatabase()
