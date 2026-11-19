"""Compare inline and out-of-line DLL TLS accessors with Windows xclang."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import dev

parser = argparse.ArgumentParser()
parser.add_argument('--msvc-abi', action='store_true')
args = parser.parse_args()
dev.PROFILE = 'xclang-dll'
dev.compiler_env()
flags = ['-DCMAKE_TOOLCHAIN_FILE=' + str(ROOT / 'cmake/toolchains/xclang-windows.cmake')]
if args.msvc_abi:
    compiler = Path(dev.ENV['CPPKITS_XCLANG_TOOLCHAIN']).parents[3] / 'bin/clang-cl.exe'
    dev.PROFILE = 'msvc-dll'
    dev.compiler_env()
    flags = ['-DCMAKE_CXX_COMPILER=' + compiler.as_posix(),
             '-DCMAKE_CXX_COMPILER_TARGET=x86_64-pc-windows-msvc',
             '-DCMAKE_CXX_FLAGS=/EHsc /clang:-stdlib=platform',
             '-DCMAKE_EXE_LINKER_FLAGS=/NODEFAULTLIB:ucrt.lib',
             '-DCMAKE_SHARED_LINKER_FLAGS=/NODEFAULTLIB:ucrt.lib']
build = ROOT / ('build/mdc-boundary-msvc-abi' if args.msvc_abi else 'build/mdc-boundary')
dev.run('cmake', '--fresh', '-S', ROOT / 'examples/mdc-boundary', '-B', build,
        '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Debug', *flags)
dev.run('cmake', '--build', build)
for variant, expected in (('inline', 0 if args.msvc_abi else 1), ('outlined', 0)):
    result = subprocess.run([str(build / f'test_{variant}.exe')], env=dev.ENV,
                            capture_output=True, text=True, timeout=30)
    print(variant, result.returncode, result.stdout, result.stderr)
    if result.returncode != expected:
        raise RuntimeError(f'{variant}: expected exit {expected}, got {result.returncode}')
print('PASS: MSVC ABI shares inline TLS' if args.msvc_abi else
      'PASS: reproduced split TLS; out-of-line accessor shares TLS and preserves thread isolation')
