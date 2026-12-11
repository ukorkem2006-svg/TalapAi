import socket
import unittest

import launcher


class LauncherTests(unittest.TestCase):
    def test_ensure_flask_works(self):
        launcher.ensure_flask()

    def test_find_free_port_skips_busy_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen(1)
            taken = busy.getsockname()[1]
            port = launcher.find_free_port(taken)
            self.assertGreater(port, taken)

    def test_default_port_is_not_airplay_port(self):
        self.assertNotEqual(launcher.find_free_port.__defaults__[0], 5000)

    def test_vendor_folder_has_flask_and_no_binaries(self):
        self.assertTrue((launcher.VENDOR / "flask" / "__init__.py").exists())
        binaries = list(launcher.VENDOR.rglob("*.so")) + list(launcher.VENDOR.rglob("*.pyd"))
        self.assertEqual(binaries, [])

    def test_virtualenv_detection_matches_prefixes(self):
        import sys
        self.assertEqual(launcher._in_virtualenv(), sys.prefix != sys.base_prefix)
