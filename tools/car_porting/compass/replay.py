"""Reproduce los mensajes de CarState de una ruta, sin conexión al vehículo."""
import sys
from pathlib import Path
import numpy as np

from opendbc.car.fca_giorgio.interface import CAR, CarInterface

cache = Path(sys.argv[1])
for route in (6, 8, 7):
  ci = CarInterface(CarInterface.get_non_essential_params(CAR.JEEP_COMPASS_MP))
  with np.load(cache / f'{route}.npz') as z:
    packets = {}
    for key in ('0_0ee_8', '0_0fe_8', '0_0fa_8', '0_0de_6', '0_106_7', '0_0fc_8', '0_73e_4', '2_547_8'):
      bus, addr, _ = key.split('_')
      for ts, data in z[key]:
        packets.setdefault(int(ts), []).append((int(addr, 16), data.tobytes(), int(bus)))
  result = []
  for ts, frames in sorted(packets.items()):
    cs = ci.update([(ts, frames)])
    assert not cs.cruiseState.enabled and not cs.cruiseState.available
    result.append((ts*1e-9, cs.vEgoRaw, cs.vEgo, cs.canValid, cs.brakePressed))
  a = np.array(result)
  np.save(cache / f'replay{route}.npy', a)
  warm = a[a[:,0] > a[0,0]+2]
  print(route, len(warm), 'invalid', sum(warm[:,3]==0), 'max km/h', a[:,2].max()*3.6, flush=True)
