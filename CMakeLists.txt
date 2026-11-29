# Leafish top-level CMake build.
#
# Builds the Botcraft engine (pinned via Git submodule in external/Botcraft)
# and the `leafish._native` pybind11 extension.
#
# Key options:
#   LEAFISH_GAME_VERSION  - Minecraft version to target (default: Botcraft "latest")
#   LEAFISH_BUILD_TESTS   - Build Leafish C++/pytest tests
#   BUILD_PYTHON_EXT      - Build the Python extension module (default ON)

cmake_minimum_required(VERSION 3.19)

if(LEAFISH_GAME_VERSION)
    set(BOTCRAFT_GAME_VERSION "${LEAFISH_GAME_VERSION}" CACHE STRING "Minecraft version" FORCE)
endif()

project(Leafish LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(LEAFISH_BUILD_TESTS "Build Leafish tests" OFF)
option(BUILD_PYTHON_EXT "Build the leafish._native Python extension" ON)

# Locate pybind11 + Python. When built through scikit-build-core these are
# provided by the build environment.
find_package(pybind11 CONFIG QUIET)
if(NOT pybind11_FOUND)
    # Allow building outside scikit-build (e.g. manual cmake configure).
    include(FetchContent)
    FetchContent_Declare(
        pybind11
        GIT_REPOSITORY https://github.com/pybind/pybind11.git
        GIT_TAG v2.13.6
    )
    FetchContent_MakeAvailable(pybind11)
endif()

find_package(Python COMPONENTS Interpreter Development.Module QUIET)
if(NOT Python_FOUND)
    message(FATAL_ERROR "Python interpreter with development headers is required")
endif()

# Botcraft/Asio use thread_local; the default initial-exec TLS model
# cannot be relocated into a shared object by ld.bfd
# (R_X86_64_TPOFF32 / "failed to set dynamic section sizes").
# Force the global-dynamic TLS model on ELF platforms.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND NOT CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")
    add_compile_options(-ftls-model=global-dynamic)
endif()

# Botcraft engine (submodule). Static libs keep the wheel self-contained.
set(BOTCRAFT_USE_OPENGL_GUI OFF CACHE BOOL "" FORCE)
set(BOTCRAFT_USE_IMGUI OFF CACHE BOOL "" FORCE)
set(BOTCRAFT_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(BOTCRAFT_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(BOTCRAFT_BUILD_DOC OFF CACHE BOOL "" FORCE)
set(PROTOCOLCRAFT_STATIC ON CACHE BOOL "" FORCE)
set(BOTCRAFT_STATIC ON CACHE BOOL "" FORCE)

if(NOT EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/external/Botcraft/CMakeLists.txt")
    message(FATAL_ERROR
        "Botcraft submodule is missing. Run:\n"
        "  git submodule update --init --recursive")
endif()

add_subdirectory(external/Botcraft)

if(BUILD_PYTHON_EXT)
    add_subdirectory(native)
endif()

# The engine static libs are linked into the shared _native module, so
# they must be position-independent and use a TLS model that is valid
# inside a shared object. Asio/Botcraft use thread_local; the default
# local-exec model produces R_X86_64_TPOFF32 link errors under ld.bfd.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND NOT CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")
    foreach(engine_target botcraft protocolCraft _native)
        if(TARGET ${engine_target})
            set_target_properties(${engine_target} PROPERTIES POSITION_INDEPENDENT_CODE ON)
            target_compile_options(${engine_target} PRIVATE -ftls-model=global-dynamic)
        endif()
    endforeach()
endif()
