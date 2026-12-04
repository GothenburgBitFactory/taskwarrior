#!/usr/bin/env python3
###############################################################################
#
# Copyright 2006 - 2021, Tomas Babej, Paul Beckingham, Federico Hernandez.
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included
# in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
# OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
# THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# https://www.opensource.org/licenses/mit-license.php
#
###############################################################################

import sys
import os
import shutil
import tempfile
import unittest

# Ensure python finds the local simpletap module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from basetest import Task, TestCase
from basetest.utils import task_binary_location

THEME = "relocated.theme"


@unittest.skipUnless(
    sys.platform.startswith("linux"),
    "only Linux looks for files relative to the executable",
)
class TestIncludeRelativeToExecutable(TestCase):
    """A file named by 'include' is also looked for relative to the executable
    (<prefix>/bin/task finds <prefix>/share/doc/task/rc), so that an install tree
    unpacked somewhere other than the prefix it was built for keeps working.
    """

    def setUp(self):
        self.prefix = tempfile.mkdtemp(prefix="task_prefix_")
        self.addCleanup(shutil.rmtree, self.prefix, ignore_errors=True)

        rcdir = os.path.join(self.prefix, "share", "doc", "task", "rc")
        os.makedirs(rcdir)
        with open(os.path.join(rcdir, THEME), "w") as fh:
            fh.write("default.project=FromRelocatedTheme\n")

        self.relocated = self.install_binary("bin")

    def install_binary(self, dirname):
        """Put the binary at <prefix>/<dirname>/task and return that path."""
        os.makedirs(os.path.join(self.prefix, dirname))
        path = os.path.join(self.prefix, dirname, "task")

        # The kernel reports the real path of the executable, which for a symlink
        # is the link's target, so hard link (or copy) the binary into the prefix.
        original = shutil.which(task_binary_location())
        try:
            os.link(original, path)
        except OSError:
            shutil.copy2(original, path)
        return path

    def task_including_theme(self, taskw):
        """A Task using the given binary, whose taskrc includes the theme."""
        t = Task(taskw=taskw)
        # Includes are a special case that cannot be set via "task config"
        with open(t.taskrc, "a") as fh:
            fh.write("include " + THEME + "\n")
        return t

    def test_relocated_install_finds_include(self):
        """The include is found next to the executable"""
        t = self.task_including_theme(self.relocated)
        code, out, err = t("show default.project")
        self.assertIn("FromRelocatedTheme", out)

    def test_symlink_to_relocated_install_finds_include(self):
        """Running through a symlink, as in ~/.local/bin/task, uses the real location"""
        linkdir = tempfile.mkdtemp(prefix="task_link_")
        self.addCleanup(shutil.rmtree, linkdir, ignore_errors=True)
        link = os.path.join(linkdir, "task")
        os.symlink(self.relocated, link)

        t = self.task_including_theme(link)
        code, out, err = t("show default.project")
        self.assertIn("FromRelocatedTheme", out)

    def test_executable_not_in_bin_does_not_find_include(self):
        """Only <prefix>/bin/task is taken to be in an install tree"""
        t = self.task_including_theme(self.install_binary("sbin"))
        code, out, err = t.runError("show default.project")
        self.assertIn("Could not find file", err)
        self.assertIn(THEME, err)

    def test_binary_outside_install_tree_does_not_find_include(self):
        """Control: the same include fails when no install tree is next to the binary"""
        t = self.task_including_theme(shutil.which(task_binary_location()))
        code, out, err = t.runError("show default.project")
        self.assertIn("Could not find file", err)
        self.assertIn(THEME, err)


if __name__ == "__main__":
    from simpletap import TAPTestRunner

    unittest.main(testRunner=TAPTestRunner())

# vim: ai sts=4 et sw=4 ft=python
