"""
简历分析引擎 - 综合分析入口

整合评分、优化、ATS检测等功能，提供一站式分析接口。
"""

from __future__ import annotations

import re
from typing import Optional

from .models import (
    ResumeData,
    ScoreResult,
    OptimizeResult,
    AnalysisResult,
)
from .scorer import ResumeScorer
from .optimizer import ResumeOptimizer


class ResumeAnalyzer:
    """
    简历分析器 - 主入口类。
    提供评分、优化、综合分析等完整功能。
    当前使用规则引擎模式，零API成本。
    """

    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.api_key = api_key
        self.api_base = api_base
        self.scorer = ResumeScorer(api_key=api_key, api_base=api_base)
        self.optimizer = ResumeOptimizer(api_key=api_key, api_base=api_base)

    def analyze(self, resume_text: str, jd_text: Optional[str] = None) -> AnalysisResult:
        """
        综合分析简历
        Args:
            resume_text: 简历文本
            jd_text: 岗位描述（可选）
        Returns:
            AnalysisResult: 分析结果
        """
        # 评分
        score_result = self.scorer.score(resume_text, jd_text)

        # 优化建议（如果有JD）
        optimize_result = None
        if jd_text:
            optimize_result = self.optimizer.optimize(resume_text, jd_text)

        # 提取优势和不足
        strengths = self._extract_strengths(score_result)
        weaknesses = self._extract_weaknesses(score_result)

        # 生成行动项
        action_items = self._generate_action_items(score_result, optimize_result)

        # ATS兼容性
        ats = self._ats_compatibility_check(resume_text)

        return AnalysisResult(
            score=score_result,
            strengths=strengths,
            weaknesses=weaknesses,
            action_items=action_items,
            ats_compatibility=ats,
        )

    def score(self, resume_text: str, jd_text: Optional[str] = None) -> ScoreResult:
        """快速评分"""
        return self.scorer.score(resume_text, jd_text)

    def optimize(self, resume_text: str, jd_text: str) -> OptimizeResult:
        """简历优化（需JD）"""
        return self.optimizer.optimize(resume_text, jd_text)

    def _extract_strengths(self, score: ScoreResult) -> list:
        """从评分中提取优势"""
        strengths = []
        for d in score.dimensions:
            if d.score >= 75:
                strengths.append(f"{d.name}：{d.comment}")
        if not strengths:
            strengths.append("暂未发现明显优势项，建议全面优化")
        return strengths

    def _extract_weaknesses(self, score: ScoreResult) -> list:
        """从评分中提取不足"""
        weaknesses = []
        for d in score.dimensions:
            if d.score < 50:
                weaknesses.append(f"{d.name}：{d.comment} - {'; '.join(d.suggestions[:2])}")
        if not weaknesses:
            weaknesses.append("各项指标均达到合格线以上")
        return weaknesses

    def _generate_action_items(
        self, score: ScoreResult, optimize: Optional[OptimizeResult] = None
    ) -> list:
        """生成优先行动项（按影响排序）"""
        items = []

        # 按分差排序
        sorted_dims = sorted(
            score.dimensions,
            key=lambda d: (100 - d.score) * d.weight,
            reverse=True,
        )

        for d in sorted_dims:
            if d.score < 60:
                for s in d.suggestions[:1]:
                    items.append(f"[高优先] {d.name}：{s}")
            elif d.score < 75:
                for s in d.suggestions[:1]:
                    items.append(f"[中优先] {d.name}：{s}")

        if optimize and optimize.suggestions:
            items.append(f"[高优先] JD关键词匹配率 {optimize.keyword_match_rate}%，建议补充缺失关键词")

        return items[:6]

    def _ats_compatibility_check(self, text: str) -> dict:
        """ATS系统兼容性检查"""
        score = 85
        issues = []

        # 文件格式检查
        if len(text) < 100:
            score -= 30
            issues.append("简历内容过短，ATS可能无法提取足够信息")

        # 检查特殊格式
        suspicious = []
        if re.search(r'\|.*\|.*\|', text):
            suspicious.append("表格")
            score -= 15
        if re.search(r'[★☆♛♕]', text):
            suspicious.append("特殊符号")
            score -= 10
        if re.search(r'\t', text):
            suspicious.append("制表符")
            score -= 5

        return {
            "score": max(score, 0),
            "compatible": score >= 60,
            "issues": issues,
            "suspicious_formats": suspicious,
        }
