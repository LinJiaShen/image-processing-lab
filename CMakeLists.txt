cmake_minimum_required(VERSION 3.20)
project(image_processing_lab LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
option(IPL_SANITIZE "Enable address and undefined behavior sanitizers" OFF)
if(IPL_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
  if(WIN32 AND CMAKE_CXX_COMPILER MATCHES "zig[.]exe$")
    message(STATUS "Zig on Windows: UBSan verified; ASan coverage unverified")
  else()
    add_compile_options(-fno-sanitize-recover=all)
  endif()
endif()
add_library(ipl OBJECT src/filters.cc src/isp.cc src/fixed.cc src/fixed_study.cc src/streaming.cc)
target_include_directories(ipl PUBLIC include)
add_executable(ipl_kernel apps/kernel.cc)
target_link_libraries(ipl_kernel PRIVATE ipl)
target_compile_definitions(ipl_kernel PRIVATE
  IPL_COMPILER="${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}"
  IPL_FLAGS="${CMAKE_CXX_FLAGS} ${CMAKE_CXX_FLAGS_RELEASE}"
  IPL_BUILD="$<CONFIG>")
enable_testing()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
foreach(suite analytic opencv integer integration)
  add_test(NAME ${suite} COMMAND "${Python3_EXECUTABLE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/tests/verify.py" "$<TARGET_FILE:ipl_kernel>" ${suite})
endforeach()


add_executable(fixed_arithmetic tests/fixed_arithmetic.cc)
target_link_libraries(fixed_arithmetic PRIVATE ipl)
add_test(NAME fixed_arithmetic COMMAND fixed_arithmetic)
add_test(NAME phase2 COMMAND "${Python3_EXECUTABLE}"
  "${CMAKE_CURRENT_SOURCE_DIR}/tests/phase2_verify.py" "$<TARGET_FILE:ipl_kernel>")
