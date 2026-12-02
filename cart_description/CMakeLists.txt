cmake_minimum_required(VERSION 3.16)
project(cart_description NONE)
find_package(ament_cmake REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
# Regenerate the model from params/cart.yaml at build time, so a build always matches the params.
set(REPO_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/..)
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/models/cart)
add_custom_command(
  OUTPUT ${GEN_DIR}/model.sdf
  COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_model.py --params ${REPO_ROOT}/params/cart.yaml --out ${GEN_DIR} --sensors
  DEPENDS ${REPO_ROOT}/params/cart.yaml ${REPO_ROOT}/tools/gen_model.py
  COMMENT "Generating cart model from params/cart.yaml")
# What-if model until the steering decision (RG-D7): stall torque cap and lower tyre grip, the only
# settings at which the cart turns in simulation. Used by the *_whatif campus worlds. Never a claim.
# ToF at 25 Hz instead of 100 Hz: each ToF beam is a render pass, and the campus is CPU-bound.
set(WHATIF_DIR ${CMAKE_CURRENT_BINARY_DIR}/models/cart_turn_whatif)
add_custom_command(
  OUTPUT ${WHATIF_DIR}/model.sdf
  COMMAND ${Python3_EXECUTABLE} ${REPO_ROOT}/tools/gen_model.py --params ${REPO_ROOT}/params/cart.yaml --out ${WHATIF_DIR}
          --sensors --torque-limit 2.26 --grip 0.5 --tof-rate 25
  DEPENDS ${REPO_ROOT}/params/cart.yaml ${REPO_ROOT}/tools/gen_model.py
  COMMENT "Generating the turning what-if cart model")
add_custom_target(cart_model ALL DEPENDS ${GEN_DIR}/model.sdf ${WHATIF_DIR}/model.sdf)
install(DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/models DESTINATION share/${PROJECT_NAME})
# A copy of the params for launch files and nodes (mount poses, sizes). The source of truth stays params/.
install(FILES ${REPO_ROOT}/params/cart.yaml DESTINATION share/${PROJECT_NAME}/params)
ament_environment_hooks(${CMAKE_CURRENT_SOURCE_DIR}/env-hooks/${PROJECT_NAME}.dsv.in)
ament_package()
