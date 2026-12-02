"""Data models for LLM extraction output.

Values are stored exactly as printed in the report. Scaling happens later in verify.py.
"""

from typing import Literal

from pydantic import BaseModel


class Metric(BaseModel):
    value: float  # as printed, sign included, never scaled or converted
    scale: Literal["units", "thousands", "millions"]
    currency: str
    quote: str  # the exact line from the report
    section_id: str


class CompanyExtraction(BaseModel):
    revenue: Metric | None
    ebit: Metric | None
    depreciation_amortisation: Metric | None
    cash: Metric | None
    debt: Metric | None
    shares: Metric | None
