"""
简历优化引擎

根据岗位描述(JD)优化简历内容，提升关键词匹配和ATS兼容性。
支持规则引擎模式和AI辅助模式。
"""

from __future__ import annotations

import re
from typing import Optional, List

from .models import OptimizeResult, OptimizationSuggestion


class ResumeOptimizer:
    """
    简历优化器。
    当前使用规则引擎模式，零API成本。
    """

    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.api_key = api_key
        self.api_base = api_base

    def optimize(self, resume_text: str, jd_text: str) -> OptimizeResult:
        """
        根据JD优化简历
        Args:
            resume_text: 简历文本
            jd_text: 岗位描述文本
        Returns:
            OptimizeResult: 优化结果
        """
        suggestions = []
        modified_text = resume_text

        # 1. 提取JD关键词
        jd_keywords = self._extract_jd_keywords(jd_text)

        # 2. 检查简历中是否包含这些关键词
        missing_keywords = []
        for kw in jd_keywords:
            if kw not in resume_text.lower():
                missing_keywords.append(kw)

        # 3. 生成优化建议
        if missing_keywords:
            suggestions.append(OptimizationSuggestion(
                section="技能/经验描述",
                original=f"缺少关键词：{', '.join(missing_keywords[:8])}",
                optimized=f"建议将以下关键词融入简历描述：{', '.join(missing_keywords[:8])}",
                reason="JD中明确要求这些技能/经验，包含它们能提高简历筛选通过率",
            ))

        # 4. 检查经验描述是否与JD要求匹配
        jd_requirements = self._extract_requirements(jd_text)
        for req in jd_requirements[:3]:
            if req not in resume_text.lower():
                suggestions.append(OptimizationSuggestion(
                    section="工作/项目经验",
                    original=f"JD要求：{req}",
                    optimized=f"在相关经历中突出与「{req}」相关的工作内容",
                    reason=f"JD明确提到了「{req}」，需要在简历中体现相关经验",
                ))

        # 5. ATS兼容性检查
        ats_score, ats_issues = self._check_ats_compatibility(resume_text)

        # 6. 计算关键词匹配率
        if jd_keywords:
            matched = sum(1 for kw in jd_keywords if kw in resume_text.lower())
            match_rate = matched / len(jd_keywords)
        else:
            match_rate = 0.0

        return OptimizeResult(
            optimized_text=modified_text,
            suggestions=suggestions,
            keyword_match_rate=round(match_rate * 100, 1),
            ats_score=ats_score,
        )

    def _extract_jd_keywords(self, jd_text: str) -> List[str]:
        """从JD中提取关键词"""
        text = jd_text.lower()
        keywords = set()

        # 技术技能
        tech_terms = [
            "python", "java", "javascript", "typescript", "go", "rust", "c++",
            "react", "vue", "angular", "svelte", "node.js", "node",
            "django", "flask", "fastapi", "spring boot", "spring",
            "sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
            "docker", "kubernetes", "k8s", "aws", "azure", "gcp",
            "git", "ci/cd", "jenkins", "github actions",
            "machine learning", "deep learning", "nlp", "llm", "ai",
            "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
            "rest api", "graphql", "grpc",
            "linux", "bash", "shell", "nginx",
            "微服务", "分布式", "高并发", "高可用",
            "数据分析", "数据挖掘", "数据仓库",
            "产品设计", "用户体验", "交互设计",
            "项目管理", "敏捷开发", "scrum",
            "自动化测试", "单元测试", "集成测试",
        ]

        for term in tech_terms:
            if term in text:
                keywords.add(term)

        # 软技能
        soft_skills = [
            "沟通", "团队合作", "leadership", "领导力",
            "problem solving", "解决问题",
            "critical thinking", "批判性思维",
            "time management", "时间管理",
        ]
        for skill in soft_skills:
            if skill in text:
                keywords.add(skill)

        # 提取大写的缩写词
        acronyms = re.findall(r'\b[A-Z]{2,5}\b', jd_text)
        keywords.update(a.lower() for a in acronyms if len(a) >= 2)

        return list(keywords)

    def _extract_requirements(self, jd_text: str) -> List[str]:
        """从JD中提取具体要求"""
        text = jd_text

        # 匹配"要求"/"任职资格"/"职责"后面的内容
        patterns = [
            r"(?:要求|任职资格|岗位要求|我们需要|你将会|职责|responsibilities|requirements)(?:[：:])?\s*(.+?)(?:\n\n|\Z)",
            r"(?:1[.、．]\s*)(.+?)(?:\n|$)",
            r"(?:2[.、．]\s*)(.+?)(?:\n|$)",
            r"(?:3[.、．]\s*)(.+?)(?:\n|$)",
        ]

        requirements = []
        for p in patterns:
            matches = re.findall(p, text, re.IGNORECASE | re.DOTALL)
            for m in matches:
                # 清理并分割
                lines = re.split(r'[.、．]\s*', m.strip())
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 5:
                        requirements.append(line)

        return requirements[:10]

    def _check_ats_compatibility(self, text: str) -> tuple:
        """检查ATS系统兼容性"""
        score = 85  # 基础分
        issues = []

        # 检查是否使用表格
        if re.search(r'\|.*\|.*\|', text):
            score -= 15
            issues.append("检测到表格格式，部分ATS系统无法解析表格")

        # 检查特殊字符
        special_chars = re.findall(r'[★☆♛♕✅☑✓✗✘➢➣➤]', text)
        if special_chars:
            score -= 10
            issues.append(f"检测到特殊字符（{set(special_chars)}），可能影响ATS解析")

        # 检查图片标记（假设没有真实图片，但文本中提到图片）
        if re.search(r'\[图片\]|\[image\]|<img', text, re.IGNORECASE):
            score -= 20
            issues.append("检测到图片引用，ATS系统无法处理图片")

        # 检查文件头
        if re.search(r'(?:header|footer|页眉|页脚)', text, re.IGNORECASE):
            score -= 5

        # 检查多列布局的迹象
        column_patterns = [
            r'\t+\w+\t+',  # 制表符对齐
            r'\s{10,}',     # 大段空白（可能是列间距）
        ]
        for cp in column_patterns:
            if re.search(cp, text):
                score -= 10
                issues.append("检测到多列布局特征，建议使用单列布局")
                break

        score = max(score, 0)

        return score, issues
