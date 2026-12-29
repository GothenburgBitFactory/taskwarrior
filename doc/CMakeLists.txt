cmake_minimum_required (VERSION 3.22...4.0)
message ("-- Configuring man pages")
set (man_FILES task-color.5 task-iterative.5 task-sync.5 taskrc.5 task.1)
foreach (man_FILE ${man_FILES})
  configure_file (
    man/${man_FILE}.in
    man/${man_FILE})
endforeach (man_FILE)

install (DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/man/   DESTINATION ${TASK_MAN1DIR}
                                                      FILES_MATCHING PATTERN "*.1")
install (DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/man/   DESTINATION ${TASK_MAN5DIR}
                                                      FILES_MATCHING PATTERN "*.5")
install (DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/rc/    DESTINATION ${TASK_RCDIR})

# These files used to be installed here by default, and a .taskrc can include them
# by their absolute path, so keep a copy for now.
if (TASK_RCDIR STREQUAL "share/task/rc")
  install (DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/rc/  DESTINATION ${TASK_DOCDIR}/rc)
endif (TASK_RCDIR STREQUAL "share/task/rc")

install (FILES ${CMAKE_CURRENT_SOURCE_DIR}/ref/task-ref.pdf DESTINATION ${TASK_DOCDIR})
