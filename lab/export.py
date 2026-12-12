from base64 import b64encode
from pathlib import Path
import json
p=Path
def data(name):return b64encode(p('results/'+name).read_bytes()).decode()
report=json.loads(p('results/capacity.json').read_text())[-2:]
rows=[('IDs checked','slots'),('Walking on six paths','walking'),('Pedestrians submitted','shown'),('Mean CPU cycles','cycles'),('Peak sampled cycles','maxCycles')]
table=''.join('<tr><td>'+label+'</td>'+''.join('<td>'+format(item[key],',')+'</td>' for item in report)+'</tr>' for label,key in rows)
page=p('scope.html').read_text()
for key,v in dict(DATA=p('fine/block/.build/city.json').read_text(),TABLE=table,APP=p('app.js').read_text(),MODEL=p('city.js').read_text(),SAVE=data('play-4826.seq'),CONTROL=data('control.png'),LATER=data('later.png'),DRIVE=data('drive.gif')).items():
 page=page.replace('@'+key+'@',v)
p('Night-Shift-Residents.html').write_text(page)
