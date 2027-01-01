////////////////////////////////////////////////////////////////////////////////
//
// Copyright 2026, Tomas Babej, Paul Beckingham, Federico Hernandez.
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included
// in all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
// OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
// THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.
//
// https://www.opensource.org/licenses/mit-license.php
//
////////////////////////////////////////////////////////////////////////////////

#include <cmake.h>
// cmake.h include header must come first

#include <Context.h>
#include <FS.h>
#include <tempdir.h>
#include <test.h>

////////////////////////////////////////////////////////////////////////////////
int TEST_NAME(int, char**) {
  UnitTest t(4);
  TempDir tmp;
  const std::string dir = tmp.path.string();

  // No default.theme in the searched directories: the built-in copy is used.
  Configuration missing;
  parseConfigurationDefaults(missing, {dir});
  t.is(missing.get("color.due"), "color1", "missing default.theme, color.due is built in");
  t.is(missing.get("weekstart"), "sunday", "missing default.theme, other defaults are set");

  // An installed default.theme is used instead of the built-in copy.
  File::write(dir + "/default.theme", std::string("color.due=blue\n"));
  Configuration installed;
  parseConfigurationDefaults(installed, {dir});
  t.is(installed.get("color.due"), "blue", "installed default.theme, color.due is read from it");
  t.notok(installed.has("color.overdue"), "installed default.theme, built-in copy is not used");

  return 0;
}

////////////////////////////////////////////////////////////////////////////////
