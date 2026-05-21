"""Create tar.gz archive"""
import os
import tarfile

src = r"C:\Users\Administrator\projects\resume-analyzer"
dst = r"C:\Users\Administrator\projects\resume-analyzer.tar.gz"

EXCLUDE_PATTERNS = ["__pycache__", ".egg-info", ".pytest_cache", "venv", ".git"]

def filter_func(tarinfo):
    for pat in EXCLUDE_PATTERNS:
        if pat in tarinfo.name:
            return None
    return tarinfo

with tarfile.open(dst, "w:gz") as tar:
    tar.add(src, arcname="resume-analyzer", filter=filter_func)

size = os.path.getsize(dst)
print(f"Archive created: {dst}")
print(f"Size: {size} bytes ({size/1024:.1f} KB)")
