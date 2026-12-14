"""Offline Compass bus 1 track and bus 0 accelerator checks. Input from extraer.py."""
from pathlib import Path
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


# Working scales for offline validation only. Absolute distance is uncalibrated.
SPEED_STEP = .25
DISTANCE_STEP = .063


def frames(data, key):
  records = data[key]
  times = records["ns"] * 1e-9
  if np.any(np.diff(times) < 0):
    raise ValueError(f"{key}: timestamps must be ordered")
  return times, records["d"].astype(np.int32)


def align(times, counter, source_times, payload):
  """A counter alone repeats every 640 ms. Require a nearby matching frame too."""
  right = source_times.searchsorted(times)
  left = (right - 1).clip(0, len(source_times) - 1)
  right = right.clip(0, len(source_times) - 1)

  def matches(index):
    return (np.abs(source_times[index] - times) < .030) & (payload[index, 6] >> 4 == counter)

  use_left = matches(left)
  return payload[np.where(use_left, left, right)], use_left | matches(right)


def decode(position, motion):
  # Based on Chrysler private fusion, with a wider range field on the Compass.
  position = position.astype(np.int32, copy=False)
  motion = motion.astype(np.int32, copy=False)
  distance_raw = ((position[..., 4] & 15) << 8) | position[..., 5]
  speed_raw = ((motion[..., 2] & 3) << 8) | motion[..., 3]
  return distance_raw, speed_raw - 512, motion[..., 4] >> 2


def estimate_speed_step(times, gps, raw):
  # A dominant cluster of approaching objects at steady speed may be stationary scenery.
  # Estimate the factor without using the Chrysler DBC scale to select the cluster.
  estimates = []
  for j in range(1, len(gps) - 1):
    group = gps[j-1:j+2]
    if not (np.all(group[:, 3] == 1) and np.max(group[:, 2]) < .8 and np.ptp(group[:, 0]) < 2.5):
      continue
    if np.min(group[:, 1]) <= 8 or np.ptp(group[:, 1]) >= .5:
      continue
    nearby = raw[np.abs(times - gps[j, 0]) < .45]
    approaching = nearby[nearby < 0]
    if len(nearby) < 10 or len(approaching) < 20:
      continue
    center = np.median(approaching)
    if np.mean(np.abs(approaching - center) < 3) >= .5:
      estimates.append(-gps[j, 1] / center)
  return estimates


def tracks(data):
  times, reference = frames(data, "1_2c2_8")
  counter = reference[:, 6] >> 4
  pairs = []
  for slot in range(10):
    pos, pos_ok = align(times, counter, *frames(data, f"1_{0x2c2 + 2*slot:x}_8"))
    motion, motion_ok = align(times, counter, *frames(data, f"1_{0x2a2 + 2*slot:x}_8"))
    pairs.append((*decode(pos, motion), pos_ok & motion_ok))

  distance, speed, ids, valid = (np.stack(field, axis=1) for field in zip(*pairs, strict=True))
  ordered = np.sort(np.where(valid, ids, 0), axis=1)
  duplicates = np.sum((np.diff(ordered, axis=1) == 0) & (ordered[:, 1:] != 0))
  print(f"  frames {len(times)}, matched pairs {valid.sum()}/{valid.size}, duplicate nonzero IDs {duplicates}")

  usable = valid & (distance > 0) & (ids > 0)
  estimates = estimate_speed_step(times, data["gps"], np.where(usable, speed, 0))
  if estimates:
    print(f"  GPS speed step n={len(estimates)}, median={np.median(estimates):.5f} m/s per count")
  speed = speed * SPEED_STEP
  # A slot can be reassigned at any cycle. Exclude an entire window on ID change or missing cycle.
  if len(times) < 26:
    return
  elapsed = times[10:] - times[:-10]
  keep = sliding_window_view(usable, 11, axis=0).all(axis=-1)
  keep &= np.ptp(sliding_window_view(ids, 11, axis=0), axis=-1) == 0
  keep &= sliding_window_view((np.diff(counter) % 16) == 1, 10).all(axis=-1)[:, None]
  keep &= (np.abs(elapsed - .4) < .05)[:, None]
  expected = sliding_window_view(speed, 11, axis=0).mean(axis=-1)[keep]
  if not expected.size:
    return
  dt = np.broadcast_to(elapsed[:, None], keep.shape)[keep]
  # Combine adjacent valid 0.4 s windows to examine range scaling over a full second.
  long_ok = sliding_window_view(keep, 16, axis=0).all(axis=-1)
  long_dt = times[25:] - times[:-25]
  long_ok &= (np.abs(long_dt - 1) < .05)[:, None]
  long_dt = np.broadcast_to(long_dt[:, None], long_ok.shape)[long_ok]
  mean_speed = sliding_window_view(speed, 26, axis=0).mean(axis=-1)[long_ok]
  raw_rate = (distance[25:] - distance[:-25])[long_ok] / long_dt
  fast = (np.abs(mean_speed) > 5) & (np.abs(raw_rate) > 5)
  if fast.any():
    print(f"  range step n={fast.sum()}, median={np.median(mean_speed[fast]/raw_rate[fast]):.5f} m per count")
  for bits in (11, 12):
    raw = distance & ((1 << bits) - 1)
    observed = (raw[10:] - raw[:-10])[keep] * DISTANCE_STEP / dt
    error = np.abs(observed - expected)
    correlation = np.corrcoef(observed, expected)[0, 1] if np.std(expected) > .3 and np.std(observed) > 0 else np.nan
    print(f"  {bits} bits, n={len(error)}, r={correlation:.4f}, median={np.median(error):.3f} m/s, "
          f"p90={np.percentile(error, 90):.3f} m/s, >100 m/s={sum(error > 100)}")


def accelerator(data):
  times, pedal = frames(data, "0_1f0_8")
  values = (pedal[:, 0] << 3) | (pedal[:, 1] >> 5)
  valid = np.ones(len(times), dtype=bool)

  def following(key):
    ts, payload = frames(data, key)
    index = ts.searchsorted(times).clip(0, len(ts) - 1)
    valid[:] &= (ts[index] >= times) & (ts[index] - times < .050)
    return payload[index]

  engine = following("0_0fc_8")
  demand = ((engine[:, 2] & 31) << 3) | (engine[:, 3] >> 5)
  cruise = following("0_227_8")[:, 1] >> 4
  brake = (following("0_0fa_8")[:, 0] & 8) != 0
  inactive = valid & np.isin(cruise, [0, 1])
  active = valid & (cruise == 2)
  print(f"  state 0/1 within one count {sum(inactive & (np.abs(values-demand) <= 1))}/{inactive.sum()}, "
        f"brake and 1F0 positive {sum(valid & brake & (values > 0))}/{sum(valid & brake)}")
  if active.any():
    print(f"  state 2 n={active.sum()}, positive 1F0={sum(values[active]>0)}, positive FC={sum(demand[active]>0)}")


if __name__ == "__main__":
  for path in sorted(Path(sys.argv[1]).glob("[0-9].npz")):
    print(f"Route {path.stem}")
    with np.load(path) as data:
      tracks(data)
      accelerator(data)
