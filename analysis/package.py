"""Configure and rebuild the final submission under the active pinned environment."""
from pathlib import Path
import json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'results/selection.json').read_text())
(ROOT/'my_package/training_config.json').write_text(json.dumps(config,indent=2))
subprocess.run([sys.executable,str(ROOT/'my_package/train.py'),str(ROOT/'data/nem_weather_halfhourly_2010_2026.csv')],check=True)
with zipfile.ZipFile(ROOT/'submission.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT/'my_package').rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p,p.relative_to(ROOT/'my_package'))
print('Created',ROOT/'submission.zip')
