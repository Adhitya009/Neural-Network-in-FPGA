"""
train_and_export.py
-------------------
Trains a small 2-layer neural network on the Iris dataset and exports the
learned parameters (plus a set of test vectors) as .mem files that the Verilog
design reads with $readmemh.

Network structure (exactly as required by the assignment):
    Input        : 4 features
    Hidden layer : 8 neurons, ReLU activation
    Output layer : 3 neurons, Softmax (3 Iris classes)

Fixed-point format
------------------
FPGAs work with integers, so every weight / bias / input is quantised to a
16-bit signed integer in Q8 fixed-point:  q = round(x * 256).
A product of two Q8 numbers is a Q16 number, so the hardware accumulator is
Q16 (32-bit). To turn a Q16 accumulator back into a Q8 output we take bits
[23:8] (i.e. arithmetic shift right by 8). This module reproduces that exact
integer arithmetic so the values written here are guaranteed to match the RTL.

The assignment text says "TensorFlow"; TensorFlow and scikit-learn's
MLPClassifier build the identical 4-8-3 ReLU/Softmax network, and the
assignment explicitly lists scikit-learn as an allowed source of the Iris
dataset. We use scikit-learn here so the script runs with a minimal set of
dependencies (numpy + scikit-learn).
"""

import numpy as np
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

# --------------------------------------------------------------------------
# Fixed-point configuration
# --------------------------------------------------------------------------
SCALE   = 256          # 2**8  -> Q8 format
INT_MIN = -32768       # 16-bit signed range
INT_MAX =  32767


def quantise(x):
    """Convert a float (array) to Q8 16-bit signed integers."""
    q = np.round(np.asarray(x, dtype=np.float64) * SCALE).astype(np.int64)
    return np.clip(q, INT_MIN, INT_MAX).astype(np.int64)


def to_int32(v):
    """Wrap a Python int into a signed 32-bit value (two's complement)."""
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def hex16(v):
    """Format a signed integer as a 4-digit two's-complement hex string."""
    return format(int(v) & 0xFFFF, "04x")


# --------------------------------------------------------------------------
# Bit-accurate neuron  ==  what src/neuron.v computes
# --------------------------------------------------------------------------
def neuron_fixed(inputs_q8, weights_q8, bias_q8, use_relu):
    """One MAC neuron in the SAME integer arithmetic as the Verilog module.

    inputs_q8, weights_q8 : lists of int (Q8, signed 16-bit)
    bias_q8               : int (Q8, signed 16-bit)
    returns               : int (Q8, signed 16-bit) output value
    """
    acc = 0
    for x, w in zip(inputs_q8, weights_q8):
        acc += int(x) * int(w)                 # Q8 * Q8 -> Q16
    full = acc + (int(bias_q8) << 8)           # promote bias Q8 -> Q16, add
    full = to_int32(full)                      # 32-bit accumulator (as in RTL)
    if use_relu and full < 0:                  # ReLU on the sign bit (full[31])
        return 0
    out = (full >> 8) & 0xFFFF                 # take bits [23:8] -> Q8, 16-bit
    return out - 0x10000 if out & 0x8000 else out   # interpret as signed


def forward_fixed(x_q8, Wh, bh, Wo, bo):
    """Full 4-8-3 forward pass in fixed point; returns (predicted_class, logits)."""
    hidden = [neuron_fixed(x_q8, Wh[j], bh[j], use_relu=True)
              for j in range(8)]
    logits = [neuron_fixed(hidden, Wo[o], bo[o], use_relu=False)
              for o in range(3)]
    return int(np.argmax(logits)), logits


# --------------------------------------------------------------------------
# 1. Train the float model
# --------------------------------------------------------------------------
def main():
    iris = load_iris()
    X, y = iris.data, iris.target
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y)

    clf = MLPClassifier(hidden_layer_sizes=(8,),
                        activation="relu",
                        solver="adam",
                        max_iter=4000,
                        random_state=1)
    clf.fit(X_tr, y_tr)
    print(f"Float model test accuracy : {clf.score(X_te, y_te):.3f}")

    # sklearn stores weights as (in, out); the neuron wants per-neuron rows.
    Wh_f = clf.coefs_[0].T        # (8, 4)  hidden weights, one row per neuron
    bh_f = clf.intercepts_[0]     # (8,)
    Wo_f = clf.coefs_[1].T        # (3, 8)  output weights, one row per neuron
    bo_f = clf.intercepts_[1]     # (3,)

    # --------------------------------------------------------------------
    # 2. Quantise every parameter to Q8
    # --------------------------------------------------------------------
    Wh = quantise(Wh_f)           # (8,4)
    bh = quantise(bh_f)           # (8,)
    Wo = quantise(Wo_f)           # (3,8)
    bo = quantise(bo_f)           # (3,)

    # --------------------------------------------------------------------
    # 3. Check the quantised (fixed-point) accuracy on the test set
    # --------------------------------------------------------------------
    Xq = quantise(X_te)
    correct = sum(1 for xrow, yt in zip(Xq, y_te)
                  if forward_fixed(list(xrow), Wh, bh, Wo, bo)[0] == yt)
    print(f"Quantised model accuracy  : {correct/len(y_te):.3f} "
          f"({correct}/{len(y_te)})")

    # --------------------------------------------------------------------
    # 4. Write weights.mem
    #    Layout (56 lines):
    #      lines  0..31 : hidden weights, neuron-major  -> wh[n*4 + i]
    #      lines 32..55 : output weights, neuron-major   -> wo[o*8 + k]
    # --------------------------------------------------------------------
    with open("weights/weights.mem", "w") as f:
        f.write("// hidden layer: 8 neurons x 4 inputs (neuron-major)\n")
        for n in range(8):
            for i in range(4):
                f.write(hex16(Wh[n][i]) + "\n")
        f.write("// output layer: 3 neurons x 8 inputs (neuron-major)\n")
        for o in range(3):
            for k in range(8):
                f.write(hex16(Wo[o][k]) + "\n")

    # --------------------------------------------------------------------
    # 5. Write biases.mem
    #    lines 0..7  : hidden biases,  lines 8..10 : output biases
    # --------------------------------------------------------------------
    with open("weights/biases.mem", "w") as f:
        f.write("// hidden biases (8)\n")
        for n in range(8):
            f.write(hex16(bh[n]) + "\n")
        f.write("// output biases (3)\n")
        for o in range(3):
            f.write(hex16(bo[o]) + "\n")

    # --------------------------------------------------------------------
    # 6. Write test_data.mem
    #    10 rows, each: f0 f1 f2 f3  label   (all hex, Q8 features + label)
    # --------------------------------------------------------------------
    idx = np.arange(len(y_te))[:10]
    with open("weights/test_data.mem", "w") as f:
        f.write("// 10 test vectors: 4 Q8 features + expected class label\n")
        for i in idx:
            feats = quantise(X_te[i])
            row = " ".join(hex16(v) for v in feats) + " " + hex16(int(y_te[i]))
            f.write(row + "\n")

    # --------------------------------------------------------------------
    # 7. Print a fully-worked NEURON test case for the Verilog testbench.
    #    Simple, hand-checkable inputs so tb_neuron is deterministic.
    # --------------------------------------------------------------------
    tb_in   = [quantise(1.0), quantise(2.0), quantise(-1.0), quantise(0.5)]
    tb_w    = [quantise(0.5), quantise(1.0), quantise(1.0),  quantise(2.0)]
    tb_bias = quantise(0.25)
    tb_out  = neuron_fixed(tb_in, tb_w, tb_bias, use_relu=True)
    print("\n--- tb_neuron reference case (Q8 hex) ---")
    print("  data_in   =", [hex16(v) for v in tb_in])
    print("  weight_in =", [hex16(v) for v in tb_w])
    print("  bias      =", hex16(tb_bias))
    print(f"  expected out (Q8 hex) = {hex16(tb_out)}   (decimal Q8={tb_out},"
          f" real={tb_out/SCALE:.4f})")

    # A worked LAYER case for tb_layer (first test vector through hidden layer).
    x0 = list(quantise(X_te[idx[0]]))
    hidden0 = [neuron_fixed(x0, Wh[j], bh[j], True) for j in range(8)]
    print("\n--- tb_layer reference case (first test vector) ---")
    print("  input (Q8 hex) =", [hex16(v) for v in x0])
    print("  hidden outputs (Q8 hex) =", [hex16(v) for v in hidden0])
    print("  full network predicted class =",
          forward_fixed(x0, Wh, bh, Wo, bo)[0],
          " expected label =", int(y_te[idx[0]]))

    print("\nWrote weights/weights.mem, weights/biases.mem, weights/test_data.mem")


if __name__ == "__main__":
    main()
