# Leafish native extension (leafish._native)

find_package(pybind11 CONFIG REQUIRED)

set(LEAFISH_NATIVE_SOURCES
    src/bindings.cpp
    src/leafish_client.cpp
)

set(LEAFISH_NATIVE_HEADERS
    include/leafish_client.hpp
)

Python_add_library(_native MODULE ${LEAFISH_NATIVE_SOURCES} ${LEAFISH_NATIVE_HEADERS})

target_include_directories(_native PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CMAKE_CURRENT_SOURCE_DIR}/../external/Botcraft/botcraft/include
    ${CMAKE_CURRENT_SOURCE_DIR}/../external/Botcraft/protocolCraft/include
)

target_link_libraries(_native PRIVATE
    botcraft
    protocolcraft
    pybind11::module
)

set_target_properties(_native PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../leafish"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../leafish"
)

if(MSVC)
    target_compile_options(_native PRIVATE /utf-8)
endif()
