"""Tests of the shared pieces of src/: python -m unittest discover -s tests"""
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
import check_files  # noqa: E402
import geom  # noqa: E402
import simp  # noqa: E402
import slice as slicer  # noqa: E402


def stl(tris):
    return b'\0' * 80 + struct.pack('<I', len(tris)) + b''.join(
        struct.pack('<12fH', 0, 0, 0, *np.ravel(t), 0) for t in tris)


def cube(s=10.0):
    """The twelve triangles of a cube resting on the bed, facing outwards."""
    v = np.array([[x, y, z] for x in (0, s) for y in (0, s) for z in (0, s)], float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [v[list(t)] for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]


class CheckFiles(unittest.TestCase):
    def setUp(self):
        check_files.errors.clear()
        self.addCleanup(check_files.errors.clear)

    def test_a_cube_is_measured(self):
        m = check_files.measure('cube.stl', stl(cube()))
        np.testing.assert_allclose(m['size'], 10)
        self.assertAlmostEqual(m['cm3'], 1.0)
        self.assertEqual(m['holes'], 0)
        self.assertEqual(check_files.errors, [])

    def test_a_missing_triangle_leaves_open_edges(self):
        self.assertEqual(check_files.measure('open.stl', stl(cube()[:-1]))['holes'], 3)

    def test_a_cube_turned_inside_out_has_a_negative_volume(self):
        self.assertLess(check_files.measure('in.stl', stl([t[::-1] for t in cube()]))['cm3'], 0)

    def test_a_truncated_file_is_reported_and_does_not_stop_the_check(self):
        whole = stl(cube())
        for cut, left in ((-1, 11), (-75, 10), (90, 0), (40, 0)):
            with self.subTest(cut=cut):
                check_files.errors.clear()
                self.assertEqual(len(check_files.read('cut.stl', whole[:cut])), left)
                self.assertEqual(check_files.errors, ['cut.stl: truncated STL'])


class Sdf(unittest.TestCase):
    def test_a_round_cone_gives_true_distances(self):
        a, c = np.array([0.0, 0, 0]), np.array([10.0, 0, 0])
        # beside the middle, past each end and inside, for a plain capsule of radius 2
        x, y = np.array([5.0, -3, 14, 5]), np.array([6.0, 0, 0, 0])
        np.testing.assert_allclose(geom.round_cone(x, y, np.zeros(4), a, c, 2.0, 2.0), [4, 1, 2, -2])

    def test_a_smooth_union_only_adds_material_and_only_near_the_seam(self):
        a, b = np.array([1.0, 1.0, 0.0]), np.array([1.0, 5.0, 0.2])
        joined = geom.smin(a, b, 1.0)
        self.assertLess(joined[0], 1.0)
        self.assertEqual(joined[1], 1.0)
        np.testing.assert_array_equal(geom.smin(a, b, 0), np.minimum(a, b))
        np.testing.assert_allclose(geom.smax(a, b, 1.0), -geom.smin(-a, -b, 1.0))

    def test_a_sphere_becomes_a_solid_of_its_volume(self):
        g = geom.Grid([-12] * 3, [12] * 3, 0.5)
        s = g.sl([-12] * 3, [12] * 3)
        x, y, z = g.xyz(s)
        g.put(s, np.sqrt(x ** 2 + y ** 2 + z ** 2) - 10)
        solid = geom.to_manifold(g)
        self.assertEqual(solid.status().name, 'NoError')
        self.assertAlmostEqual(solid.volume() / (4 / 3 * np.pi * 1000), 1, delta=0.01)

    def test_a_bezier_starts_and_ends_at_its_ends(self):
        for n in (2, 3, 4):
            pts = np.random.default_rng(n).random((n, 3))
            line = geom.bez(pts, 9)
            np.testing.assert_allclose(line[[0, -1]], pts[[0, -1]])


class Optimiser(unittest.TestCase):
    def test_the_print_filter_keeps_only_what_has_something_below(self):
        design = np.zeros((6, 9))
        design[:, 2] = 1            # a column from the bed
        design[4, 6] = 1            # a block floating in the air
        printed = simp.AMFilter().forward(design)
        self.assertGreater(printed[5, 2], 0.9)
        self.assertLess(printed[4, 6], 0.1)

    def test_its_gradient_is_the_real_one(self):
        rng = np.random.default_rng(1)
        design, weight = rng.uniform(0.2, 0.8, (5, 6)), rng.random((5, 6))
        f = simp.AMFilter()
        f.forward(design)
        (grad,) = f.backward(weight)
        h = 1e-6
        for r, c in ((0, 0), (1, 3), (2, 5), (4, 2)):
            up, down = design.copy(), design.copy()
            up[r, c] += h
            down[r, c] -= h
            slope = ((f.forward(up) - f.forward(down)) * weight).sum() / (2 * h)
            self.assertAlmostEqual(grad[r, c], slope, places=5)

    def test_the_element_resists_stretching_and_not_moving(self):
        k = simp.ke_q4()
        np.testing.assert_allclose(k, k.T)
        np.testing.assert_allclose(k @ np.tile([1.0, 0.0], 4), 0, atol=1e-12)
        self.assertEqual((np.linalg.eigvalsh(k) > 1e-9).sum(), 5)      # 8 less the three rigid movements


class Slicer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = tmp.name
        change = mock.patch.object(slicer, 'flat', lambda kind, name: {'name': name})
        change.start()
        self.addCleanup(change.stop)

    def test_a_slicer_that_writes_nothing_is_a_clear_error_and_leaves_no_files(self):
        gone = subprocess.CompletedProcess([], 7, b'', b'no display')
        with mock.patch.object(slicer.subprocess, 'run', return_value=gone):
            with self.assertRaisesRegex(RuntimeError, 'ended with 7.*no display'):
                slicer.slice_stl('m.stl', self.out, 'p.3mf')
        self.assertEqual(os.listdir(self.out), [])

    def test_presets_take_what_they_inherit(self):
        presets = {'base': {'name': 'base', 'walls': '2', 'speed': '50'}, 'mine': {'name': 'mine', 'inherits': 'base', 'walls': '4'}}
        mock.patch.stopall()
        with mock.patch.object(slicer, 'find', lambda kind, name: name), mock.patch.object(slicer, 'load', lambda p: dict(presets[p])):
            real = FLAT('process', 'mine')
        self.assertEqual(real, {'name': 'mine', 'walls': '4', 'speed': '50'})


FLAT = slicer.flat

if __name__ == '__main__':
    unittest.main()
