cmake_minimum_required(VERSION 3.16)
project(cart_description NONE)
find_package(ament_cmake REQUIRED)
set(REPO_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/..)
# The CAD meshes (written by `cad run cad/src/exports.py`) and a copy of the params for launch files and nodes
# (mount poses, sizes). The source of truth stays params/. The generated Gazebo model is at the tag gazebo-final.
install(DIRECTORY meshes DESTINATION share/${PROJECT_NAME})
install(FILES ${REPO_ROOT}/params/cart.yaml DESTINATION share/${PROJECT_NAME}/params)
ament_package()
