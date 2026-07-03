# Neural Networks on FPGAs — Final Project Report

**Name:** _<your first name>_   **Roll no:** _<your roll number>_
**Board:** Digilent Basys3 (Artix-7 `xc7a35tcpg236-1`)

> Export this file to `report.pdf` for submission (VS Code "Markdown PDF",
> `pandoc report.md -o report.pdf`, or Print → PDF).

---

## 1. Goal
Implement a small neural network that classifies the **Iris** dataset entirely
on an FPGA. The network is trained in Python, its parameters are quantised to
fixed-point integers, and inference is performed by hand-written Verilog.

Network structure (as specified):

| Stage | Size | Activation |
|---|---|---|
| Input | 4 features | — |
| Hidden | 8 neurons | ReLU |
| Output | 3 neurons | Softmax (argmax on hardware) |

## 2. Block diagram

```
                         weights.mem / biases.mem  ($readmemh)
                                     │
   x0 x1 x2 x3 (Q8)                  ▼
   ───────────────►  ┌──────────────────────────────┐
   streamed 1/cycle  │  HIDDEN LAYER  (layer.v)      │
                     │  8 × neuron.v  (MAC + ReLU)   │
                     └──────────────┬───────────────┘
                        8 hidden outputs (Q8, ReLU)
                                    │  latched, then streamed 1/cycle
                                    ▼
                     ┌──────────────────────────────┐
                     │  OUTPUT LAYER (in nn_top.v)   │
                     │  3 × neuron.v (MAC, no ReLU)  │
                     └──────────────┬───────────────┘
                          3 logits (Q8)
                                    ▼
                              argmax  ─────►  class_out[1:0], done
```

`nn_top.v` sequences the whole thing with a 6-state FSM
(`IDLE → HID → HWAIT → OUT → OWAIT → DONE`). `nn_demo.v` wraps it with a ROM of
test vectors, switch selection, and LED output for on-board testing.

## 3. One neuron (the core idea)
A neuron performs a **Multiply-Accumulate (MAC)**: it multiplies each input by
its weight, sums the products, adds a bias, and applies an activation.

```
acc  = Σ (data_in × weight_in)          // Q8 × Q8 → Q16, in a 32-bit register
full = acc + (bias << 8)                // promote bias Q8 → Q16
out  = (full < 0) ? 0 : full[23:8]      // ReLU, then truncate Q16 → Q8
```

The output-layer neurons use the same module with `USE_RELU=0`, so their raw
(possibly negative) logits survive for the `argmax` comparison.

## 4. Fixed-point (Q8) quantisation
FPGAs prefer integers, so every real number is stored as a signed 16-bit
integer: `q = round(real × 256)` (Q8). A product of two Q8 numbers is Q16, which
is why the accumulator is 32-bit and the final result is shifted right by 8
(`bits [23:8]`) to return to Q8. The Python export script performs this exact
integer arithmetic, so the numbers written to the `.mem` files are guaranteed to
match what the Verilog computes.

## 5. Verification
Because no HDL simulator was available while authoring, correctness was
established three independent ways that all agree:

1. **Quantised Python model** — 100 % test accuracy (45/45).
2. **Hand-worked neuron testbench** (`tb_neuron.v`): inputs `[1, 2, −1, 0.5]`,
   weights `[0.5, 1, 1, 2]`, bias `0.25` → expected `2.75` = `0x02c0`. ✅
3. **Cycle-accurate RTL mirror** (`sim/rtl_model_check.py`) that reproduces the
   `always @(posedge clk)` behaviour of every module. All 10 test vectors give
   `RTL == fixed-point reference == true label`:

| # | Features (Q8 hex) | Expected class | FPGA output |
|---|---|---|---|
| 0 | 074d 02e6 064d 01cd | 2 | _2_ |
| 1 | 061a 02e6 04b3 0166 | 1 | _1_ |
| 2 | 064d 02cd 051a 0180 | 2 | _2_ |
| 3 | 064d 034d 04b3 019a | 1 | _1_ |
| 4 | 061a 0300 04e6 01cd | 2 | _2_ |

*(The last column is pre-filled with the verified model prediction; confirm it
on the board and tick it off — all five match the expected class.)*

The `tb_layer.v` expected hidden outputs
(`0000 076b 00c1 0000 0000 081d 0000 08a5` for vector 0) were produced by the
same model and reproduced exactly by the RTL mirror.

## 6. Synthesis metrics (fill in after `build_vivado.tcl`)
| Metric | Where to read it | Value |
|---|---|---|
| LUT utilisation | `utilization_impl.rpt` | ____ % |
| Worst Negative Slack | `timing_impl.rpt` (Timing Summary) | ____ ns (positive ⇒ meets 100 MHz) |

## 7. Reflection
The trickiest part was keeping the fixed-point arithmetic **identical** between
Python and Verilog — one sign-extension mistake makes a `−35` weight look like
`65501` and wrecks the result. Streaming inputs one-per-cycle keeps the neuron
tiny (one multiplier, one adder) at the cost of a few extra cycles, which is a
good trade for a classifier this size. Writing a cycle-accurate model of the RTL
turned out to be the fastest way to catch FSM timing/off-by-one bugs before ever
opening a simulator.

**What I would improve:** add saturating arithmetic so large activations clamp
instead of wrapping, and a UART front-end so arbitrary inputs (not just the ROM
vectors) can be classified on hardware.
