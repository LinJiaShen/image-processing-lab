# ADR 0001 Portable C++ kernels and Python OpenCV adapter

Use C++17 with an interleaved `Image` and a small binary process boundary. Python uses OpenCV for codec and reference functions. This avoids requiring an OpenCV C++ SDK on a Windows machine without a preinstalled compiler. CTest drives the Python integration harness. Allocation and I/O are kept outside the timed kernel interval through preallocated workspaces.
