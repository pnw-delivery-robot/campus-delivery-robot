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
# Campus worlds: <name> <cart model> <lighting>. 12 people, 60 pieces of street furniture, seed 1.
set(CAMPUS_VARIANTS
  "pnw_hammond cart day"
  "pnw_hammond_dusk cart dusk"
  "pnw_hammond_night cart night")
set(CAMPUS_OUTPUTS "")
# building fronts and tree crowns (looks only): pictures and shapes made with Blender, committed
file(GLOB CAMPUS_ASSETS ${REPO_ROOT}/worlds_src/assets/facades/* ${REPO_ROOT}/worlds_src/assets/trees/*)
set(CAMPUS_DATA ${CMAKE_CURRENT_BINARY_DIR}/campus)
foreach(v ${CAMPUS_VARIANTS})
  separate_arguments(parts UNIX_COMMAND "${v}")
  list(GET parts 0 wname)
  list(GET parts 1 wmodel)
  list(GET parts 2 wlight)
  set(out ${CMAKE_CURRENT_BINARY_DIR}/worlds/${wname}.sdf)
  add_custom_command(
    OUTPUT ${out}
    COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_campus.py --sensors --world ${out} --no-map
            --model ${wmodel} --lighting ${wlight} --clutter 60 --seed 1 --pedestrians 12
            --graph ${CAMPUS_DATA}/pnw_hammond.geojson --route-json ${CAMPUS_DATA}/route_sulb_calumet.json
            --truth-json ${CAMPUS_DATA}/truth.json --ground-model-out ${CMAKE_CURRENT_BINARY_DIR}/models
            --levels-out ${CAMPUS_DATA}/levels.npz
    DEPENDS ${REPO_ROOT}/tools/gen_campus.py ${REPO_ROOT}/tools/campus_ground.py
            ${REPO_ROOT}/tools/campus_buildings.py ${REPO_ROOT}/tools/campus_furniture.py
            ${REPO_ROOT}/tools/campus_paint.py ${REPO_ROOT}/tools/campus_roads.py
            ${REPO_ROOT}/tools/campus_looks.py ${CAMPUS_ASSETS}
            ${REPO_ROOT}/worlds_src/indiana/car_outline_2023_route.json
            ${REPO_ROOT}/worlds_src/pnw_hammond_building_details.yaml
            ${REPO_ROOT}/worlds_src/pnw_hammond_osm.json ${REPO_ROOT}/worlds_src/pnw_hammond_trees.json
            ${REPO_ROOT}/worlds_src/indiana/car_surface_2018.png
            ${REPO_ROOT}/worlds_src/indiana/building_heights_2018.json
            ${REPO_ROOT}/worlds_src/pnw_hammond_extra.yaml ${REPO_ROOT}/worlds_src/indiana/meta.json
            ${REPO_ROOT}/worlds_src/indiana/campus_ortho_2023.jpg
            ${REPO_ROOT}/worlds_src/indiana/route_ortho_2023_15cm.jpg
    COMMENT "Generating campus world ${wname}")
  list(APPEND CAMPUS_OUTPUTS ${out})
endforeach()
add_custom_target(worlds ALL DEPENDS ${WORLD} ${CAMPUS_OUTPUTS})
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/worlds ${CMAKE_CURRENT_BINARY_DIR}/campus ${CMAKE_CURRENT_BINARY_DIR}/models config DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/pedestrians.py scripts/route_follower.py DESTINATION lib/${PROJECT_NAME})
# Gazebo systems written in Python (the lawn's rolling resistance); found through GZ_SIM_SYSTEM_PLUGIN_PATH
install(FILES plugins/terrain_drag.py DESTINATION share/${PROJECT_NAME}/plugins)
ament_environment_hooks(${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/${PROJECT_NAME}.dsv.in)
ament_package()
