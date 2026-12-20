# Measured raw LEFT file-to-file rows

| Fixture | Logical CPU budget | FFmpeg median / p95 | Rattle median / p95 | Paired median (95% interval) |
|:--|--:|--:|--:|--:|
| La Jolla Cove · holdout | 1 | 275.9 / 761.4 ms | 101.6 / 123.0 ms | 2.91× (2.40–3.44) |
| Low motion · development | 1 | 272.2 / 377.2 ms | 98.7 / 156.3 ms | 2.63× (2.56–2.92) |
| Higher motion · development | 1 | 265.9 / 464.4 ms | 111.3 / 318.9 ms | 2.44× (2.11–2.65) |
| La Jolla Cove · holdout | 4 | 153.5 / 302.9 ms | 96.0 / 170.4 ms | 1.56× (1.48–1.78) |
| Low motion · development | 4 | 156.7 / 206.7 ms | 98.8 / 124.1 ms | 1.51× (1.34–1.75) |
| Higher motion · development | 4 | 143.4 / 262.3 ms | 95.8 / 119.4 ms | 1.48× (1.40–1.67) |

All rows: 24 pairs and 24 frames per run, exact output digest, pinned FFmpeg 9.1. See [protocol and credits](BENCHMARK-RAW-LEFT.md).
