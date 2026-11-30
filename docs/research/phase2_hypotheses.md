# Phase II protocol

Original baseline f03a396 and measured kernel revision 8ece09e were frozen before the study. Before changes, all five existing suites passed. Archived data confirmed 98,304 compared codes and 77,559 per-tap clips for the 16-bit, 12-fractional-bit Gaussian. All Phase II artifacts go under results/phase2.

- R01. Signed positive and negative coefficient sums bound every prefix. Increasing fractional bits without increasing accumulator width should eventually increase clipping. Verify exact codes and counters against an independent oracle, and verify extrema with sign-matched inputs. A recommended Gaussian format must have zero theoretical accumulator and product clipping and held-out RMSE ≤ 0.002 with peak one. Select the smallest accumulator width and then the smallest fractional width among measured candidates.
- R02. Compare golden, counted optimized, and uncounted optimized with exact code equality. Compare loop separation and the no-clipping proof independently through a counted intermediate variant. The timed interval starts after image decoding, allocation, quantization, and proof setup. Use one thread, three warmups, 21 measurements, and report median, mean, p95, throughput and baseline-relative speedup. Use the same image, coefficients, borders, arithmetic and compiler within each resolution. Improvement is empirical.
- R03. Report linear reconstruction and matched sRGB display PSNR and SSIM separately, plus neutral residual, clipping, gradient error and signed step excursions. Rank candidates by linear MSE on development scenes only, and apply the same settings to independently seeded evaluation scenes and the NASA photo. Preserve all candidate rows. Synthetic seeds are 19 and 2027. The photo is held out from selection.
- R04. After mandatory work, compare ordered grayscale streaming output exactly to full-frame output for all borders. Separate theoretical storage and arithmetic from software timings.

Fixtures and configuration grids are recorded with the evidence. Existing thresholds and Phase I measurements remain part of the record.

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](../../docs/measurement_provenance.md)
