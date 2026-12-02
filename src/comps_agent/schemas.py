"""Data models for LLM extraction output.

Values are stored exactly as printed in the report. Scaling and summing happen later in code.
"""

from typing import Literal

from pydantic import BaseModel


class Metric(BaseModel):
    value: float  # as printed, sign included (treasury shares negative), never scaled or converted
    scale: Literal["units", "thousands", "millions"]
    currency: str | None  # shares have no currency
    quote: str  # the exact line from the report
    section_id: str


class CompanyExtraction(BaseModel):
    revenue: list[Metric]
    ebit: list[Metric]
    depreciation_amortisation: list[Metric]
    cash: list[Metric]
    debt: list[Metric]
    shares: list[Metric]
