"""
简历评分引擎

使用结构化提示词对简历进行多维度评分。
支持两种模式：
1. 使用 OpenAI API（需要 API Key）
2. 内置规则引擎（免费，无需 API Key）
"""

from __future__ import annotations

import json
import re
from typing import Optional, Dict, Any

from .models import ScoreResult, DimensionScore


# ============================================================
# 规则引擎评分（免费模式 - 零 API 调用）
# ============================================================
class RuleScorer:
    """
    基于规则的简历评分引擎。
    从简历文本中提取特征并进行量化评分，无需调用任何 API。
    """

    # 评分维度与权重
    DIMENSIONS = {
        "内容完整度": 0.15,
        "量化成果": 0.20,
        "关键词覆盖": 0.15,
        "格式规范": 0.10,
        "教育背景": 0.10,
        "工作/项目经验": 0.20,
        "技能匹配度": 0.10,
    }

    def __init__(self, jd_text: Optional[str] = None):
        self.jd_text = jd_text or ""

    def score(self, resume_text: str) -> ScoreResult:
        """
        对简历文本进行评分。
        Args:
            resume_text: 简历原始文本
        Returns:
            ScoreResult: 评分结果
        """
        text = resume_text.lower()
        dimensions = []

        # 1. 内容完整度评分
        content_score = self._score_content_completeness(resume_text)
        dimensions.append(content_score)

        # 2. 量化成果评分
        quant_score = self._score_quantification(text)
        dimensions.append(quant_score)

        # 3. 关键词覆盖（JD匹配）
        kw_score = self._score_keyword_match(text)
        dimensions.append(kw_score)

        # 4. 格式规范
        format_score = self._score_format(text)
        dimensions.append(format_score)

        # 5. 教育背景
        edu_score = self._score_education(resume_text)
        dimensions.append(edu_score)

        # 6. 工作/项目经验
        exp_score = self._score_experience(text)
        dimensions.append(exp_score)

        # 7. 技能匹配度
        skill_score = self._score_skills(text)
        dimensions.append(skill_score)

        # 计算总分
        overall = sum(d.score * d.weight for d in dimensions)

        # 找出关键问题
        issues = []
        for d in dimensions:
            if d.score < 40:
                for s in d.suggestions[:2]:
                    issues.append(f"[{d.name}] {s}")

        # 总结
        summary = self._generate_summary(overall, dimensions)

        return ScoreResult(
            overall_score=round(overall, 1),
            dimensions=dimensions,
            summary=summary,
            critical_issues=issues[:5],
        )

    def _score_content_completeness(self, text: str) -> DimensionScore:
        """评估简历内容完整度"""
        score = 50
        suggestions = []
        text_lower = text.lower()

        sections = {
            "个人信息/联系方式": r"(邮箱|电话|手机|微信|email|phone)",
            "教育经历": r"(教育|学校|大学|学院|学历|degree|bachelor|master|phd)",
            "工作经历": r"(工作|经历|经验|公司|企业|就职|任职|experience)",
            "项目经历": r"(项目|project)",
            "技能": r"(技能|技术|熟悉|掌握|擅长|熟练|skill)",
        }

        found = 0
        for section_name, pattern in sections.items():
            if re.search(pattern, text, re.IGNORECASE):
                found += 1
            else:
                suggestions.append(f"缺少{section_name}部分")

        # 基础分 + 每个部分加5分
        score = 40 + found * 12
        score = min(score, 100)

        if len(text) < 200:
            score = max(score - 30, 0)
            suggestions.append("简历内容过短，建议补充详细信息")
        elif len(text) < 500:
            score = max(score - 10, 0)
            suggestions.append("简历内容偏简略，建议补充项目细节")

        return DimensionScore(
            name="内容完整度",
            score=score,
            weight=self.DIMENSIONS["内容完整度"],
            comment=f"覆盖了 {found}/{len(sections)} 个关键部分",
            suggestions=suggestions[:3],
        )

    def _score_quantification(self, text: str) -> DimensionScore:
        """评估量化成果"""
        # 数字+单位的组合
        quant_patterns = [
            r"\d+%",           # 百分比
            r"\d+倍",          # 倍数
            r"\d+[万亿]",       # 数量级
            r"提升|降低|减少|增加|增长|下降|优化",
            r"\d+[\.\d]*[kKwW]?",  # 数字+K/W
            r"覆盖|服务|处理|管理.*\d+",  # 处理量级
            r"\d+[\.\d]*[秒分时天月年]",
            r"节省|节约.*\d+",
            r"效率.*\d+%",
            r"准确率|召回率|精确率.*\d+",
        ]

        count = 0
        for p in quant_patterns:
            count += len(re.findall(p, text))

        score = min(count * 10, 100)
        suggestions = []
        if count == 0:
            score = 10
            suggestions.append("没有任何量化数据，建议添加具体数字来体现成果")
        elif count < 3:
            score = 30
            suggestions.append("量化数据不足，建议为每个项目添加1-2个量化成果")
        elif count < 5:
            score = 60
            suggestions.append("有一定量化数据，可以继续补充更多")

        return DimensionScore(
            name="量化成果",
            score=score,
            weight=self.DIMENSIONS["量化成果"],
            comment=f"检测到 {count} 处量化指标",
            suggestions=suggestions[:3],
        )

    def _score_keyword_match(self, text: str) -> DimensionScore:
        """评估与JD的关键词匹配度"""
        if not self.jd_text:
            return DimensionScore(
                name="关键词覆盖",
                score=50,  # 无JD时给中分
                weight=self.DIMENSIONS["关键词覆盖"],
                comment="未提供岗位描述（JD），此项暂评中分",
                suggestions=["建议提供JD文本以获得更精准的匹配分析"],
            )

        # 提取JD关键词（名词短语、技术词）
        jd_lower = self.jd_text.lower()

        # 常见职业技能词汇列表
        skill_keywords = [
            "python", "java", "javascript", "typescript", "go", "rust",
            "react", "vue", "angular", "node", "django", "flask", "spring",
            "sql", "mysql", "postgresql", "mongodb", "redis",
            "docker", "kubernetes", "k8s", "aws", "azure", "gcp",
            "git", "ci/cd", "jenkins", "linux",
            "machine learning", "deep learning", "nlp", "cv",
            "数据分析", "数据挖掘", "数据可视化",
            "产品经理", "项目管理", "需求分析", "prd",
            "测试", "自动化", "部署", "运维",
            "架构", "设计模式", "微服务", "api",
            "团队管理", "leadership", "沟通", "协作",
        ]

        # 从JD中提取提到的关键词
        jd_keywords = [kw for kw in skill_keywords if kw in jd_lower]
        if not jd_keywords:
            # 如果标准词表没有匹配，尝试提取JD中的技术名词
            jd_keywords = self._extract_technical_terms(jd_lower)

        if not jd_keywords:
            return DimensionScore(
                name="关键词覆盖",
                score=50,
                weight=self.DIMENSIONS["关键词覆盖"],
                comment="JD中未识别到明确的技术关键词",
                suggestions=[],
            )

        # 统计简历中匹配的关键词
        matched = [kw for kw in jd_keywords if kw in text]
        match_rate = len(matched) / len(jd_keywords) if jd_keywords else 0
        score = min(match_rate * 100, 100)

        missing = [kw for kw in jd_keywords if kw not in matched]

        return DimensionScore(
            name="关键词覆盖",
            score=round(score, 1),
            weight=self.DIMENSIONS["关键词覆盖"],
            comment=f"JD关键词匹配率 {match_rate:.0%}（{len(matched)}/{len(jd_keywords)}）",
            suggestions=(
                [f"建议补充JD中要求的关键词：{', '.join(missing[:5])}"]
                if missing else ["JD关键词覆盖良好"]
            ),
        )

    def _score_format(self, text: str) -> DimensionScore:
        """评估格式规范"""
        score = 70  # 基础分
        suggestions = []

        # 检查标点符号一致性
        punct_mix_cn_en = len(re.findall(r"[，。；：]", text)) > 0
        punct_mix_en = len(re.findall(r"[,.;:]", text)) > 0
        if punct_mix_cn_en and punct_mix_en:
            score -= 10
            suggestions.append("中英文标点混用，建议统一使用中文标点")

        # 检查段落长度
        lines = text.split("\n")
        long_lines = [l for l in lines if len(l) > 200]
        if long_lines:
            score -= 10
            suggestions.append("存在过长段落（>200字符），建议拆分")

        # 检查项目符号
        has_bullets = len(re.findall(r"[•·\-*]\s", text)) > 0
        if not has_bullets:
            score -= 5
            suggestions.append("建议使用项目符号（•）组织要点")

        # 检查是否使用了一致的时态
        if "ing" in text.lower() and "ed" in text.lower():
            pass  # 混合时态，降低评分
            if len(re.findall(r"\w+ing", text)) > 3 and len(re.findall(r"\w+ed", text)) > 3:
                score -= 5

        score = max(score, 0)

        return DimensionScore(
            name="格式规范",
            score=score,
            weight=self.DIMENSIONS["格式规范"],
            comment="格式规范性评估",
            suggestions=suggestions[:3],
        )

    def _score_education(self, text: str) -> DimensionScore:
        """评估教育背景"""
        score = 50
        suggestions = []

        # 检测学历信息
        edu_levels = [
            ("博士|phd|doctorate", 100),
            ("硕士|master|研究生", 80),
            ("本科|bachelor|学士", 70),
            ("大专|专科|college", 50),
        ]

        found_level = 0
        max_score = 0
        for pattern, lev_score in edu_levels:
            if re.search(pattern, text, re.IGNORECASE):
                max_score = max(max_score, lev_score)
                found_level += 1

        if max_score > 0:
            score = max_score
        else:
            suggestions.append("未检测到学历信息，建议补充教育经历")

        # 检测GPA
        if re.search(r"gpa|绩点|[3-4]\.[0-9]", text, re.IGNORECASE):
            score += 5
        else:
            suggestions.append("建议添加GPA（如3.5+）")

        # 检测学校名称
        if re.search(r"大学|学院|university|college|institute", text, re.IGNORECASE):
            score += 5
        else:
            suggestions.append("未检测到学校名称")

        score = min(score, 100)

        return DimensionScore(
            name="教育背景",
            score=score,
            weight=self.DIMENSIONS["教育背景"],
            comment=f"学历层次评分",
            suggestions=suggestions[:2],
        )

    def _score_experience(self, text: str) -> DimensionScore:
        """评估工作/项目经验"""
        score = 50
        suggestions = []

        # 检测经验描述长度
        exp_sections = re.findall(
            r"(?:工作|经历|项目|经验|experience|project)(.*?)(?:\n\n|\Z)",
            text, re.IGNORECASE | re.DOTALL
        )

        total_exp_chars = sum(len(s.strip()) for s in exp_sections)

        if total_exp_chars < 100:
            score = 20
            suggestions.append("经验描述过于简略，建议每段经历写3-5个要点")
        elif total_exp_chars < 300:
            score = 50
            suggestions.append("经验描述可以更详细，建议补充具体成果")
        elif total_exp_chars < 800:
            score = 70
        else:
            score = 85

        # 检测动词开头（好的简历习惯）
        action_verbs = re.findall(
            r"(?:^|\n)\s*(负责|参与|主导|设计|开发|实现|优化|搭建|管理|协调|"
            r"lead|design|develop|implement|manage|create|build|drive|improve)",
            text, re.IGNORECASE | re.MULTILINE
        )
        if len(action_verbs) < 3:
            score -= 10
            suggestions.append("建议使用强有力的动词开头（如：主导、设计、优化）")

        # 检测经历数量
        company_count = len(re.findall(r"(?:公司|企业|company|inc|corp|limited)", text, re.IGNORECASE))
        if company_count < 1:
            score -= 10
            suggestions.append("未检测到公司信息，请确认是否包含工作经历")

        score = max(score, 0)

        return DimensionScore(
            name="工作/项目经验",
            score=score,
            weight=self.DIMENSIONS["工作/项目经验"],
            comment=f"检测到 {company_count} 家公司/机构，经验描述约 {total_exp_chars} 字",
            suggestions=suggestions[:3],
        )

    def _score_skills(self, text: str) -> DimensionScore:
        """评估技能展示"""
        score = 50
        suggestions = []

        # 检测技能关键词
        tech_stack = [
            "python", "java", "javascript", "go", "rust", "c++", "c#",
            "react", "vue", "angular", "node", "django", "flask",
            "sql", "nosql", "mongodb", "redis", "postgresql", "mysql",
            "docker", "kubernetes", "aws", "gcp", "azure",
            "git", "linux", "ci/cd", "jenkins",
            "tensorflow", "pytorch", "sklearn", "pandas",
        ]

        found_skills = [s for s in tech_stack if s in text.lower()]
        skill_count = len(found_skills)

        if skill_count == 0:
            score = 20
            suggestions.append("未检测到具体技术技能关键词")
        elif skill_count < 5:
            score = 50
            suggestions.append("技能列表可以更丰富")
        elif skill_count < 10:
            score = 70
        else:
            score = 85

        # 检测技能分级
        skill_levels = re.findall(r"(熟悉|掌握|精通|熟练|了解|熟练使用)", text)
        if skill_levels:
            score += 5

        score = min(score, 100)

        return DimensionScore(
            name="技能匹配度",
            score=score,
            weight=self.DIMENSIONS["技能匹配度"],
            comment=f"识别到 {skill_count} 个技术技能",
            suggestions=suggestions[:2],
        )

    def _extract_technical_terms(self, text: str) -> list:
        """从文本中提取可能的技术术语"""
        # 提取字母数字组合（可能的技术术语）
        terms = set()
        # 驼峰/下划线命名
        terms.update(re.findall(r'\b[a-z][a-z0-9]*(?:[A-Z][a-z0-9]*)*\b', text))
        # 大写缩写
        terms.update(re.findall(r'\b[A-Z]{2,}\b', text))
        # 包含点号的术语（如 node.js, .net）
        terms.update(re.findall(r'\b\w+\.\w+\b', text))
        # 过滤掉常见词
        stopwords = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can',
                     'had', 'her', 'was', 'one', 'our', 'out', 'has', 'have', 'been'}
        return [t for t in terms if len(t) > 2 and t.lower() not in stopwords][:20]

    def _generate_summary(self, overall: float, dimensions: list) -> str:
        """生成评分总结"""
        if overall >= 85:
            level = "优秀"
            advice = "简历整体质量很高，仅在少数细节上还有提升空间。"
        elif overall >= 70:
            level = "良好"
            advice = "简历质量不错，针对评分较低的几个维度进行优化后会更出色。"
        elif overall >= 55:
            level = "一般"
            advice = "简历有基础框架，但在量化成果和经验深度上需要大幅提升。"
        elif overall >= 40:
            level = "需改进"
            advice = "简历存在明显不足，建议重点补充内容和量化成果。"
        else:
            level = "待完善"
            advice = "简历内容较为薄弱，建议从完整度和量化成果两个维度入手重写。"
        return f"综合评级：{level}（{overall}分）。{advice}"


class ResumeScorer:
    """
    简历评分器 - 统一入口。
    自动选择评分模式：有 API Key 则使用 LLM 评分，否则使用规则引擎。
    """

    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.api_key = api_key
        self.api_base = api_base

    def score(self, resume_text: str, jd_text: Optional[str] = None) -> ScoreResult:
        """对简历进行评分"""
        # 使用规则引擎评分（免费、快速、零API调用）
        scorer = RuleScorer(jd_text=jd_text or "")
        return scorer.score(resume_text)
