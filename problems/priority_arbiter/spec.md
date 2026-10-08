# Priority Arbiter

## Description

Design a 4-client fixed-priority arbiter named `priority_arbiter`.

The design receives request signals from four independent clients via the input vector `req[3:0]` and asserts a one-hot or all-zero grant vector `grant[3:0]`.

### Priority Policy

* Client 3 (`req[3]`) has the **highest** priority.
* Client 0 (`req[0]`) has the **lowest** priority.
* When multiple clients request access simultaneously, access must be granted exclusively to the highest-priority requester.
* If no client requests access (`req == 4'b0000`), no grant is issued (`grant == 4'b0000`).
* At no time may more than one bit in `grant` be asserted (one-hot or all-zero invariant).

### Priority Truth Table

| `req[3:0]` | Active Requesters | Granted Client | `grant[3:0]` |
|:---:|:---|:---:|:---:|
| `4'b0000` | None | None | `4'b0000` |
| `4'bxxx1` | Bit 0 (if 3, 2, 1 inactive) | Client 0 | `4'b0001` |
| `4'bx1x` | Bit 1 (if 3, 2 inactive) | Client 1 | `4'b0010` |
| `4'bx1xx` | Bit 2 (if 3 inactive) | Client 2 | `4'b0100` |
| `4'b1xxx` | Bit 3 (Always wins) | Client 3 | `4'b1000` |

## Ports

| Port Name | Direction | Type | Width | Description |
|---|---|---|---|---|
| `req` | Input | wire | 4-bit | Client request vector (`req[3]` highest, `req[0]` lowest) |
| `grant` | Output | reg | 4-bit | One-hot / all-zero grant vector |
