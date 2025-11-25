import datetime
import uuid
from typing import List, Tuple

from ..models.schemas import MissingQuestion, ResumeProfileCreate


SAMPLE_QUESTIONS = [
    MissingQuestion(
        field_path="experience_list[0].start_date",
        question="请补充你的最近一段经历的开始时间 (YYYY-MM-DD)",
        required=True,
        hint="例如：2022-07-01",
    ),
    MissingQuestion(
        field_path="experience_list[0].highlights[0]",
        question="请提供一条可量化的业绩描述",
        required=False,
        hint="例如：将首页加载时间优化 30%",
    ),
]


def extract_resume(raw_text: str, language: str, target_position: str | None) -> Tuple[ResumeProfileCreate, List[MissingQuestion]]:
    """Stub LLM extractor that returns a minimal draft and placeholder questions."""
    basic_summary = "根据提供的原始文本生成的初稿，需补充更多细节。"
    draft = ResumeProfileCreate(
        language=language or "zh-CN",
        target_position=target_position,
        summary=basic_summary,
        experience_list=[],
        education_list=[],
        skill_list=[],
    )
    return draft, SAMPLE_QUESTIONS


def review_resume(profile: ResumeProfileCreate) -> List[MissingQuestion]:
    """Stub reviewer; in real flow this would ask the LLM to check completeness."""
    if not profile.experience_list:
        return SAMPLE_QUESTIONS
    return []
