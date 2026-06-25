"""Pydantic schemas for scientific research paper analysis."""

from datetime import datetime
from pydantic import BaseModel, Field


class ResearchAnalysisSchema(BaseModel):
    """Pydantic schema containing detailed research dimensions of a paper."""

    title: str = Field(description="Title of the research paper")
    authors: str = Field(description="Authors of the paper, comma-separated or formatted")
    abstract: str = Field(description="Abstract of the research paper")
    keywords: list[str] = Field(description="List of key search words or phrases")
    methodology: str = Field(description="Scientific methodology, approach, mathematical formulation, or system architecture described")
    dataset: str = Field(description="Datasets used for training, testing, or evaluation, if any (or N/A)")
    sample_size: str = Field(description="Size of the sample, number of participants, instances, or data points analyzed (or N/A)")
    models_used: list[str] = Field(description="List of specific machine learning, statistical, or mathematical models used")
    evaluation_metrics: list[str] = Field(description="List of performance or evaluation metrics used (e.g. Accuracy, F1-score, BLEU, latency)")
    results: str = Field(description="Core findings, performance results, and metrics achieved")
    limitations: str = Field(description="Limitations, biases, boundaries, or constraints of the proposed method or study")
    future_work: str = Field(description="Suggested future research directions or improvements")


class ResearchAnalysisResponse(ResearchAnalysisSchema):
    """Full research paper analysis API response payload."""

    document_id: str
    analyzed_at: datetime

    model_config = {"from_attributes": True}
