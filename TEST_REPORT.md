# Test report

The local Windows build used Python 3.12.4, CMake 4.4.5, Ninja 1.13.2, and Zig 0.17.1 with Clang 22.1.8. The Release build used `-O3 -DNDEBUG`. CTest invokes four Python integration suites and one native C++ test executable.

| CTest case | Coverage | Release | Debug with UBSan |
|---|---|---|---|
| analytic | Exact constants, orientation, borders, Sobel, Laplacian, gamma, black correction, AWB, matrix and four Bayer patterns | Pass | Pass |
| opencv | Random rectangular kernels, direct/separable Gaussian, all border modes, and 12-bit bilinear interiors | Pass | Pass |
| integer | 54 combinations of images, kernels, borders and formats, plus fixed Gaussian | Pass | Pass |
| integration | Malformed inputs, seeded synthetic sensor, optional stages and repeated end-to-end CLI output | Pass | Pass |
| fixed_arithmetic | Signed ties, conversion, addition, product scaling and overflow | Pass | Pass |

The float filter comparison used absolute tolerance 2×10⁻¹². In the Bayer interior each C++ value lay within half a code of OpenCV's integer result. The sweep independently checked a further 98,304 output codes and every event count, with zero disagreements.

The Release reproduction used a separate Python environment with the pinned headless OpenCV wheel. It built from an empty output directory, regenerated the inputs, executed the image-processing and ISP CLI examples and reran the full experiment workflow. All non-timing results matched exactly, and all 13 figures regenerated.

## Local sanitizer test

With the PowerShell toolchain variables established by the README:

```powershell
cmake -S . -B build-sanitized -G Ninja -DCMAKE_BUILD_TYPE=Debug -DIPL_SANITIZE=ON "-DCMAKE_CXX_COMPILER=$zig;c++" "-DPython3_EXECUTABLE=$PWD/.venv/Scripts/python.exe"
cmake --build build-sanitized
ctest --test-dir build-sanitized --output-on-failure
```

A deliberately overflowing signed integer in a temporary canary terminated with a UBSan diagnostic. A separate out-of-bounds-write canary produced no ASan diagnostic with this Windows Zig distribution. The Windows Zig build used the combined sanitizer driver flags. Only UBSan coverage was verified locally. Ubuntu CI requests both ASan and UBSan under Clang. The workflow has not run on GitHub.

## Failures encountered and resolutions

| Failure | Root cause | Resolution |
|---|---|---|
| First CMake configure could not find the compiler | The pip wheel places Zig under its package directory | Pass the absolute wheel-provided compiler path and `c++` driver argument |
| First build could not link a static archive | The minimal compiler installation had no CMake-selected standalone archiver | Link an object library into the two executables |
| Experiment output could not serialize a Sobel index | NumPy returned a set of integer scalars unsupported by the standard JSON encoder | Convert the detected column indices to Python integers before serialization and rerun |
| Windows ASan canary returned normally | This compiler/target combination did not report the test write | Select verified UBSan locally and retain both sanitizers in the Ubuntu workflow |
| UBSan-only link stalled on Windows | Zig stopped making observable link progress after switching to the single-sanitizer driver option | Restored the combined driver flags and reran the Debug suites |
