"""Match prediction endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import provide_data_store
from backend.app.schemas.matches import MatchPredictRequest, MatchPredictResponse
from backend.app.services.data_store import DataStore
from backend.app.services.match_prediction_service import predict_match_outcome

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("/predict", response_model=MatchPredictResponse)
def predict_match(
    req: MatchPredictRequest,
    store: DataStore = Depends(provide_data_store),
) -> dict:
    return predict_match_outcome(
        store=store,
        team1=req.team1,
        team2=req.team2,
        elo_regression=req.elo_regression,
        logit_scale=req.logit_scale,
    )
