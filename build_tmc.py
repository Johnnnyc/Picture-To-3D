import subprocess
import os
import shutil

msvc = r'F:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207'
sdk = r'F:\Windows Kits\10'
sdk_ver = '10.0.26100.0'

def j(*p):
    return os.path.normpath(os.path.join(*p))

# Full test with proper env
test_env = os.environ.copy()
test_env['PATH'] = os.pathsep.join([j(msvc, 'bin', 'Hostx64', 'x64'), j(sdk, 'bin', sdk_ver, 'x64'), test_env['PATH']])
test_env['LIB'] = os.pathsep.join([j(msvc, 'lib', 'x64'), j(sdk, 'Lib', sdk_ver, 'ucrt', 'x64'), j(sdk, 'Lib', sdk_ver, 'um', 'x64')])
test_env['INCLUDE'] = os.pathsep.join([j(msvc, 'include'), j(sdk, 'Include', sdk_ver, 'ucrt'), j(sdk, 'Include', sdk_ver, 'shared'), j(sdk, 'Include', sdk_ver, 'um')])

print("PATH:", test_env['PATH'][:200])
print("LIB:", test_env['LIB'])
print("INCLUDE:", test_env['INCLUDE'][:200])

test_dir = r'F:\上位机软件\picture-3d\_link_test'
os.makedirs(test_dir, exist_ok=True)

with open(os.path.join(test_dir, 'test.c'), 'w') as f:
    f.write('#include <stdio.h>\nint main() { printf("hello"); return 0; }\n')

result = subprocess.run(
    ['cl.exe', '/nologo', 'test.c', '/Fe:test.exe'],
    capture_output=True, text=True, timeout=30,
    cwd=test_dir, env=test_env
)
print("\ncl stdout:", result.stdout)
print("cl stderr:", result.stderr)
print("cl return:", result.returncode)

test_exe = os.path.join(test_dir, 'test.exe')
print("test.exe exists:", os.path.exists(test_exe))

shutil.rmtree(test_dir, ignore_errors=True)