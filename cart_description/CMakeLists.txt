cmake_minimum_required(VERSION 3.16)
project(cart_description NONE)
find_package(ament_cmake REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
# Regenerate the model from params/cart.yaml at build time, so a build always matches the params.
set(REPO_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/..)
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/models/cart)
# the model uses the CAD meshes as visuals when they exist: rebuild it when they change, or the installed
# model silently keeps its old look (and the LiDAR sees a different cart from the one in the repo)
file(GLOB CART_MESHES CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/meshes/*.glb)
add_custom_command(
  OUTPUT ${GEN_DIR}/model.sdf
  COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_model.py --params ${REPO_ROOT}/params/cart.yaml --out ${GEN_DIR} --sensors
  DEPENDS ${REPO_ROOT}/params/cart.yaml ${REPO_ROOT}/tools/gen_model.py ${CART_MESHES}
  COMMENT "Generating cart model from params/cart.yaml")
add_custom_target(cart_model ALL DEPENDS ${GEN_DIR}/model.sdf)
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/models DESTINATION share/${PROJECT_NAME})
# A copy of the params for launch files and nodes (mount poses, sizes). The source of truth stays params/.
install(FILES ${REPO_ROOT}/params/cart.yaml DESTINATION share/${PROJECT_NAME}/params)
ament_environment_hooks(${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/${PROJECT_NAME}.dsv.in)
ament_package()
