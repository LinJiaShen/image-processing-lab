cmake_minimum_required(VERSION 3.20)
project(image_processing_lab LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
option(IPL_SANITIZE "Enable address and undefined behavior sanitizers" OFF)
if(IPL_SANITIZE)
  set(IPL_SANITIZERS address,undefined)
  if(WIN32 AND CMAKE_CXX_COMPILER MATCHES "zig[.]exe$")
    set(IPL_SANITIZERS undefined)
    message(STATUS "Zig on Windows: enabling verified UBSan instrumentation")
  endif()
  add_compile_options("-fsanitize=${IPL_SANITIZERS}" -fno-sanitize-recover=all -fno-omit-frame-pointer)
  add_link_options("-fsanitize=${IPL_SANITIZERS}")
endif()
add_library(ipl OBJECT src/filters.cc src/isp.cc src/fixed.cc)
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
