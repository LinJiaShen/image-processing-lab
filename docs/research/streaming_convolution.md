# Sequential convolution model

The grayscale callback interface consumes and emits one sample at a time in row-major order. A circular buffer stores min(frame height, kernel height) complete lines. The kernel window is circular by column. Each horizontal output rotates one window column and loads only the entering column. Each new output row builds its initial window. This model can pull input as needed. An output row starts once every mapped source row it needs has arrived. Zero padding skips invalid taps and endpoint-repeating reflect or replicate resolve edge taps to resident samples. At the bottom, the last output rows use mapped resident samples and require no further reads.

The visited term order matches full-frame cross-correlation. Tests cover zero, replicate and reflect, rectangular kernels and kernels larger than the input. The model currently implements float64 grayscale. It uses the same coefficient order and accumulator update as the full-frame float64 kernel. A future integer streaming variant would need the same ordered clamping and rescale contract as its fixed full-frame comparator.

For a 7×7 kernel and 1920×1080 frame, seven input lines take 107,520 bytes and the window takes 392 bytes. A full grayscale input takes 16,588,800 bytes. These are theoretical sample storage figures. Coefficient storage, control indexes, validity flags, allocator overhead and the command-line adapter's frame buffers are excluded. The first output follows 7,680 input samples. Interior outputs use 49 multiplications and 49 accumulation updates. Once initialized, the window loads seven new sample slots per horizontal advance. These calculations do not describe synthesized area, cycle timing or process RSS.

See the streaming JSON for exact output agreement, storage and ordering evidence and Figures 16–18 for the diagram and comparison.

## Storage derivation and frame boundaries

The implementation allocates min(kernel height, image height) ? image width doubles for lines and kernel height ? kernel width doubles for the window. At 1920?1080 it allocates 7 ? 1920 ? 8 = 107,520 line bytes plus 7 ? 7 ? 8 = 392 window bytes, totaling **107,912**. A grayscale frame at that size stores 1920 ? 1080 ? 8 = **16,588,800** sample bytes.

A different scheduler could forward the arriving scanline and retain six prior lines, plus the horizontal state needed by its traversal and border policy. The implemented reader fills complete rows and keeps seven resident slots. Its model includes both the line ring and explicit window, and excludes coefficients, validity flags, row indexes, object headers and allocator overhead.

For this geometry, the first output follows four whole rows (7,680 samples). Near the bottom the maximum mapped row stops advancing, so the remaining output rows use already buffered samples. Input and output are each row-major. The numerical study evidence contains **19,814,400** exact Float64 output comparisons. The CLI's separate work of reading a full-frame input vector and writing a full-frame output vector remains part of process memory. The storage formula does not predict CLI RSS. [Implementation](../../src/streaming.cc) ? [Measured agreement](../../results/numerical-studies/streaming.json)
