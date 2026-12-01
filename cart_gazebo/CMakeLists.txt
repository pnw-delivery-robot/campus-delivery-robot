cmake_minimum_required(VERSION 3.16)
project(cart_gazebo NONE)
find_package(ament_cmake REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(REPO_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/..)
set(WORLD ${CMAKE_CURRENT_BINARY_DIR}/worlds/test_track.sdf)
add_custom_command(
  OUTPUT ${WORLD}
  COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_world.py --lip 0.03 --sensors --out ${WORLD}
  DEPENDS ${REPO_ROOT}/tools/gen_world.py
  COMMENT "Generating test_track world")
add_custom_target(worlds ALL DEPENDS ${WORLD})
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/worlds config plugins DESTINATION share/${PROJECT_NAME})
ament_environment_hooks(${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/${PROJECT_NAME}.dsv.in)
ament_package()
