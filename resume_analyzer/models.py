from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Optional, List


@dataclass
class Experience:
    """工作经历"""
    company: str
    title: str
    start_date: str
    end_date: str  # "至今" 或日期
    description: str
    highlights: List[str] = field(default_factory=list)


@dataclass
class Education:
    """教育经历"""
    school: str
    degree: str
    major: str
    start_date: str
    end_date: str
    gpa: Optional[str] = None
    highlights: List[str] = field(default_factory=list)


@dataclass
class Project:
    """项目经历"""
    name: str
    role: str
    description: str
    technologies: List[str] = field(default_factory=list)
    highlights: List[str] = field(default_factory=list)
    url: Optional[str] = None


@dataclass
class Skill:
    """技能"""
    category: str  # e.g., "编程语言", "框架", "工具"
    items: List[str] = field(default_factory=list)


@dataclass
class ResumeData:
    """简历数据结构"""
    name: str
    title: str  # 求职目标/当前职位
    email: str = ""
    phone: str = ""
    location: str = ""
    summary: str = ""
    experiences: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    projects: List[Project] = field(default_factory=list)
    skills: List[Skill] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    raw_text: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    @classmethod
    def from_dict(cls, data: dict) -> "ResumeData":
        exp = [Experience(**e) for e in data.get("experiences", [])]
        edu = [Education(**e) for e in data.get("education", [])]
        proj = [Project(**p) for p in data.get("projects", [])]
        skills = [Skill(**s) for s in data.get("skills", [])]
        return cls(
            name=data.get("name", ""),
            title=data.get("title", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            location=data.get("location", ""),
            summary=data.get("summary", ""),
            experiences=exp,
            education=edu,
            projects=proj,
            skills=skills,
            certifications=data.get("certifications", []),
            languages=data.get("languages", []),
            raw_text=data.get("raw_text", ""),
        )


@dataclass
class DimensionScore:
    """单一维度评分"""
    name: str
    score: float  # 0-100
    weight: float  # 权重
    comment: str
    suggestions: List[str] = field(default_factory=list)


@dataclass
class ScoreResult:
    """评分结果"""
    overall_score: float  # 0-100
    dimensions: List[DimensionScore] = field(default_factory=list)
    summary: str = ""
    critical_issues: List[str] = field(default_factory=list)


@dataclass
class OptimizationSuggestion:
    """优化建议"""
    section: str  # 简历的哪个部分
    original: str
    optimized: str
    reason: str


@dataclass
class OptimizeResult:
    """优化结果"""
    optimized_text: str
    suggestions: List[OptimizationSuggestion] = field(default_factory=list)
    keyword_match_rate: float = 0.0  # 与JD的关键词匹配率
    ats_score: float = 0.0  # ATS兼容性评分


@dataclass
class AnalysisResult:
    """综合分析结果"""
    score: ScoreResult
    strengths: List[str]
    weaknesses: List[str]
    action_items: List[str]
    ats_compatibility: dict = field(default_factory=dict)  # ATS检测结果
