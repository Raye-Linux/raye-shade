# Motion blur cursor: a soft streak behind the pointer while it moves,
# only while the add-on is on in Settings > Mouse.
cmake_minimum_required(VERSION 3.22)
project(rift-cursorblur LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

# KWin's headers are C++20
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 REQUIRED COMPONENTS Core DBus Gui Quick Test Widgets)
find_package(KF6 REQUIRED COMPONENTS Config)
find_package(KWin REQUIRED)

add_library(rift_cursorblur MODULE main.cpp cursorblur.cpp trail.cpp)
target_link_libraries(rift_cursorblur PRIVATE KWin::kwin KF6::ConfigCore)
install(TARGETS rift_cursorblur DESTINATION ${KDE_INSTALL_PLUGINDIR}/kwin/effects/plugins)

include(CTest)
if(BUILD_TESTING)
    add_executable(test_trail tests/test_trail.cpp trail.cpp)
    target_include_directories(test_trail PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    target_link_libraries(test_trail Qt6::Core Qt6::Test)
    add_test(NAME rift_cursorblur_trail COMMAND test_trail)
endif()
