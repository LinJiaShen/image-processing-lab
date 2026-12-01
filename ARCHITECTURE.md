# Architecture

## Boundaries

- `tools/lab.py` owns image I/O, color-domain conversion, ISP sequencing and metrics. OpenCV decodes BGR and the adapter reverses it to RGB. NumPy fixtures and sensor noise are seeded.
- `apps/kernel.cc` is the transport layer. It reads finite binary64 samples, validates parameters, prepares buffers, dispatches kernels and returns binary64 samples on stdout and JSON diagnostics on stderr. The Python transport is little-endian and the native runner uses host byte order. Use a little-endian host.
- `include/ipl/image.h` owns interleaved row-major storage with one or three channels. Coordinates are zero-based. Operators retain signed floating responses when applicable. PNG encoding clips to [0,1].
- `src/filters.cc` and `src/isp.cc` implement independent spatial and Bayer operations. `src/fixed.cc` is the baseline study contract. `src/fixed_study.cc` shares one ordered arithmetic operator across golden, interior, proof and silent variants. `src/streaming.cc` independently schedules grayscale float64 correlation through callbacks and limited line storage.

## Contracts

Spatial kernels apply cross-correlation with the provided tap order. Padding supports zero, replicate and endpoint-repeating reflect. Gaussian weights are normalized; arbitrary supplied kernels are preserved. General filter outputs use matching input geometry and distinct storage. ISP functions require contract-specific channel counts and matching spatial dimensions. The Bayer interpolator uses valid same-color neighbors rather than the spatial filter padding modes.

Encoded inputs are decoded to linear RGB before simulating Bayer data. The simplified ISP renders with generic gamma, so metric-domain conversions are explicit in the research scripts. Peak-one metrics use unclipped signed responses only where the experiment explicitly compares them.

Fixed study formats specify input, coefficient, product, and accumulator widths, plus the fractional width, rescale policy and accumulation clamp policy. Input geometry is bound when samples are prepared. The independent oracle reconstructs the intended operation from coefficients, pixels, and format rather than loading C++ intermediates.

## Verification and data flow

CTest exercises the runner and native arithmetic. Python computes reference scores, writes measurements and plots the committed archives. Raw experiments capture commands, seeds, source revisions and inputs. Measurement and final publication revisions are distinct. Streaming exercises the library's bounded line/window representation through a full-frame CLI transport; its algorithmic storage excludes the CLI vectors.

[Source walkthrough](docs/code_walkthrough.md) · [Fixed-point verification](docs/final_numerical_verification.md) · [Streaming design](docs/research/streaming_convolution.md)
