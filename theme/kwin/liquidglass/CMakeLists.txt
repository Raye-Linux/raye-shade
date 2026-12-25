# Liquid Glass: the edges of the taskbar, Start, popups and menus bend what
# is behind them like a lens and catch the light. Drawn over KWin's own
# blur, only while the Liquid Glass add-on is on.
cmake_minimum_required(VERSION 3.22)
project(rift-liquidglass LANGUAGES CXX)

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

add_library(rift_liquidglass MODULE main.cpp liquidglass.cpp panes.cpp)
target_link_libraries(rift_liquidglass PRIVATE KWin::kwin KF6::ConfigCore)
install(TARGETS rift_liquidglass DESTINATION ${KDE_INSTALL_PLUGINDIR}/kwin/effects/plugins)

include(CTest)
if(BUILD_TESTING)
    add_executable(test_panes tests/test_panes.cpp panes.cpp)
    target_include_directories(test_panes PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    target_link_libraries(test_panes Qt6::Gui Qt6::Test)
    add_test(NAME rift_liquidglass_panes COMMAND test_panes)
endif()
