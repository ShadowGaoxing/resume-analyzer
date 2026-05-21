# Resume Analyzer - AI简历分析工具

智能简历分析 CLI 工具，提供评分、优化、ATS检测一站式服务。

## 功能

- **评分** - 7维度综合评估（内容完整度、量化成果、关键词覆盖、格式规范、教育背景、经验深度、技能匹配度）
- **优化** - 按岗位描述（JD）自动生成优化建议，提升关键词匹配率
- **ATS检测** - 检测简历与ATS系统的兼容性
- **报告** - 生成 Markdown 格式分析报告

## 快速开始

```bash
# 安装
pip install resume-analyzer

# 评分
resume-analyzer score resume.txt

# 按JD优化
resume-analyzer optimize resume.txt job_description.txt

# 综合分析
resume-analyzer analyze resume.txt -j job_description.txt

# 生成报告
resume-analyzer report resume.txt -o report.md
```

## 规则引擎（免费模式）

无需任何 API Key，内置规则引擎即可完成评分和优化建议。适合：
- 个人快速评估简历质量
- 批量简历初筛
- 学习简历写作规范

## AI增强模式（可选）

设置 `OPENAI_API_KEY` 环境变量可启用 AI 深度分析。

## 输出格式

- 终端彩色输出（默认）
- JSON 输出（`--json` 参数）
- Markdown 报告（`report` 命令）

## 技术栈

- Python 3.8+
- Click - CLI框架
- Rich - 终端格式化输出
- 纯规则引擎（零API依赖）

## 许可证

MIT
