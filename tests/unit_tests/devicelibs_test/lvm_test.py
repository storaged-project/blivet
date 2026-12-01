import unittest
from types import SimpleNamespace
from unittest.mock import patch, mock_open

import blivet.devicelibs.lvm as lvm


class LVMTestCase(unittest.TestCase):

    @patch.object(lvm, "HAVE_LVMDEVICES", False)
    @patch.object(lvm, "_lvm_devices", {"/dev/vg/lv+data"})
    @patch.object(lvm.blockdev.lvm, "set_global_config")
    def test_legacy_filter_escapes_device_path(self, set_global_config):
        lvm._set_global_config()

        self.assertIn(r'filter=["a|/dev/vg/lv\\+data$|","r|.*|"]',
                      set_global_config.call_args.args[0])

    def test_determine_parent_lv_with_plus_in_name(self):
        vg = SimpleNamespace(name="vg")
        other_lv = SimpleNamespace(vg=vg, name="vg-+foo", lvname="+foo", display_lvname="+foo")
        pool = SimpleNamespace(vg=vg, name="vg-pool+data", lvname="pool+data", display_lvname="pool+data")
        metadata = SimpleNamespace(vg=vg, lvname="pool+data_tmeta", name_suffix=r"_[trc]meta(_[0-9]+)?")

        self.assertIs(lvm.determine_parent_lv(metadata, [other_lv, pool], {}), pool)

    def test_lvm_autoactivation(self):
        localconf = "global { event_activation = 0 }"

        with patch("blivet.devicelibs.lvm.open", mock_open(read_data=localconf)):
            # already disabled
            with self.assertRaises(RuntimeError):
                lvm.disable_lvm_autoactivation()

        localconf = ""
        with patch("blivet.devicelibs.lvm.open", mock_open(read_data=localconf)) as m:
            lvm.disable_lvm_autoactivation()
            m.assert_called_with("/etc/lvm/lvmlocal.conf", "a")
            handle = m()
            handle.write.assert_called_once_with("global { event_activation = 0 }")
            self.assertFalse(lvm.AUTO_ACTIVATION)

        localconf = "test\ntest"
        with patch("blivet.devicelibs.lvm.open", mock_open(read_data=localconf)) as m:
            # not disabled
            with self.assertRaises(RuntimeError):
                lvm.reenable_lvm_autoactivation()

        localconf = "# global { event_activation = 0 }"
        with patch("blivet.devicelibs.lvm.open", mock_open(read_data=localconf)) as m:
            # not disabled
            with self.assertRaises(RuntimeError):
                lvm.reenable_lvm_autoactivation()

        localconf = "test\nglobal { event_activation = 0 }"
        with patch("blivet.devicelibs.lvm.open", mock_open(read_data=localconf)) as m:
            lvm.reenable_lvm_autoactivation()
            m.assert_called_with("/etc/lvm/lvmlocal.conf", "w+")
            handle = m()
            handle.write.assert_called_once_with("test\n")
            self.assertTrue(lvm.AUTO_ACTIVATION)
