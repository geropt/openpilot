"""Extrae datos locales para análisis pasivo. Ejecutar desde la raíz del proyecto."""
from collections import defaultdict
from pathlib import Path
import subprocess
import sys

import capnp
import numpy as np

capnp.remove_import_hook()
c = Path('openpilot/openpilot/cereal').resolve()
schema = capnp.load(str(c/'log.capnp'), imports=[str(c), str(Path('opendbc/opendbc/car').resolve())])
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
for route in reversed(range(9)):
  frames = defaultdict(bytearray)
  state = []
  gps = []
  for f in sorted(Path('rlogs-all').glob(f'{route:08}--*/rlog.zst'), key=lambda p:int(p.parent.name.split('--')[-1])):
    data = subprocess.run(['zstd','-dc',str(f)],stdout=subprocess.PIPE)
    if data.returncode:
      print('Excluido', f)
      continue
    for m in schema.Event.read_multiple_bytes(data.stdout):
      kind = m.which()
      if kind == 'can':
        stamp = m.logMonoTime.to_bytes(8,'little')
        for a in m.can:
          bus = a.src
          if bus <= 2:
            d = a.dat
            frames[f'{bus}_{a.address:03x}_{len(d)}'].extend(stamp+d)
      elif kind in ('gpsLocation', 'gpsLocationExternal'):
        a = getattr(m, kind)
        gps.append((m.logMonoTime*1e-9, a.speed, a.speedAccuracy, a.hasFix))
      elif kind == 'carState':
        a=m.carState
        state.append((m.logMonoTime*1e-9, a.vEgo*3.6, a.brakePressed, a.steeringTorque, a.steeringAngleDeg, a.leftBlinker, a.rightBlinker, a.canValid))
  arrays = {k:np.frombuffer(v,dtype=[('ns','<u8'),('d','u1',int(k.split('_')[-1]))]) for k,v in frames.items()}
  np.savez(out/f'{route}.npz',state=np.array(state), gps=np.array(sorted(gps)).reshape(-1,4), **arrays)
  print(route,len(state),len(arrays),flush=True)
