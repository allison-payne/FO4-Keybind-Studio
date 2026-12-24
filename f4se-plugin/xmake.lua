includes("lib/commonlibf4rd")

set_project("FO4KeybindStudioLive")
set_version("1.1.1")
set_license("MIT")

add_rules("mode.debug", "mode.releasedbg", "mode.release")
add_rules("plugin.vsxmake.autoupdate")

target("FO4KeybindStudioLive")
    add_rules("commonlibf4rd.plugin")
