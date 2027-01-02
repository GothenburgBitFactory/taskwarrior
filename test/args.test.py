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
from basetest.utils import task_binary_location, which


class TestArgs(TestCase):
    def setUp(self):
        """Executed before each test in the class"""
        self.t = Task()

    def test_dash_dash_argument(self):
        """Test the -- argument"""
        self.t("add project:p pri:H +tag foo")

        code, out, err = self.t("_get 1.description")
        self.assertIn("foo\n", out, msg="add project:p pri:H +tag foo")

        self.t("1 modify project:p pri:H +tag -- foo")
        code, out, err = self.t("_get 1.description")
        self.assertIn("foo\n", out, msg="add project:p pri:H +tag -- foo")

        self.t("1 modify project:p pri:H -- +tag foo")
        code, out, err = self.t("_get 1.description")
        self.assertIn("+tag foo\n", out, msg="add project:p pri:H -- +tag foo")

        self.t("1 modify project:p -- pri:H +tag foo")
        code, out, err = self.t("_get 1.description")
        self.assertIn("pri:H +tag foo\n", out, msg="add project:p -- pri:H +tag foo")

        self.t("1 modify -- project:p pri:H +tag foo")
        code, out, err = self.t("_get 1.description")
        self.assertIn(
            "project:p pri:H +tag foo\n", out, msg="add -- project:p pri:H +tag foo"
        )

        self.t("1 modify -- project:p pri:H +tag foo --")
        code, out, err = self.t("_get 1.description")
        self.assertIn(
            "project:p pri:H +tag foo --\n",
            out,
            msg="add -- project:p pri:H +tag foo --",
        )


class TestIDPosition(TestCase):
    @classmethod
    def setUpClass(cls):
        """Executed once before any test in the class"""
        cls.t = Task()

        cls.t("add one")
        cls.t("add two")

    def test_id_read_cmd(self):
        """Test id before and after read command"""
        code, out, err = self.t("1 info")
        self.assertIn("one", out)
        self.assertNotIn("two", out)

        code, out, err = self.t("info 1")
        self.assertIn("one", out)
        self.assertNotIn("two", out)

    def test_id_write_cmd(self):
        """Test id before write command"""
        code, out, err = self.t("2 done")
        self.assertIn("Completed task 2", out)


class TestProgramName(TestCase):
    """The name of the program, as found through PATH, is not an argument"""

    def task_in_path(self, name):
        """A Task that is called by just this name"""
        t = Task(taskw=name)
        binary = os.path.abspath(which(task_binary_location()))
        os.symlink(binary, os.path.join(t.datadir, name))
        t.env["PATH"] = t.datadir + os.pathsep + t.env["PATH"]
        return t

    def test_report_named_like_program(self):
        """2015: Reports 'tasks' and 'task' do not hide the other commands"""
        t = self.task_in_path("task")
        t("add project:home foo")
        for name in ("tasks", "task"):
            t.config("report.{0}.columns".format(name), "description")

            code, out, err = t("projects")
            self.assertIn("home", out)
            code, out, err = t(name)
            self.assertIn("foo", out)

    def test_alias_named_like_program(self):
        """An alias 'task' is not applied to the program name"""
        t = self.task_in_path("task")
        t("add project:home foo")
        t.config("alias.task", "list")

        code, out, err = t("projects")
        self.assertIn("home", out)
        code, out, err = t("task")
        self.assertIn("foo", out)
        code, out, err = t("_get tw.args")
        self.assertEqual("task _get tw.args\n", out)

    def test_calendar_links(self):
        """Links named 'cal' and 'calendar' show the calendar"""
        for name in ("cal", "calendar"):
            code, out, err = self.task_in_path(name)("rc.weekstart:Monday")
            self.assertIn("Mo Tu We Th Fr Sa Su", out)


if __name__ == "__main__":
    from simpletap import TAPTestRunner

    unittest.main(testRunner=TAPTestRunner())

# vim: ai sts=4 et sw=4 ft=python
