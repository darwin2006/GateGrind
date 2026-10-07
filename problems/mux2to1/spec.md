# 2-to-1 Multiplexer

## Description
Design a 2-to-1 multiplexer module named `mux2to1`.
The multiplexer selects between two 1-bit input signals `a` and `b` based on the select signal `sel`.

- When `sel = 0`, the output `y` should equal `a`.
- When `sel = 1`, the output `y` should equal `b`.

## Ports

| Port Name | Direction | Type | Description |
|-----------|-----------|------|-------------|
| `a`       | Input     | wire | Input signal 0 |
| `b`       | Input     | wire | Input signal 1 |
| `sel`     | Input     | wire | Select signal |
| `y`       | Output    | wire | Multiplexer output |

## Truth Table

| sel | a | b | y |
|-----|---|---|---|
| 0   | 0 | 0 | 0 |
| 0   | 0 | 1 | 0 |
| 0   | 1 | 0 | 1 |
| 0   | 1 | 1 | 1 |
| 1   | 0 | 0 | 0 |
| 1   | 0 | 1 | 1 |
| 1   | 1 | 0 | 0 |
| 1   | 1 | 1 | 1 |
