"""
rtl_model_check.py
------------------
A cycle-accurate Python mirror of the Verilog RTL (neuron.v / layer.v /
nn_top.v). It steps every module's registers on each simulated clock edge
exactly as the always@(posedge clk) blocks do, so it catches FSM timing /
off-by-one bugs without needing a Verilog simulator installed.

It runs all 10 vectors from weights/test_data.mem through the modeled nn_top
and checks the predicted class against:
  (a) the pure fixed-point reference in train_and_export.forward_fixed
  (b) the expected label stored in test_data.mem

This does NOT check Verilog *syntax* (only a real simulator/Vivado does that),
but it does prove the sequential logic and control flow are correct.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from train_and_export import forward_fixed, to_int32   # reuse exact math

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def load_mem(path):
    vals = []
    with open(path) as f:
        for line in f:
            line = line.split("//")[0]
            for tok in line.split():
                vals.append(int(tok, 16))
    return vals


# ---------------------------------------------------------------------------
# Register-transfer models.  Each *_next() returns the NEXT register state,
# computed from the CURRENT registers + the inputs sampled this cycle -- i.e.
# exactly what the corresponding always@(posedge clk) block assigns.
# ---------------------------------------------------------------------------
def neuron_next(reg, rst_n, start, data, weight, bias, last, use_relu):
    """reg = {'acc','out','valid'}"""
    prod = s16(data) * s16(weight)
    mac  = reg["acc"] + prod
    full = to_int32(mac + (s16(bias) << 8))
    if not rst_n:
        return {"acc": 0, "out": 0, "valid": 0}
    nxt = {"acc": reg["acc"], "out": reg["out"], "valid": 0}
    if last:
        nxt["out"]   = 0 if (use_relu and full < 0) else s16((full >> 8) & 0xFFFF)
        nxt["valid"] = 1
        nxt["acc"]   = 0
    elif start:
        nxt["acc"] = prod
    else:
        nxt["acc"] = mac
    return nxt


class Layer:
    """Mirror of layer.v (8 neurons, 4 inputs)."""
    def __init__(self, wmem, bmem):
        self.wmem = wmem            # 32 hidden weights
        self.bmem = bmem            # 8 hidden biases
        self.n = [{"acc": 0, "out": 0, "valid": 0} for _ in range(8)]
        self.cnt = 0

    # combinational, valid this cycle
    @property
    def valid(self):     return self.n[0]["valid"]
    @property
    def out_flat(self):  return [self.n[j]["out"] for j in range(8)]

    def step(self, rst_n, start, data, last):
        idx = 0 if start else self.cnt
        nn = [neuron_next(self.n[j], rst_n, start, data,
                          self.wmem[j*4 + idx], self.bmem[j], last, True)
              for j in range(8)]
        ncnt = 0 if not rst_n else (1 if start else (self.cnt + 1) & 0x3)
        self.n, self.cnt = nn, ncnt


class NNTop:
    """Mirror of nn_top.v FSM + output layer."""
    S_IDLE, S_HID, S_HWAIT, S_OUT, S_OWAIT, S_DONE = range(6)

    def __init__(self, w_all, b_all):
        self.w_all = w_all          # 56 weights
        self.b_all = b_all          # 11 biases
        self.hidden = Layer(w_all[0:32], b_all[0:8])
        self.out_n = [{"acc": 0, "out": 0, "valid": 0} for _ in range(3)]
        # nn_top registers
        self.state = self.S_IDLE
        self.step = 0
        self.done = 0
        self.class_out = 0
        self.hid_start = self.hid_last = 0
        self.hid_data = 0
        self.out_start = self.out_last = 0
        self.out_data = 0
        self.hstore = [0]*8

    def tick(self, rst_n, start, x):
        """One clock edge. x = [x0..x3] Q8 ints."""
        # ---- capture current registered outputs of sub-modules -------------
        hid_valid = self.hidden.valid
        hid_out   = self.hidden.out_flat
        out_valid = self.out_n[0]["valid"]
        logits    = [s16(self.out_n[o]["out"]) for o in range(3)]

        # ---- compute next state of the hidden layer & output neurons using
        #      the CURRENT nn_top control registers (as in real hardware) ----
        # (do this BEFORE overwriting nn_top regs)
        cur = dict(state=self.state, step=self.step,
                   hid_start=self.hid_start, hid_last=self.hid_last,
                   hid_data=self.hid_data, out_start=self.out_start,
                   out_last=self.out_last, out_data=self.out_data)

        # output neurons (weight uses current step register)
        out_next = [neuron_next(self.out_n[o], rst_n, cur["out_start"],
                                cur["out_data"],
                                self.w_all[32 + o*8 + cur["step"]],
                                self.b_all[8 + o], cur["out_last"], False)
                    for o in range(3)]

        # hidden layer advance
        self.hidden.step(rst_n, cur["hid_start"], cur["hid_data"], cur["hid_last"])

        # ---- nn_top FSM next-state ----------------------------------------
        if not rst_n:
            self.state = self.S_IDLE; self.step = 0; self.done = 0
            self.class_out = 0
            self.hid_start = self.hid_last = 0; self.hid_data = 0
            self.out_start = self.out_last = 0; self.out_data = 0
            self.out_n = out_next
            return

        # defaults
        ns = dict(state=cur["state"], step=cur["step"], done=self.done,
                  class_out=self.class_out,
                  hid_start=0, hid_last=0, hid_data=cur["hid_data"],
                  out_start=0, out_last=0, out_data=cur["out_data"],
                  hstore=list(self.hstore))

        st = cur["state"]
        if st == self.S_IDLE:
            if start:
                ns["done"] = 0; ns["step"] = 0
                ns["hid_data"] = x[0]; ns["hid_start"] = 1
                ns["state"] = self.S_HID
        elif st == self.S_HID:
            ns["step"] = (cur["step"] + 1) & 0x7
            if cur["step"] == 0: ns["hid_data"] = x[1]
            elif cur["step"] == 1: ns["hid_data"] = x[2]
            elif cur["step"] == 2: ns["hid_data"] = x[3]
            if cur["step"] == 2: ns["hid_last"] = 1
            if cur["step"] == 3: ns["state"] = self.S_HWAIT
        elif st == self.S_HWAIT:
            if hid_valid:
                ns["hstore"] = list(hid_out)
                ns["step"] = 0
                ns["out_data"] = hid_out[0]
                ns["out_start"] = 1
                ns["state"] = self.S_OUT
        elif st == self.S_OUT:
            ns["step"] = (cur["step"] + 1) & 0x7
            ns["out_data"] = self.hstore[(cur["step"] + 1) & 0x7]
            if cur["step"] == 6: ns["out_last"] = 1
            if cur["step"] == 7: ns["state"] = self.S_OWAIT
        elif st == self.S_OWAIT:
            if out_valid:
                l0, l1, l2 = logits
                if l0 >= l1 and l0 >= l2: ns["class_out"] = 0
                elif l1 >= l2:            ns["class_out"] = 1
                else:                     ns["class_out"] = 2
                ns["state"] = self.S_DONE
        elif st == self.S_DONE:
            ns["done"] = 1
            ns["state"] = self.S_IDLE

        # ---- commit ---------------------------------------------------------
        self.state = ns["state"]; self.step = ns["step"]; self.done = ns["done"]
        self.class_out = ns["class_out"]
        self.hid_start = ns["hid_start"]; self.hid_last = ns["hid_last"]
        self.hid_data = ns["hid_data"]
        self.out_start = ns["out_start"]; self.out_last = ns["out_last"]
        self.out_data = ns["out_data"]
        self.hstore = ns["hstore"]
        self.out_n = out_next


def run_inference(top, x):
    """Pulse start, run until done, return class_out."""
    top.tick(1, 1, x)                      # start pulse (in S_IDLE)
    for _ in range(60):
        top.tick(1, 0, x)
        if top.done:
            return top.class_out
    raise RuntimeError("inference never finished")


def main():
    w_all = load_mem(os.path.join(ROOT, "weights", "weights.mem"))
    b_all = load_mem(os.path.join(ROOT, "weights", "biases.mem"))
    td    = load_mem(os.path.join(ROOT, "weights", "test_data.mem"))

    # rebuild per-neuron views for the pure reference.
    # NOTE: the .mem values are raw 16-bit hex; forward_fixed/neuron_fixed do a
    # plain int multiply, so they must be sign-extended to match the Verilog
    # `wire signed` interpretation (the RTL model does this via s16() itself).
    Wh = [[s16(w_all[n*4 + i]) for i in range(4)] for n in range(8)]
    bh = [s16(v) for v in b_all[0:8]]
    Wo = [[s16(w_all[32 + o*8 + k]) for k in range(8)] for o in range(3)]
    bo = [s16(v) for v in b_all[8:11]]

    top = NNTop(w_all, b_all)
    # hold reset a few cycles
    for _ in range(3):
        top.tick(0, 0, [0, 0, 0, 0])

    print("Cycle-accurate RTL model vs fixed-point reference vs label")
    print("-" * 62)
    print(f"{'#':>2} {'features (Q8 hex)':<26} {'label':>5} {'ref':>4} {'rtl':>4}  res")
    ok = True
    for t in range(10):
        row = td[t*5:t*5+5]
        x, label = row[0:4], row[4]
        ref, _ = forward_fixed(x, Wh, bh, Wo, bo)
        rtl = run_inference(top, x)
        good = (rtl == ref == label)
        ok &= good
        feats = " ".join(f"{v:04x}" for v in x)
        print(f"{t:>2} {feats:<26} {label:>5} {ref:>4} {rtl:>4}  "
              f"{'PASS' if good else 'FAIL'}")
    print("-" * 62)
    print("ALL PASS" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
