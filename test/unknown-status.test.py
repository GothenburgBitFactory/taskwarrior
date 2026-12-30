#!/usr/bin/env python3
###############################################################################
#
# Copyright 2006 - 2026, Tomas Babej, Paul Beckingham, Federico Hernandez.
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

import json
import os
import sys
import unittest

# Ensure python finds the local simpletap module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from basetest import Task, TestCase

# "config" starts with the first letter of a known status, "xyz" does not.
UNKNOWN = ("config", "xyz")


class TestUnknownStatus(TestCase):
    def setUp(self):
        """Executed before each test in the class"""
        self.t = Task()
        self.t("add known project:home +seen")
        self.uuids = {}
        for status in UNKNOWN:
            self.uuids[status] = self.t.make_tc_task(
                status=status,
                description=f"record-{status}",
                project="secret",
                tag_hidden="x",
                entry="1700000000",
                modified="1700000000",
            )

    def exported(self):
        return {task["uuid"]: task for task in json.loads(self.t("export")[1])}

    def test_left_out_of_reports(self):
        """Reports and filters leave out tasks with an unknown status"""
        for report in ("all", "list"):
            with self.subTest(report=report):
                code, out, err = self.t(report)
                self.assertIn("known", out)
                self.assertNotIn("record-", out)

        for filter, count in (
            ("", 1),
            ("project:secret", 0),
            ("status.not:pending", 0),
            ("+COMPLETED", 0),
            ("+hidden", 0),
        ):
            with self.subTest(filter=filter):
                code, out, err = self.t(f"{filter} count")
                self.assertEqual(out.strip(), str(count))

    def test_left_out_of_other_commands(self):
        """Commands that load tasks without a filter leave them out too"""
        for command in ("projects", "_projects", "tags", "_tags"):
            with self.subTest(command=command):
                code, out, err = self.t.runSuccess(
                    f"rc.list.all.projects:1 rc.list.all.tags:1 {command}"
                )
                self.assertNotIn("secret", out)
                self.assertNotIn("hidden", out)

        code, out, err = self.t("stats")
        self.assertRegex(out, r"Total\s+1\n")

    def test_exported_unchanged(self):
        """Tasks with an unknown status are exported with that status"""
        tasks = self.exported()
        self.assertEqual(len(tasks), 3)
        for status, uuid in self.uuids.items():
            self.assertEqual(tasks[uuid]["status"], status)
            self.assertNotIn("end", tasks[uuid])

        code, out, err = self.t("project:secret export")
        self.assertEqual(len(json.loads(out)), 2)

        code, out, err = self.t("status:pending export")
        self.assertEqual(len(json.loads(out)), 1)

    def test_shown_by_uuid(self):
        """A UUID selects the task, and its status is shown as stored"""
        for status, uuid in self.uuids.items():
            with self.subTest(status=status):
                code, out, err = self.t(f"{uuid} info")
                self.assertRegex(out, rf"Status\s+{status.capitalize()}")
                code, out, err = self.t(f"{uuid} all")
                self.assertIn(f"record-{status}", out)
                code, out, err = self.t(f"_get {uuid}.status")
                self.assertEqual(out.strip(), status)

    def test_writes_are_refused(self):
        """Commands that write refuse a task with an unknown status"""
        before = self.exported()
        for status, uuid in self.uuids.items():
            for command in (
                "modify foo",
                "modify status:pending",
                "done",
                "delete",
                "purge",
                "start",
                "stop",
                "append foo",
                "prepend foo",
                "annotate foo",
                "denotate foo",
                "duplicate",
                "edit",
            ):
                with self.subTest(status=status, command=command):
                    code, out, err = self.t.runError(
                        f"rc.confirmation:off {uuid} {command}"
                    )
                    self.assertIn(
                        f"Task {uuid} has the unknown status '{status}', "
                        "so it cannot be changed.",
                        err,
                    )
        self.assertEqual(self.exported(), before)

    def test_refused_before_other_changes(self):
        """A refused command does not change the other tasks it matched"""
        before = self.exported()
        self.t.runError(f"rc.confirmation:off 1 {self.uuids['config']} done")
        self.assertEqual(self.exported(), before)

    def test_import_does_not_overwrite(self):
        """An import does not overwrite a task with an unknown status"""
        before = self.exported()
        uuid = self.uuids["config"]
        code, out, err = self.t.runError(
            "import -",
            input=f'{{"uuid":"{uuid}","status":"pending","description":"new"}}',
        )
        self.assertIn("has the unknown status 'config'", err)
        self.assertEqual(self.exported(), before)

    def test_import_exported(self):
        """An export with unknown statuses can be imported unchanged"""
        self.t.make_tc_task(
            status="config",
            description="record",
            tag_t="x",
            annotation_1700000001="note",
            orphan="value",
            due="1700000000",
            recur="weekly",
            **{f"dep_{self.uuids['xyz']}": "x"},
        )
        exported = self.t("export")[1]

        other = Task()
        # Defaults only apply to tasks that Taskwarrior understands.
        other.config("default.project", "default")
        code, out, err = other("import -", input=exported)
        self.assertIn("Imported 4 tasks", err)
        self.assertIn("Added 2 tasks with the unknown status 'config'", err)
        self.assertIn("Added 1 tasks with the unknown status 'xyz'", err)

        def by_uuid(text):
            tasks = {task["uuid"]: task for task in json.loads(text)}
            return {u: t for u, t in tasks.items() if t["status"] in UNKNOWN}

        self.assertEqual(by_uuid(other("export")[1]), by_uuid(exported))
        self.assertEqual(other("count")[1].strip(), "1")

        # Importing it again changes nothing.
        code, out, err = other("import -", input=exported)
        self.assertEqual(out.count(" skip "), 4)
        self.assertNotIn("unknown status", err)
        self.assertEqual(by_uuid(other("export")[1]), by_uuid(exported))

    def test_import_unknown_does_not_overwrite(self):
        """An imported unknown status does not replace an existing task"""
        before = self.exported()
        known = self.t("_get 1.uuid")[1].strip()
        for uuid in (known, self.uuids["config"]):
            with self.subTest(uuid=uuid):
                code, out, err = self.t.runError(
                    "import -",
                    input=f'{{"uuid":"{uuid}","status":"xyz","description":"new"}}',
                )
                self.assertIn(f"Task {uuid} already exists", err)
        self.assertEqual(self.exported(), before)

    def test_import_unknown_invalid_uuid(self):
        """An imported unknown status still needs a valid UUID"""
        code, out, err = self.t.runError(
            "import -", input='{"uuid":"bad","status":"xyz","description":"new"}'
        )
        self.assertIn("Not a valid UUID 'bad'", err)

    def test_import_unknown_undo(self):
        """Undo removes an imported task with an unknown status"""
        before = self.exported()
        self.t("import -", input='{"status":"xyz","description":"new"}')
        self.assertEqual(len(self.exported()), len(before) + 1)
        self.t("rc.confirmation:off undo")
        self.assertEqual(self.exported(), before)

    def test_cannot_be_written(self):
        """Only an import writes an unknown status"""
        for command in ("add foo status:config", "1 modify status:config"):
            with self.subTest(command=command):
                code, out, err = self.t.runError(command)
                self.assertIn("The status 'config' is not valid.", err)

    def test_dependencies(self):
        """A task with an unknown status neither blocks nor is blocked"""
        known = self.t("_get 1.uuid")[1].strip()
        self.t(f"1 modify depends:{self.uuids['config']}")
        self.t.make_tc_task(
            **{"status": "config", "description": "record", f"dep_{known}": "x"}
        )
        for tag in ("+BLOCKED", "+BLOCKING"):
            with self.subTest(tag=tag):
                code, out, err = self.t(f"{tag} count")
                self.assertEqual(out.strip(), "0")

    def test_child_of_unknown_parent(self):
        """A child can be completed when its parent has an unknown status"""
        uuid = self.t.make_tc_task(
            status="pending",
            description="child",
            parent=self.uuids["config"],
            imask="0",
            entry="1700000000",
        )
        self.t(f"rc.recurrence.confirmation:no {uuid} done")
        tasks = self.exported()
        self.assertEqual(tasks[uuid]["status"], "completed")
        self.assertNotIn("mask", tasks[self.uuids["config"]])


if __name__ == "__main__":
    from simpletap import TAPTestRunner

    unittest.main(testRunner=TAPTestRunner())

# vim: ai sts=4 et sw=4 ft=python
