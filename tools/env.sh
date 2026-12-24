# Shared settings of the shell scripts. Source this file. Do not run it.
# You can set each RB_ variable before you run a script.
rb_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)      # the repository
RB_DISTRO=${RB_DISTRO:-Rattlebox}                             # WSL distribution (Windows only)
RB_HOME=${RB_HOME:-$HOME/rb}                                  # Rattle checkout and build workspaces
RB_RATTLE_REPO=$RB_HOME/rattle                                # the Rattle repository
RB_RATTLE=$RB_RATTLE_REPO/rattle                              # its Bazel module
RB_WS_ROOT=$RB_HOME/ws
RB_JOBS=${RB_JOBS:-3}
RB_RATTLE_COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
[ -f "$HOME/.cargo/env" ] && . "$HOME/.cargo/env"

# Sets the graphics variables. WSLg needs the Windows GPU libraries; native Linux needs nothing.
rb_gpu_env() {
    export DISPLAY=${DISPLAY:-:0}
    if [ -d /usr/lib/wsl/lib ]; then
        export LD_LIBRARY_PATH=/usr/lib/wsl/lib GALLIUM_DRIVER=d3d12
        export MESA_D3D12_DEFAULT_ADAPTER_NAME=${MESA_D3D12_DEFAULT_ADAPTER_NAME:-NVIDIA}
    fi
}
