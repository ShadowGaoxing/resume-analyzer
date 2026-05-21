"""Create release zip archive"""
import os
import shutil

src = r"C:\Users\Administrator\projects\resume-analyzer"
dst = r"C:\Users\Administrator\projects\resume-analyzer-release"

# Create temp copy excluding unwanted dirs
if os.path.exists(dst):
    shutil.rmtree(dst)

shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
    "__pycache__", "*.egg-info", ".pytest_cache", "venv", ".git"
))

print(f"Release package created at: {dst}")
print(f"Size: {sum(os.path.getsize(os.path.join(dp, f)) for dp, dn, fn in os.walk(dst) for f in fn)} bytes")
