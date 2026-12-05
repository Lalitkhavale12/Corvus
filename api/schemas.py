"""Pydantic v2 request/response schemas for the Corvus prediction API.

The 24 fields mirror ``config.yaml`` ``data.numeric_cols`` /
``data.categorical_cols`` (single source of truth lives in config; this
module pins the same names). Numerics are ``float | None`` so blanks flow
to the fitted pipeline imputers (D-05); categoricals are ``Literal``
vocabularies verified against the 400-row raw source, so bad values fail
fast with an automatic 422 before inference (D-06). No ``ge``/``le`` range
bounds: verified raw extremes (bp 180, sc 76) are wider than any test
split, and range checks would false-reject real patients.

FR-4.4 deviation (locked D-02): the serving model version is pinned once
at startup from config/env, not resolved per request — model swaps need
restarts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from src.utils.logger import get_logger

log = get_logger()


class CKDRequest(BaseModel):
    """All 24 clinical fields required (D-05); null numerics imputed."""

    age: float | None
    bp: float | None
    sg: float | None
    al: float | None
    su: float | None
    bgr: float | None
    bu: float | None
    sc: float | None
    sod: float | None
    pot: float | None
    hemo: float | None
    pcv: float | None
    wc: float | None
    rc: float | None
    rbc: Literal["abnormal", "normal"]
    pc: Literal["abnormal", "normal"]
    pcc: Literal["notpresent", "present"]
    ba: Literal["notpresent", "present"]
    htn: Literal["no", "yes"]
    dm: Literal["no", "yes"]
    cad: Literal["no", "yes"]
    appet: Literal["good", "poor"]
    pe: Literal["no", "yes"]
    ane: Literal["no", "yes"]


class CKDRequestNative(BaseModel):
    """37 NHANES 2007-2018 fields (D-05 native schema for /v2).

    All 37 fields are ``float | None`` so blanks flow to the fitted
    pipeline imputers, mirroring ``CKDRequest``. No categorical columns
    remain: the ML file is already one-hot encoded (female, insured,
    race_eth_*, education_*). Null numerics are imputed like the
    numerics rather than rejected.

    Column order matches the trained estimator's ``n_features_in_``
    (37) exactly, so ``pd.DataFrame([body.model_dump()])[COLUMN_ORDER_V2]``
    lines up with the pipeline.

    Field names mirror ``data/Prof Data/.../nhanes_ckd_ml.csv``.
    """

    age: float | None
    income_poverty_ratio: float | None
    bun_mgdl: float | None
    uric_acid_mgdl: float | None
    glucose_mgdl: float | None
    albumin_gdl: float | None
    total_protein_gdl: float | None
    globulin_gdl: float | None
    potassium_mmolL: float | None
    sodium_mmolL: float | None
    chloride_mmolL: float | None
    bicarbonate_mmolL: float | None
    calcium_mgdl: float | None
    phosphorus_mgdl: float | None
    osmolality_mmolkg: float | None
    cholesterol_mgdl: float | None
    triglycerides_mgdl: float | None
    alt_UL: float | None
    ast_UL: float | None
    alp_UL: float | None
    ggt_UL: float | None
    ldh_UL: float | None
    bilirubin_mgdl: float | None
    iron_ugdl: float | None
    ck_UL: float | None
    female: float | None
    insured: float | None
    race_eth_Mexican_American: float | None
    race_eth_Non_Hispanic_Black: float | None
    race_eth_Non_Hispanic_White: float | None
    race_eth_Other_Hispanic: float | None
    race_eth_Other_Multiracial: float | None
    education_9_11th_grade: float | None
    education_lt_9th_grade: float | None
    education_College_graduate: float | None
    education_High_school_GED: float | None
    education_Some_college: float | None


class NativeBatchItem(CKDRequestNative):
    """Per-row v2 batch item — identical native validation, named for the batch path."""


class PredictionResponse(BaseModel):
    """Claim 4: every response carries the startup-pinned model_version."""

    prediction: int
    probability: float
    model_version: str


class HealthResponse(BaseModel):
    """Serve readiness plus the pinned versions of both serving slots."""

    status: str
    # Legacy v1 slot (UCI 24-field /predict), kept for backward compatibility.
    model_version: str
    # NHANES-native v2 slot; empty when no challenger is pinned, in which
    # case every /v2 route fails closed with 503.
    model_version_v2: str = ""


class ModelInfoResponse(BaseModel):
    """Pinned model identity; resolution documents the D-02 deviation."""

    model_name: str
    model_version: str
    run_id: str
    resolution: str


class BatchPredictionItem(BaseModel):
    """One scored batch row: 1-indexed data-row number plus outcome."""

    row: int
    prediction: int
    probability: float


class BatchPredictionResponse(BaseModel):
    """All-or-nothing batch outcome stamped with the pinned version (D-08)."""

    predictions: list[BatchPredictionItem]
    count: int
    model_version: str


# ---------------------------------------------------------------------------
# Prediction history schemas (Phase 8-03)
# ---------------------------------------------------------------------------


class PredictionHistoryOut(BaseModel):
    """One historical prediction row for the authenticated user's history."""

    id: int
    model_version: str
    prediction: int
    probability: float
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class PaginatedPredictionHistory(BaseModel):
    """Paginated prediction history response."""

    items: list[PredictionHistoryOut]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool
