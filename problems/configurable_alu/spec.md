# Configurable ALU

## Description

Design a parameterized-width Arithmetic Logic Unit (ALU) named `configurable_alu` that executes multi-operand arithmetic, bitwise logical operations, and barrel shifts specified by a 3-bit control opcode.

Default data width parameter `DATA_WIDTH = 8`.

### Operations Summary

| Opcode | Operation | Expression | Carry / Borrow Flag | Overflow Flag |
| :---: | :---: | :--- | :---: | :---: |
| `3'b000` | ADD | `result = a + b` | Unsigned Carry out of MSB | Signed 2's Complement Overflow |
| `3'b001` | SUB | `result = a - b` | Borrow out (`a < b`) | Signed 2's Complement Overflow |
| `3'b010` | AND | `result = a & b` | `0` | `0` |
| `3'b011` | OR  | `result = a \| b` | `0` | `0` |
| `3'b100` | XOR | `result = a ^ b` | `0` | `0` |
| `3'b101` | SHL | `result = a << b[2:0]` | `0` | `0` |
| `3'b110` | SHR | `result = a >> b[2:0]` | `0` | `0` |
| `3'b111` | NOP | `result = 0` | `0` | `0` |

### Flag Rules

* **Zero (`zero`)**: Driven `1` whenever `result == 0`, otherwise `0` across all opcodes.
* **Carry (`carry`)**:
  * For `ADD`: Set to `1` if unsigned sum exceeds `2^DATA_WIDTH - 1` (carry out).
  * For `SUB`: Set to `1` if `a < b` (borrow out).
  * For all other opcodes: Driven `0`.
* **Overflow (`overflow`)**:
  * For `ADD`: Set to `1` if adding two operands of the same sign produces a result of opposite sign (`(a[MSB] == b[MSB]) && (result[MSB] != a[MSB])`).
  * For `SUB`: Set to `1` if subtracting operands of different signs produces a result matching second operand sign (`(a[MSB] != b[MSB]) && (result[MSB] != a[MSB])`).
  * For all other opcodes: Driven `0`.

## Ports

| Port Name | Direction | Type | Width | Description |
|---|---|---|---|---|
| `a` | Input | wire | `DATA_WIDTH` | Operand A |
| `b` | Input | wire | `DATA_WIDTH` | Operand B / Shift Amount |
| `opcode` | Input | wire | 3-bit | Operation Selector |
| `result` | Output | reg | `DATA_WIDTH` | ALU Computed Output |
| `zero` | Output | reg | 1-bit | Zero result status indicator |
| `carry` | Output | reg | 1-bit | Carry out / Borrow status indicator |
| `overflow` | Output | reg | 1-bit | Signed 2's complement overflow indicator |
