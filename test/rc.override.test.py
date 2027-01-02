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
import unittest

# Ensure python finds the local simpletap module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from basetest import Task, TestCase


class TestOverride(TestCase):

    def setUp(self):
        """Executed before each test in the class"""
        self.t = Task()
        self.t.config("regex", "0")
        self.t.config("verbose", "nothing")

    def test_override(self):
        """Verify override is displayed in 'show' command"""
        code, out, err = self.t("show regex")
        self.assertRegex(out, r"regex +0")

        code, out, err = self.t("rc.regex:1 show regex")
        self.assertRegex(out, r"regex +1")


class TestRCSegfault(TestCase):
    def setUp(self):
        """Executed before each test in the class"""
        self.t = Task()

    def test_rchyphen_before(self):
        "rc.hyphenated before"
        # This segfaults, ...
        code, our, err = self.t("rc.foo-bar:1 add Sample1")
        self.assertEqual(code, 0)

    def test_rchyphen_after(self):
        "rc.hyphenated after"
        # ... but this passes.
        code, our, err = self.t("add Sample1 rc.foo-bar:1")
        self.assertEqual(code, 0)


class Test2624(TestCase):
    def setUp(self):
        """Executed before each test in the class"""
        self.t = Task()
        self.t.env["TW_TEST_FOO"] = "bar"
        self.t.env["TW_TEST_BAR"] = "baz"
        self.t.env["TW_TEST_SPACE"] = os.path.join(self.t.datadir, "dir with space")
        self.t.env["HOME"] = os.path.join(self.t.datadir, "fakehome")
        self.t.env["USERPROFILE"] = self.t.env["HOME"]
        self.t.env.pop("TW_TEST_UNSET", None)

    def test_expand_override_values(self):
        """2624: rc overrides expand environment variables and leading tilde"""
        home = self.t.env["HOME"]
        space_dir = self.t.env["TW_TEST_SPACE"]
        cases = (
            ("rc.alias.foo=$TW_TEST_FOO", "alias.foo", "bar\n"),
            ("rc.alias.foo:$TW_TEST_FOO", "alias.foo", "bar\n"),
            ("rc.alias.foo=$TW_TEST_UNSET", "alias.foo", "\n"),
            ("rc.alias.foo=pre/$TW_TEST_UNSET/post", "alias.foo", "pre//post\n"),
            ("rc.alias.foo=~", "alias.foo", f"{home}\n"),
            ("rc.alias.foo=~/sub", "alias.foo", f"{home}/sub\n"),
            ("rc.alias.foo:~/sub", "alias.foo", f"{home}/sub\n"),
            ("rc.alias.foo=$TW_TEST_SPACE/sub", "alias.foo", f"{space_dir}/sub\n"),
            ("rc.alias.foo=~/dir with space", "alias.foo", f"{home}/dir with space\n"),
            ("rc.alias.foo=foo$", "alias.foo", "foo$\n"),
            ("rc.alias.foo=$", "alias.foo", "$\n"),
            ("rc.alias.foo=$$", "alias.foo", "$$\n"),
            ("rc.alias.foo=$/x", "alias.foo", "$/x\n"),
            ("rc.alias.foo=a~b", "alias.foo", "a~b\n"),
            ("rc.alias.foo=", "alias.foo", "\n"),
            ("rc.alias.foo:", "alias.foo", "\n"),
        )
        for override, key, expected in cases:
            with self.subTest(override=override):
                code, out, err = self.t(
                    f"rc.verbose:nothing '{override}' _get rc.{key}"
                )
                self.assertEqual(out, expected)

    def test_expand_multiple_overrides(self):
        """2624: multiple sequential rc overrides expand properly"""
        home = self.t.env["HOME"]
        code, out, err = self.t(
            "rc.verbose:nothing rc.alias.a=$TW_TEST_FOO rc.alias.b=~/x rc.alias.a=$TW_TEST_BAR _get rc.alias.a rc.alias.b"
        )
        self.assertEqual(out, f"baz {home}/x\n")

    def test_expand_data_location_override(self):
        """2624: rc.data.location override expands in config as well"""
        home = self.t.env["HOME"]
        self.t.env.pop("TASKDATA", None)
        code, out, err = self.t(
            "rc.verbose:nothing rc.data.location=~/td _get rc.data.location"
        )
        self.assertEqual(out, f"{home}/td\n")

        space_dir = self.t.env["TW_TEST_SPACE"]
        code, out, err = self.t(
            "rc.verbose:nothing rc.data.location=$TW_TEST_SPACE/td _get rc.data.location"
        )
        self.assertEqual(out, f"{space_dir}/td\n")


if __name__ == "__main__":
    from simpletap import TAPTestRunner

    unittest.main(testRunner=TAPTestRunner())

# vim: ai sts=4 et sw=4 ft=python
