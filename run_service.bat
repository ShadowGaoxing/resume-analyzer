@echo off
chcp 65001 >nul
title Resume Analyzer - 简历分析服务

echo ============================================
echo   Resume Analyzer - AI简历分析服务工具
echo ============================================
echo.

:: 检查Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

:: 检查包是否安装
python -c "import resume_analyzer" >nul 2>&1
if %errorlevel% neq 0 (
    echo [安装] 正在安装 resume-analyzer...
    pip install resume-analyzer
    if %errorlevel% neq 0 (
        echo [错误] 安装失败，尝试本地安装...
        pip install resume_analyzer-1.0.0-py3-none-any.whl
    )
)

:menu
cls
echo ============================================
echo   简历分析服务 v1.0
echo ============================================
echo.
echo   [1] 快速分析单份简历
echo   [2] 按JD优化简历
echo   [3] 生成详细报告
echo   [4] 批量分析（多份简历同JD）
echo   [5] 退出
echo.
set /p choice="请选择 [1-5]: "

if "%choice%"=="1" goto single
if "%choice%"=="2" goto optimize
if "%choice%"=="3" goto report
if "%choice%"=="4" goto batch
if "%choice%"=="5" goto end
goto menu

:single
cls
echo ============================================
echo   快速分析
echo ============================================
echo.
set /p file="简历文件路径（拖拽文件到此处）: "
set /p jd="JD文件路径（可选，直接回车跳过）: "

if "%jd%"=="" (
    resume-analyzer score %file%
) else (
    resume-analyzer score %file% -j %jd%
)

echo.
echo 按任意键返回菜单
pause >nul
goto menu

:optimize
cls
echo ============================================
echo   按JD优化简历
echo ============================================
echo.
set /p file="简历文件路径: "
set /p jd="JD文件路径: "

resume-analyzer optimize %file% %jd%

echo.
echo 按任意键返回菜单
pause >nul
goto menu

:report
cls
echo ============================================
echo   生成详细报告
echo ============================================
echo.
set /p file="简历文件路径: "
set /p jd="JD文件路径（可选）: "
set /p output="输出文件路径（默认report.md）: "

if "%output%"=="" set "output=report.md"
if "%jd%"=="" (
    resume-analyzer report %file% -o %output%
) else (
    resume-analyzer report %file% -j %jd% -o %output%
)

echo.
echo 报告已保存到: %output%
echo 可以直接打开查看
echo.
echo 按任意键返回菜单
pause >nul
goto menu

:batch
cls
echo ============================================
echo   批量分析
echo ============================================
echo.
echo 请将所有简历放在同一个文件夹内
echo.
set /p folder="简历文件夹路径: "
set /p jd="JD文件路径（可选）: "
set /p output="输出报告路径（默认batch_report.md）: "

if "%output%"=="" set "output=batch_report.md"

echo 正在分析...
if "%jd%"=="" (
    python -c "
from resume_analyzer.batch import BatchAnalyzer
import os, glob
analyzer = BatchAnalyzer()
folder = r'%folder%'
files = glob.glob(os.path.join(folder, '*.txt'))
files += glob.glob(os.path.join(folder, '*.md'))
results = analyzer.analyze_resumes(files)
analyzer.generate_batch_report(results, r'%output%')
print(f'分析完成，共 {len(results)} 份简历')
"
) else (
    python -c "
from resume_analyzer.batch import BatchAnalyzer
import os, glob
analyzer = BatchAnalyzer()
folder = r'%folder%'
files = glob.glob(os.path.join(folder, '*.txt'))
files += glob.glob(os.path.join(folder, '*.md'))
results = analyzer.analyze_resumes(files, jd_file=r'%jd%')
analyzer.generate_batch_report(results, r'%output%')
print(f'分析完成，共 {len(results)} 份简历')
"
)

echo.
echo 报告已保存到: %output%
echo.
echo 按任意键返回菜单
pause >nul
goto menu

:end
echo.
echo 感谢使用！
timeout /t 2 >nul
