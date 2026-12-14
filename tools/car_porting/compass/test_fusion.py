import unittest

import numpy as np

from tools.car_porting.compass.fusion import align, decode, estimate_speed_step


class TestCompassFusion(unittest.TestCase):
  def test_range_crossing_2048(self):
    # Route 6 range samples near 706.63 s. Test speed and ID separately with the 800 s motion sample.
    position = np.array([list(bytes.fromhex(h)) for h in ("000003a408035083", "000003a207fe60ff")], dtype=np.uint8)
    motion = np.array([list(bytes.fromhex("a6fe11f36602f8f2"))] * 2, dtype=np.uint8)
    distance, speed, ids = decode(position, motion)
    np.testing.assert_array_equal(distance, [2051, 2046])
    np.testing.assert_array_equal(speed, [-13, -13])
    np.testing.assert_array_equal(ids, [25, 25])

  def test_pairing(self):
    times = np.array([1., 1.04, 1.08, 1.72])
    source = np.array([.99, 1.05, 1.08])
    payload = np.zeros((3, 8), dtype=np.int32)
    payload[:, 6] = [0xf0, 0, 0x20]
    _, valid = align(times, np.array([15, 0, 1, 2]), source, payload)
    np.testing.assert_array_equal(valid, [True, True, False, False])

  def test_gps_reference(self):
    times = np.arange(0, 2, .04)
    raw = np.full((len(times), 10), -48)
    gps = np.array([[0., 12., .1, 1.], [1., 12., .1, 1.], [2., 12., .1, 1.]])
    self.assertEqual(estimate_speed_step(times, gps, raw), [.25])
    gps[1, 3] = 0
    self.assertEqual(estimate_speed_step(times, gps, raw), [])
