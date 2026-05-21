"""
Resume Analyzer - AI简历分析工具

一款智能简历分析工具，提供：
- 简历综合评分与改进建议
- 按岗位描述（JD）优化简历
- 简历亮点提取与重构
- ATS兼容性检测
- 求职信生成

支持 OpenAI API / 本地模型 / 自定义终结点。
"""

__version__ = "1.0.0"
__author__ = "Hermes Agent"

from .analyzer import ResumeAnalyzer
from .scorer import ResumeScorer
from .optimizer import ResumeOptimizer
from .models import ResumeData, AnalysisResult, ScoreResult, OptimizeResult

__all__ = [
    "ResumeAnalyzer",
    "ResumeScorer",
    "ResumeOptimizer",
    "ResumeData",
    "AnalysisResult",
    "ScoreResult",
    "OptimizeResult",
]
