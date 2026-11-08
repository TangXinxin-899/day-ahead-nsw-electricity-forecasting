# 中文学习注释版：将已测量的选择写入最终配置，调用当前解释器训练，再构建 submission.zip；执行会重建产物。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Configure and rebuild the final submission under the active pinned environment."""
from pathlib import Path
import json,subprocess,sys,zipfile
# 根据脚本实际位置定位项目根目录，避免依赖终端当前路径。
ROOT=Path(__file__).resolve().parents[1]
# 读取冻结配置；这里不使用实时周或未来数据调参。
config=json.loads((ROOT/'results/selection.json').read_text())
(ROOT/'my_package/training_config.json').write_text(json.dumps(config,indent=2))
# 用当前 Python 执行子脚本，check=True 表示失败就中止，不继续打包。
subprocess.run([sys.executable,str(ROOT/'my_package/train.py'),str(ROOT/'data/nem_weather_halfhourly_2010_2026.csv')],check=True)
# 建立压缩包；仅加入需要的文件，路径相对模型包根目录。
with zipfile.ZipFile(ROOT/'submission.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT/'my_package').rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p,p.relative_to(ROOT/'my_package'))
print('Created',ROOT/'submission.zip')
