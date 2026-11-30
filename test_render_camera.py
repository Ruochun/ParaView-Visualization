"""Camera policy tests without requiring a ParaView installation."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.auto_reset = True
        self.view = types.SimpleNamespace(
            ViewSize=[2019, 1139], CameraPosition=[0, 2, -0.05],
            CameraFocalPoint=[0, 0, -0.05])
        simple = types.ModuleType("paraview.simple")
        simple.ResetSession = self.reset_session
        simple._DisableFirstRenderCameraReset = self.disable_reset
        simple.ResetCamera = self.fit_camera
        simple.RenderAllViews = self.render
        fake = {"paraview": types.ModuleType("paraview"), "paraview.simple": simple}
        spec = importlib.util.spec_from_file_location(
            "camera_test_renderer", Path(__file__).with_name("paraview_render_all.py"))
        self.renderer = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, fake):
            spec.loader.exec_module(self.renderer)

    def reset_session(self):
        self.auto_reset = True

    def disable_reset(self):
        self.auto_reset = False

    def fit_camera(self, view):
        view.CameraFocalPoint = [0, 0, 0.4]

    def render(self):
        if self.auto_reset:
            self.fit_camera(self.view)

    def test_saved_camera_survives_first_render_and_next_job(self):
        for _ in range(2):
            self.renderer._reset()
            self.renderer._apply_camera_and_view(self.view, {}, {})
            self.renderer.RenderAllViews()
            self.assertEqual(self.view.CameraFocalPoint, [0, 0, -0.05])
            self.assertEqual(self.view.CameraPosition, [0, 2, -0.05])

    def test_explicit_camera_survives_first_render(self):
        self.renderer._reset()
        self.renderer._apply_camera_and_view(
            self.view, {"camera": {"focal_point": [1, 2, 3]}}, {})
        self.renderer.RenderAllViews()
        self.assertEqual(self.view.CameraFocalPoint, [1, 2, 3])

    def test_explicit_reset_and_mesh_csv_defaults_still_fit(self):
        for job, reset_default in (({"reset_camera": True}, False), ({}, True)):
            with self.subTest(job=job, reset_default=reset_default):
                self.view.CameraFocalPoint = [0, 0, -0.05]
                self.renderer._reset()
                self.renderer._apply_camera_and_view(
                    self.view, job, {}, reset_default=reset_default)
                self.renderer.RenderAllViews()
                self.assertEqual(self.view.CameraFocalPoint, [0, 0, 0.4])


if __name__ == "__main__":
    unittest.main()
