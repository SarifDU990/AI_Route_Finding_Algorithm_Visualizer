from fastapi import APIRouter, HTTPException, status, Query, Response
from typing import List, Optional

from app.experiments.experiment_db import experiment_db
from app.models.schemas import (
    ExperimentRecordModel,
    SaveExperimentRequest,
    ExperimentCompareRequest,
    ExperimentCompareResponse
)

router = APIRouter(prefix="/experiments", tags=["Experiment Management & History"])

@router.get("/", response_model=List[ExperimentRecordModel])
def list_saved_experiments(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    algorithm: Optional[str] = Query(default=None)
):
    """
    Retrieves all persisted search experiments from the local SQLite store.
    """
    records = experiment_db.list_experiments(limit=limit, offset=offset, algorithm=algorithm)
    return [ExperimentRecordModel(**r) for r in records]

@router.post("/", response_model=ExperimentRecordModel, status_code=status.HTTP_201_CREATED)
def save_new_experiment(request: SaveExperimentRequest):
    """
    Persists an executed search run to the local SQLite database.
    """
    new_id = experiment_db.save_experiment(request.dict())
    record = experiment_db.get_experiment(new_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve persisted experiment record."
        )
    return ExperimentRecordModel(**record)

@router.get("/export/csv")
def export_experiments_to_csv():
    """
    Exports all persisted experiments as an RFC 4180 standard CSV file.
    """
    csv_data = experiment_db.export_csv_string()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=dhaka_ai_experiments.csv"
        }
    )

@router.get("/{experiment_id}", response_model=ExperimentRecordModel)
def get_experiment_details(experiment_id: int):
    """
    Fetches the complete telemetry and path vectors for a single experiment by ID.
    """
    record = experiment_db.get_experiment(experiment_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment #{experiment_id} not found."
        )
    return ExperimentRecordModel(**record)

@router.delete("/{experiment_id}")
def delete_single_experiment(experiment_id: int):
    """
    Removes a single experiment from the database.
    """
    success = experiment_db.delete_experiment(experiment_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment #{experiment_id} not found or could not be deleted."
        )
    return {"status": "success", "message": f"Experiment #{experiment_id} deleted."}

@router.delete("/")
def clear_all_experiments():
    """
    Clears all saved experiments from the SQLite database.
    """
    experiment_db.clear_all()
    return {"status": "success", "message": "All saved experiment records purged."}

@router.post("/compare", response_model=ExperimentCompareResponse)
def compare_two_experiments(request: ExperimentCompareRequest):
    """
    Performs a side-by-side comparative diff of two saved experiments.
    """
    rec_a = experiment_db.get_experiment(request.experiment_id_a)
    rec_b = experiment_db.get_experiment(request.experiment_id_b)

    if not rec_a:
        raise HTTPException(status_code=404, detail=f"Experiment #{request.experiment_id_a} not found.")
    if not rec_b:
        raise HTTPException(status_code=404, detail=f"Experiment #{request.experiment_id_b} not found.")

    exp_a = ExperimentRecordModel(**rec_a)
    exp_b = ExperimentRecordModel(**rec_b)

    delta_expanded = exp_b.nodes_expanded - exp_a.nodes_expanded
    delta_time = round(exp_b.execution_time_ms - exp_a.execution_time_ms, 2)
    delta_dist = round(exp_b.path_distance_m - exp_a.path_distance_m, 2)
    delta_cost = round(exp_b.path_cost - exp_a.path_cost, 4)
    delta_travel = round(exp_b.travel_time_s - exp_a.travel_time_s, 2)

    verdict_parts = []
    if delta_cost < 0:
        verdict_parts.append(f"{exp_b.algorithm} found a lower-cost path ({abs(delta_cost):.2f} units cheaper).")
    elif delta_cost > 0:
        verdict_parts.append(f"{exp_a.algorithm} found a lower-cost path ({delta_cost:.2f} units cheaper).")
    else:
        verdict_parts.append("Both experiments achieved identical path cost.")

    if delta_expanded < 0:
        verdict_parts.append(f"{exp_b.algorithm} was more search-efficient (expanded {abs(delta_expanded)} fewer nodes).")
    elif delta_expanded > 0:
        verdict_parts.append(f"{exp_a.algorithm} was more search-efficient (expanded {delta_expanded} fewer nodes).")

    return ExperimentCompareResponse(
        experiment_a=exp_a,
        experiment_b=exp_b,
        delta_nodes_expanded=delta_expanded,
        delta_execution_time_ms=delta_time,
        delta_path_distance_m=delta_dist,
        delta_path_cost=delta_cost,
        delta_travel_time_s=delta_travel,
        summary_verdict=" ".join(verdict_parts)
    )

