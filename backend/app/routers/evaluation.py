from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import EvaluationResult
from app.schemas import EvaluationOut
from app.evaluation.evaluator import run_benchmark_evaluation

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.post("/run", response_model=EvaluationOut)
def run_evaluation(db: Session = Depends(get_db)):
    result = run_benchmark_evaluation()
    row = EvaluationResult(
        id=result["id"],
        total_cases=result["total_cases"],
        verdict_accuracy=result["verdict_accuracy"],
        quote_verification_rate=result["quote_verification_rate"],
        dedup_accuracy=result["dedup_accuracy"],
        freshness_disambiguation_rate=result["freshness_disambiguation_rate"],
        per_verdict_metrics=result["per_verdict_metrics"],
        case_results=result["case_results"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/latest", response_model=EvaluationOut | None)
def get_latest_evaluation(db: Session = Depends(get_db)):
    row = db.query(EvaluationResult).order_by(EvaluationResult.created_at.desc()).first()
    return row
