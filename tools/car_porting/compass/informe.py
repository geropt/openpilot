"""Contrasta los estados observados con el display y el GPS, sin usar datos de posición."""
from pathlib import Path
import sys
import numpy as np

cache = Path(sys.argv[1])
for route in range(9):
  with np.load(cache / f'{route}.npz') as z:
    def frames(key):
      a = z[key]
      return a['ns'] * 1e-9, a['d']

    t, state = frames('0_227_8')
    state = state[:, 1] >> 4
    display_t, display = frames('0_5d0_8')
    mirror_t, mirror = frames('1_7a9_2')
    button_t, button = frames('1_3c3_4')
    t0 = z['0_0ee_8']['ns'][0] * 1e-9
    print(f'Ruta {route}')
    active = state == 2
    starts = t[1:][~active[:-1] & active[1:]]
    ends = t[1:][active[:-1] & ~active[1:]]
    if active[0]:
      starts = np.r_[t[0], starts]
    if active[-1]:
      ends = np.r_[ends, t[-1]]
    for start, end in zip(starts, ends, strict=True):
      speeds = display[(display_t >= start-.1) & (display_t < end) & (display[:,0] > 0), 0]
      b7 = np.any(button[np.abs(button_t-start) <= 1, 0] & 128)
      print(f'  Estado 2 entre {start-t0:.2f} y {end-t0:.2f} s, consignas {np.unique(speeds)}, bit 7 ±1 s {b7}')
    selected = display[:,0] > 0
    errors = np.abs(display[selected,0] / 1.609344 - display[selected,1])
    print(f'  Pares km/h y mph {len(errors)}, fuera de redondeo {sum(errors > .5)}')
    mask = (mirror_t > t0+5) & (mirror_t < t[-1])
    reference = state[t.searchsorted(mirror_t[mask])]
    print(f'  0x7A9 vs siguiente 0x227, diferencias {sum(mirror[mask,0] != reference)}/{len(reference)}')
    if route in (6, 7, 8):
      _, eps = frames('0_106_7')
      _, hud = frames('2_547_8')
      print('  LKA_STATUS', np.unique((eps[:,4] >> 5) & 3), 'HUD distinto de cero', np.any(hud))
    if route in (6, 8):
      gps, old = z['gps'], z['state']
      new = np.load(cache / f'replay{route}.npy')
      before = np.interp(gps[:,0], old[:,0], old[:,1]) / 3.6
      after = np.interp(gps[:,0], new[:,0], new[:,2])
      mask = (gps[:,3] == 1) & (gps[:,2] < 2) & (gps[:,1] > 8) & (gps[:,0] >= old[0,0]) & (gps[:,0] <= old[-1,0])
      ref = gps[mask,1]
      for label, values in [('antes', before[mask]), ('ahora', after[mask])]:
        print(f'  GPS n={len(ref)} {label}, error absoluto medio {3.6*np.mean(abs(values-ref)):.2f} km/h, '
              f'sesgo relativo mediano {100*np.median(values/ref-1):.2f}%')
