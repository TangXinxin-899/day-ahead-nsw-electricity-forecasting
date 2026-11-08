"""校验课程 CSV 是否为固定发布文件；仅本地读取，不下载数据。"""
from pathlib import Path
import hashlib

EXPECTED = "c13711002906140eaf7cc67c1ce17a49facd359cf3d1a84722aaa3ccd647752c"
path = Path(__file__).resolve().parents[1] / "data" / "nem_weather_halfhourly_2010_2026.csv"
if not path.is_file():
    raise SystemExit("缺少课程 CSV，请从 Moodle 获取并放到 data/，不要使用额外数据。")
with path.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
if digest != EXPECTED:
    raise SystemExit(f"CSV 校验不匹配：{digest}")
print("PASS：课程 CSV 的 SHA256 匹配。")
