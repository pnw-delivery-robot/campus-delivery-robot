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
set(CAMPUS ${CMAKE_CURRENT_BINARY_DIR}/worlds/pnw_hammond.sdf)
add_custom_command(
  OUTPUT ${CAMPUS}
  COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_campus.py --sensors --world ${CAMPUS}
          --graph ${CMAKE_CURRENT_BINARY_DIR}/graphs/pnw_hammond.geojson --no-map
  DEPENDS ${REPO_ROOT}/tools/gen_campus.py ${REPO_ROOT}/worlds_src/pnw_hammond_osm.json
          ${REPO_ROOT}/worlds_src/pnw_hammond_extra.yaml
  COMMENT "Generating PNW Hammond campus world")
add_custom_target(worlds ALL DEPENDS ${WORLD} ${CAMPUS})
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/worlds config plugins DESTINATION share/${PROJECT_NAME})
ament_environment_hooks(${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/${PROJECT_NAME}.dsv.in)
ament_package()
