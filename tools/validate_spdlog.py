"""Build pinned spdlog sources, optionally applying the MDC compatibility patch."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import dev

ROOT = dev.ROOT
SOURCE = ROOT / '.tools/spdlog'
COMMIT = '79524ddd08a4ec981b7fea76afd08ee05f83755d'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('profile', choices=('msvc-dll', 'xclang-dll', 'xclang-linux'))
    parser.add_argument('--mdc-fix', action='store_true', help='Apply the compiled-library MDC fix in a separate worktree')
    parser.add_argument('--msvc-abi', action='store_true', help='Use xclang clang-cl with MSVC ABI and MSVC-built dependencies (Windows only)')
    args = parser.parse_args()
    if args.msvc_abi and (args.profile != 'xclang-dll' or args.mdc_fix):
        parser.error('--msvc-abi requires xclang-dll without --mdc-fix')
    dev.PROFILE = args.profile
    dev.prepare()
    dev.compiler_env()
    if args.msvc_abi:
        xclang_root = Path(dev.ENV['CPPKITS_XCLANG_TOOLCHAIN']).parents[3]
        dev.PROFILE = 'msvc-dll'
        dev.compiler_env()
    if not (SOURCE / '.git').exists():
        dev.run('git', 'clone', '--depth', '1', '--branch', 'v1.17.0',
                'https://github.com/gabime/spdlog.git', SOURCE)
    actual = dev.run('git', '-C', SOURCE, 'rev-parse', 'HEAD', capture=True).strip()
    if actual != COMMIT:
        raise RuntimeError(f'Unexpected spdlog commit: {actual}')
    dev.run('git', '-C', SOURCE, 'diff', '--exit-code', 'HEAD', '--')
    source = SOURCE
    if args.mdc_fix:
        source = ROOT / '.tools/spdlog-mdc'
        patch = ROOT / 'examples/spdlog/mdc-shared-context.patch'
        if not source.exists():
            dev.run('git', '-C', SOURCE, 'worktree', 'add', '--detach', source, COMMIT)
        if dev.run('git', '-C', source, 'rev-parse', 'HEAD', capture=True).strip() != COMMIT:
            raise RuntimeError('Unexpected MDC worktree revision')
        diff = subprocess.check_output(['git', '-C', str(source), 'diff', 'HEAD', '--'], env=dev.ENV)
        if not diff:
            dev.run('git', '-C', source, 'apply', patch)
        elif diff != patch.read_bytes():
            raise RuntimeError('MDC worktree has unexpected changes; refusing to overwrite')
    build = ROOT / 'build/spdlog' / (args.profile + ('-mdc' if args.mdc_fix else '-msvc-abi' if args.msvc_abi else ''))
    build.mkdir(parents=True, exist_ok=True)
    log = (build / 'validation.log').open('w', encoding='utf-8')

    def execute(*command, cwd=ROOT, check=True):
        print('+', ' '.join(map(str, command)), flush=True)
        log.write('+ ' + ' '.join(map(str, command)) + '\n')
        proc = subprocess.Popen(list(map(str, command)), cwd=cwd, env=dev.ENV,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8', errors='replace')
        for line in proc.stdout:
            print(line, end='', flush=True)
            log.write(line)
        code = proc.wait()
        log.flush()
        if check and code:
            raise RuntimeError(f'Command failed ({code}), see {build / "validation.log"}')
        return code

    presets = json.loads((ROOT / 'CMakePresets.json').read_text())['configurePresets']
    by_name = {p['name']: p for p in presets}

    def variables(name):
        preset = by_name[name]
        result = variables(preset['inherits']) if 'inherits' in preset else {}
        result.update(preset.get('cacheVariables', {}))
        return result

    settings = variables('msvc-dll' if args.msvc_abi else args.profile)
    if args.msvc_abi:
        settings.update(CMAKE_C_COMPILER=(xclang_root / 'bin/clang-cl.exe').as_posix(),
                        CMAKE_CXX_COMPILER=(xclang_root / 'bin/clang-cl.exe').as_posix(),
                        CMAKE_C_COMPILER_TARGET='x86_64-pc-windows-msvc',
                        CMAKE_CXX_COMPILER_TARGET='x86_64-pc-windows-msvc',
                        CMAKE_CXX_FLAGS='/EHsc /clang:-stdlib=platform',
                        CMAKE_EXE_LINKER_FLAGS='/NODEFAULTLIB:ucrt.lib',
                        CMAKE_SHARED_LINKER_FLAGS='/NODEFAULTLIB:ucrt.lib')
    settings.pop('CPPKITS_REQUIRE_SHARED_FMT', None)
    settings.update({
        'VCPKG_MANIFEST_DIR': str(ROOT / 'examples/spdlog'),
        'CMAKE_CXX_STANDARD': '20', 'SPDLOG_BUILD_SHARED': 'ON',
        'SPDLOG_BUILD_TESTS': 'ON', 'SPDLOG_BUILD_TESTS_HO': 'OFF',
        'SPDLOG_FMT_EXTERNAL': 'ON', 'SPDLOG_BUILD_EXAMPLE': 'ON',
        'CMAKE_RUNTIME_OUTPUT_DIRECTORY': (build / 'bin').as_posix(),
        'CMAKE_LIBRARY_OUTPUT_DIRECTORY': (build / 'bin').as_posix(),
    })
    if args.profile == 'xclang-linux':
        settings.update(CMAKE_BUILD_WITH_INSTALL_RPATH='ON', CMAKE_INSTALL_RPATH='$ORIGIN')
    flags = [f'-D{k}={v.replace("${sourceDir}", ROOT.as_posix())}'
             for k, v in settings.items()]
    execute('cmake', '--fresh', '-S', source, '-B', build, '-G', 'Ninja', *flags)
    execute('cmake', '--build', build, '--parallel', '8')
    triplet = settings['VCPKG_TARGET_TRIPLET']
    installed = build / 'vcpkg_installed' / triplet / 'debug'
    if args.profile == 'xclang-linux':
        for library in (Path(dev.ENV['CPPKITS_LINUX_RUNTIME']) / 'lib').glob('*.so*'):
            shutil.copy2(library, build / 'bin' / library.name)
        for library in (installed / 'lib').rglob('*.so*'):
            shutil.copy2(library, build / 'bin' / library.name)
        distro = os.environ.get('CPPKITS_WSL_DISTRO', 'Ubuntu')
        linux_bin = dev.run('wsl.exe', '-d', distro, '--exec', 'wslpath', '-a',
                            (build / 'bin').as_posix(), capture=True).strip()
        execute('wsl.exe', '-d', distro, '--cd', linux_bin, '--exec',
                linux_bin + '/spdlog-utests', '--order', 'decl')
    else:
        for library in (installed / 'bin').glob('*.dll'):
            shutil.copy2(library, build / 'bin' / library.name)
        execute('ctest', '--test-dir', build, '--output-on-failure', '--timeout', '180', '-V')
    log.close()
    print(f'PASS: spdlog {COMMIT} / {args.profile}; evidence: {build / "validation.log"}')


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
