"""Report upstream format/lint results without rewriting upstream code."""
import argparse
import json
import subprocess

import dev
from validate_spdlog import SOURCE


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('profile', choices=('msvc-dll', 'xclang-dll', 'xclang-linux'))
    args = parser.parse_args()
    dev.PROFILE = args.profile
    dev.compiler_env()
    build = dev.ROOT / 'build/spdlog' / args.profile
    if not (build / 'compile_commands.json').exists():
        raise RuntimeError('Build this profile with validate_spdlog.py first')
    # Untracked local configuration; tracked upstream sources stay unchanged.
    configuration = '\n'.join([
        '[[rules]]', f'compile_commands = [{json.dumps(build.as_posix())}]',
        '', '[workers]', 'background = 4', 'max = 4', '',
    ])
    (SOURCE / 'clice.toml').write_text(configuration, encoding='utf-8')
    results = {}
    for kind, arguments in (
        ('format', ['format', 'src', 'tests', 'include', '--check']),
        ('lint', ['lint', '--json', '-j', '4']),
    ):
        command = [str(dev.clice()), *arguments, '--workspace', str(SOURCE)]
        result = subprocess.run(command, cwd=SOURCE, env=dev.ENV,
                                capture_output=True, text=True, encoding='utf-8', errors='replace')
        (build / f'{kind}.stdout.txt').write_text(result.stdout, encoding='utf-8')
        (build / f'{kind}.stderr.txt').write_text(result.stderr, encoding='utf-8')
        results[kind] = {'exit_code': result.returncode}
        if kind == 'lint' and result.stdout.strip():
            report = json.loads(result.stdout)
            results[kind].update(
                checked_tus=report.get('checkedTus'), failed_tus=report.get('failedTus'),
                findings=len(report.get('findings', [])),
                compiler_errors=sum(bool(f.get('compilerError')) for f in report.get('findings', [])))
        print(f'{kind}: exit={result.returncode}; reports in {build}', flush=True)
    (build / 'checks.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    return 1 if any(r['exit_code'] for r in results.values()) else 0


if __name__ == '__main__':
    raise SystemExit(main())
