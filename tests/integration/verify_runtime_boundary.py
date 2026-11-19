"""Exercise exception handling across an ELF DSO on a worker thread."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import dev

dev.PROFILE = 'xclang-linux'
dev.compiler_env()
build = ROOT / 'build/runtime-boundary'
dev.run('cmake', '--fresh', '-S', ROOT / 'examples/runtime-boundary', '-B', build,
        '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Debug',
        '-DCMAKE_TOOLCHAIN_FILE=' + str(ROOT / 'cmake/toolchains/xclang-linux.cmake'))
dev.run('cmake', '--build', build)
distro = os.environ.get('CPPKITS_WSL_DISTRO', 'Ubuntu')
linux = dev.run('wsl.exe', '-d', distro, '--exec', 'wslpath', '-a', build.as_posix(), capture=True).strip()
dev.run('wsl.exe', '-d', distro, '--exec', linux + '/boundary_test')
print('PASS: 100 cross-DSO throw/catch/rethrow operations on a worker thread')
