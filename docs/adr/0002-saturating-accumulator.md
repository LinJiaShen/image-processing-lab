# ADR 0002 Explicit per-tap saturation

Accumulate row-major and clamp after each addition, recording every clamp. Deliberately narrow widths create observable and reproducible failures in the float comparison. A signed 64-bit host value safely represents the intermediate before each clamp. Python arbitrary-precision arithmetic supplies a second implementation of the contract. End-only saturation would hide transient overflow and is a different arithmetic model.
