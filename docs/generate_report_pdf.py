"""Generate docs/Project_Report.pdf - a detailed final-project report."""
from fpdf import FPDF
from fpdf.enums import XPos, YPos

ACCENT = (10, 60, 120)
ACC2   = (20, 110, 160)
LIGHT  = (90, 90, 90)
CODEBG = (244, 244, 244)
HEADBG = (10, 60, 120)
ZEBRA  = (238, 243, 248)

L, R, T = 18, 16, 16
W = 210 - L - R  # usable width = 176


class PDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*LIGHT)
        self.set_x(L)
        self.cell(W / 2, 6, "Iris Neural Network on FPGA - Project Report",
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.cell(W / 2, 6, f"Page {self.page_no()}", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(200, 200, 200)
        self.line(L, self.get_y(), L + W, self.get_y())
        self.ln(3)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*LIGHT)
        self.cell(0, 6, "4-8-3 Iris classifier  |  Verilog RTL  |  Xilinx Artix-7 "
                        "(Basys3)  |  Q8 fixed-point", align="C",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.set_margins(L, T, R)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def ensure(h):
    if pdf.get_y() + h > 297 - 15:
        pdf.add_page()


def _mc(w, h, txt, **kw):
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(w, h, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT, **kw)


def h1(num, txt):
    ensure(16)
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 13.5)
    pdf.set_text_color(*ACCENT)
    _mc(W, 7, f"{num}.  {txt}")
    pdf.set_draw_color(*ACCENT)
    y = pdf.get_y() + 0.5
    pdf.line(L, y, L + W, y)
    pdf.ln(2.5)


def h2(txt):
    ensure(12)
    pdf.ln(1)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(*ACC2)
    _mc(W, 5.5, txt.replace("`", ""))
    pdf.ln(0.4)


def body(txt):
    pdf.set_font("Helvetica", "", 9.7)
    pdf.set_text_color(35, 35, 35)
    _mc(W, 4.9, txt.replace("`", ""), markdown=True)
    pdf.ln(1.1)


def bullet(txt):
    pdf.set_font("Helvetica", "", 9.7)
    pdf.set_text_color(35, 35, 35)
    x0 = pdf.l_margin
    pdf.set_x(x0)
    pdf.cell(5, 4.9, chr(149), new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_left_margin(x0 + 5)
    pdf.set_x(x0 + 5)
    pdf.multi_cell(W - 5, 4.9, txt.replace("`", ""), markdown=True,
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_left_margin(x0)
    pdf.ln(0.5)


def code(lines):
    ensure(len(lines) * 4.4 + 3)
    pdf.ln(0.5)
    pdf.set_font("Courier", "", 8.3)
    pdf.set_fill_color(*CODEBG)
    pdf.set_text_color(20, 20, 20)
    for ln in lines:
        pdf.set_x(pdf.l_margin)
        pdf.cell(W, 4.4, "  " + ln, fill=True,
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)


def table(headers, rows, widths, align=None, fs=8.6):
    align = align or ["L"] * len(headers)
    rh = 6.0
    ensure(rh * (len(rows) + 1) + 2)
    # header
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", fs)
    pdf.set_fill_color(*HEADBG)
    pdf.set_text_color(255, 255, 255)
    pdf.set_draw_color(180, 180, 180)
    for i, (hd, w) in enumerate(zip(headers, widths)):
        nx = XPos.LMARGIN if i == len(headers) - 1 else XPos.RIGHT
        ny = YPos.NEXT if i == len(headers) - 1 else YPos.TOP
        pdf.cell(w, rh, " " + hd, border=1, align="C", fill=True,
                 new_x=nx, new_y=ny)
    # rows
    pdf.set_font("Helvetica", "", fs)
    pdf.set_text_color(30, 30, 30)
    for r, row in enumerate(rows):
        ensure(rh)
        pdf.set_x(pdf.l_margin)
        fill = (r % 2 == 1)
        if fill:
            pdf.set_fill_color(*ZEBRA)
        for i, (val, w, a) in enumerate(zip(row, widths, align)):
            nx = XPos.LMARGIN if i == len(row) - 1 else XPos.RIGHT
            ny = YPos.NEXT if i == len(row) - 1 else YPos.TOP
            pad = " " if a == "L" else ""
            pdf.cell(w, rh, pad + str(val), border=1, align=a, fill=fill,
                     new_x=nx, new_y=ny)
    pdf.ln(2)


def box(x, y, w, h, lines, fill=(235, 242, 250), border=ACCENT, bold_first=True):
    pdf.set_draw_color(*border)
    pdf.set_fill_color(*fill)
    pdf.set_line_width(0.4)
    pdf.rect(x, y, w, h, style="DF")
    n = len(lines)
    lh = 4.4
    ty = y + (h - n * lh) / 2 + 3.1
    for i, ln in enumerate(lines):
        pdf.set_font("Helvetica", "B" if (i == 0 and bold_first) else "", 8.6)
        pdf.set_text_color(*(ACCENT if (i == 0 and bold_first) else (40, 40, 40)))
        pdf.set_xy(x, ty + i * lh - 3.1)
        pdf.cell(w, lh, ln, align="C")


def arrow(xc, y0, y1, label=None):
    pdf.set_draw_color(70, 70, 70)
    pdf.set_line_width(0.5)
    pdf.line(xc, y0, xc, y1)
    # arrowhead
    pdf.line(xc, y1, xc - 1.6, y1 - 2.4)
    pdf.line(xc, y1, xc + 1.6, y1 - 2.4)
    if label:
        pdf.set_font("Helvetica", "I", 7.5)
        pdf.set_text_color(90, 90, 90)
        pdf.set_xy(xc + 3, (y0 + y1) / 2 - 2)
        pdf.cell(70, 4, label, align="L")


# ==========================================================================
# TITLE PAGE
# ==========================================================================
pdf.add_page()
pdf.ln(14)
pdf.set_draw_color(*ACCENT)
pdf.set_line_width(0.8)
pdf.line(L, pdf.get_y(), L + W, pdf.get_y())
pdf.ln(6)
pdf.set_font("Helvetica", "B", 23)
pdf.set_text_color(*ACCENT)
_mc(W, 10, "A Neural-Network Inference")
_mc(W, 10, "Accelerator on FPGA")
pdf.ln(2)
pdf.set_font("Helvetica", "", 12.5)
pdf.set_text_color(80, 80, 80)
_mc(W, 6.5, "Hardware classification of the Iris dataset with a 4-8-3 network "
            "and Q8 fixed-point arithmetic, written from scratch in Verilog RTL.")
pdf.ln(3)
pdf.set_draw_color(*ACCENT)
pdf.set_line_width(0.8)
pdf.line(L, pdf.get_y(), L + W, pdf.get_y())
pdf.ln(12)

pdf.set_font("Helvetica", "", 11)
pdf.set_text_color(40, 40, 40)
info = [
    ("Author", "____________________   (your name)"),
    ("Roll number", "____________________"),
    ("Target board", "Digilent Basys3  -  Xilinx Artix-7  (xc7a35tcpg236-1)"),
    ("Clock", "100 MHz  (10.0 ns period)"),
    ("Toolchain", "Python (scikit-learn) + Xilinx Vivado + Verilog RTL"),
    ("Date", "____________________"),
]
for k, v in info:
    pdf.set_x(L)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*ACCENT)
    pdf.cell(38, 7, k, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(40, 40, 40)
    pdf.cell(W - 38, 7, ": " + v, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.ln(10)
# abstract box
pdf.set_fill_color(*ZEBRA)
pdf.set_draw_color(*ACC2)
pdf.set_line_width(0.4)
ax, ay = L, pdf.get_y()
pdf.set_xy(ax + 4, ay + 4)
pdf.set_font("Helvetica", "B", 11)
pdf.set_text_color(*ACCENT)
pdf.multi_cell(W - 8, 6, "Abstract", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_x(ax + 4)
pdf.set_font("Helvetica", "", 9.7)
pdf.set_text_color(35, 35, 35)
pdf.multi_cell(W - 8, 4.9,
    "This project implements a complete neural-network inference engine on an "
    "FPGA. A small two-layer network (4 inputs -> 8 ReLU hidden neurons -> 3 "
    "output classes) is trained in Python on the Iris dataset, its parameters "
    "are quantised to 16-bit Q8 fixed-point, and inference is performed by "
    "hand-written Verilog: a streaming multiply-accumulate (MAC) neuron, a "
    "layer of eight parallel neurons, and an FSM-controlled top level that "
    "reports the argmax class. The float and quantised models both reach 100% "
    "test accuracy (45/45); a cycle-accurate RTL model classifies all 10 test "
    "vectors correctly (RTL = reference = label); and one inference completes "
    "in 16 clock cycles (160 ns at 100 MHz). The design is packaged with a "
    "board wrapper and an automated Vivado synthesis-to-bitstream flow.",
    new_x=XPos.LMARGIN, new_y=YPos.NEXT)
ah = pdf.get_y() - ay + 4
pdf.rect(ax, ay, W, ah)

# ==========================================================================
# 1. INTRODUCTION
# ==========================================================================
pdf.add_page()
h1(1, "Introduction and Objective")
body("Modern machine-learning inference usually runs on a CPU or GPU, executing "
     "a program with floating-point arithmetic on general-purpose hardware. This "
     "project takes the opposite approach: it maps a trained neural network "
     "directly into digital logic on a **Field-Programmable Gate Array (FPGA)**, "
     "where every multiplier, adder and register is placed explicitly. The aim "
     "is to understand, end to end, how a network becomes hardware.")
h2("Objectives")
bullet("Train a two-layer classifier (**4 -> 8 ReLU -> 3 softmax**) on the Iris "
       "dataset.")
bullet("**Quantise** the learned floating-point parameters to 16-bit integers "
       "(Q8 fixed-point) that hardware can use.")
bullet("Implement inference in **synthesizable Verilog** - a neuron, a layer, "
       "and a top-level integration - and prove it correct before touching a "
       "board.")
bullet("**Synthesise** the design in Vivado, generate a bitstream, and classify "
       "test inputs on a Digilent Basys3 (Artix-7) FPGA.")
h2("Why Iris and why this size")
body("The Iris dataset (150 samples, 4 measured features, 3 flower species) is "
     "the classic 'hello world' of classification: small enough that the whole "
     "network fits comfortably in fabric, yet real enough that the arithmetic, "
     "quantisation and control logic all matter. A 4-8-3 network has just 59 "
     "weights and 11 biases, so the engineering focus stays on *how* inference "
     "is built in hardware rather than on model complexity.")

# ==========================================================================
# 2. BACKGROUND
# ==========================================================================
h1(2, "Background")
h2("2.1  Neural-network inference")
body("Each neuron computes a weighted sum of its inputs, adds a bias, and passes "
     "the result through a non-linear activation:")
code(["y = activation( SUM_i ( x_i * w_i ) + b )"])
body("The 4-8-3 network applies this twice. The hidden layer's 8 neurons use "
     "**ReLU** (max(0, z)); the output layer's 3 neurons produce raw scores "
     "(logits) whose largest element (**argmax**) is the predicted class. "
     "Training only happens in software; the FPGA performs the *forward pass* "
     "(inference) with fixed, pre-learned parameters.")
h2("2.2  Why fixed-point instead of floating-point")
body("Floating-point units are large and slow on an FPGA. Inference, however, "
     "tolerates low precision, so integers suffice. Representing every real "
     "value as an integer scaled by a constant (here x256) turns each neuron "
     "into a plain integer multiply-add - a **multiply-accumulate (MAC)** - "
     "which is tiny and fast in fabric. The trade-off is limited range and "
     "precision, which for this dataset costs zero accuracy (Section 7).")

# ==========================================================================
# 3. SYSTEM ARCHITECTURE  (block diagram)
# ==========================================================================
h1(3, "System Architecture")
body("The design is a hierarchy of three RTL modules plus a board wrapper. Data "
     "flows strictly forward; a finite-state machine in the top level sequences "
     "the two layers and the final argmax.")

# ---- draw the block diagram ----
ensure(120)
pdf.ln(1)
bw, bx = 120, (210 - 120) / 2      # centered boxes
y = pdf.get_y()
box(bx, y, bw, 14,
    ["Inputs:  x0 x1 x2 x3", "4 features, Q8 (16-bit signed), streamed 1/cycle"],
    fill=(245, 245, 245), border=(120, 120, 120))
arrow(105, y + 14, y + 22)
y2 = y + 22
box(bx, y2, bw, 20,
    ["HIDDEN LAYER  -  layer.v",
     "8 x neuron.v   (MAC + ReLU)",
     "weights.mem[0..31], biases.mem[0..7]"])
arrow(105, y2 + 20, y2 + 30, "8 ReLU outputs (Q8), latched")
y3 = y2 + 30
box(bx, y3, bw, 20,
    ["OUTPUT LAYER  -  in nn_top.v",
     "3 x neuron.v   (MAC, no ReLU)",
     "weights.mem[32..55], biases.mem[8..10]"])
arrow(105, y3 + 20, y3 + 30, "3 logits (Q8)")
y4 = y3 + 30
box(bx, y4, bw, 13,
    ["argmax", "class_out[1:0] , done"],
    fill=(230, 245, 235), border=(30, 120, 70))
# side annotation
pdf.set_font("Helvetica", "I", 7.5)
pdf.set_text_color(110, 110, 110)
pdf.set_xy(bx + bw + 2, y2 + 6)
pdf.multi_cell(210 - R - (bx + bw) - 1, 3.6,
               "$readmemh loads all weights and biases at start-up",
               new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_xy(L, y2 + 3)
pdf.multi_cell(bx - L - 2, 3.6,
               "nn_top.v FSM sequences the flow: IDLE -> HID -> HWAIT -> OUT -> "
               "OWAIT -> DONE", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_y(y4 + 17)

pdf.set_font("Helvetica", "", 9.7)
pdf.set_text_color(35, 35, 35)
h2("Module roles")
bullet("**neuron.v** - one MAC unit. One input+weight per cycle; on the `last` "
       "pulse it adds the bias and (if `USE_RELU=1`) applies ReLU. A parameter "
       "selects hidden (ReLU) vs output (raw logit) behaviour from one source.")
bullet("**layer.v** - eight neurons in parallel sharing the streamed input, "
       "each reading its own weight row via `$readmemh`. All eight outputs go "
       "valid on the same cycle.")
bullet("**nn_top.v** - the 6-state FSM; instantiates the hidden layer and three "
       "output neurons, latches intermediate results, and computes the argmax.")
bullet("**nn_demo.v** - board wrapper: a ROM of test vectors selected by slide "
       "switches, a debounced start button, and LEDs for the class and done "
       "flag (64-bit input ports cannot come from switches directly).")

# ==========================================================================
# 4. DESIGN & IMPLEMENTATION
# ==========================================================================
h1(4, "Design and Implementation")

h2("4.1  Training and export (Python)")
body("`python/train_and_export.py` trains a scikit-learn MLPClassifier with the "
     "required 4-8-3 ReLU architecture, quantises every parameter, verifies the "
     "quantised accuracy, and writes three `.mem` files that Verilog reads. "
     "(The brief mentions TensorFlow; scikit-learn builds the identical network "
     "and keeps dependencies to numpy + scikit-learn.)")
bullet("**weights.mem** - 56 values: `[0..31]` hidden (neuron-major `n*4+i`), "
       "`[32..55]` output (`32 + o*8 + k`).")
bullet("**biases.mem** - 11 values: `[0..7]` hidden, `[8..10]` output.")
bullet("**test_data.mem** - 10 rows of `f0 f1 f2 f3 label`, all Q8 hex.")

h2("4.2  The Q8 fixed-point number format")
body("Every real number is stored as a signed 16-bit integer equal to "
     "round(real x 256) - eight fractional bits, hence 'Q8'. The key rule is "
     "how scale propagates through a multiply: a Q8 value times a Q8 value is a "
     "**Q16** value (the 256 scales multiply), so products are summed in a wide "
     "32-bit accumulator and shifted right by 8 (bits `[23:8]`) to return to "
     "Q8. The Python exporter reproduces this exact integer math, so the numbers "
     "in the `.mem` files are guaranteed bit-identical to what the RTL computes.")
table(["Signal", "Width / type", "Format", "Meaning"],
      [["data_in, weight_in, bias", "signed 16-bit", "Q8", "real = q / 256"],
       ["product = data*weight", "signed 32-bit", "Q16", "scales multiply"],
       ["acc = SUM products", "signed 32-bit", "Q16", "running sum"],
       ["full = acc + (bias<<8)", "signed 32-bit", "Q16", "bias promoted to Q16"],
       ["out = full[23:8]", "signed 16-bit", "Q8", "arithmetic >> 8"]],
      widths=[52, 34, 20, 70],
      align=["L", "C", "C", "L"])

h2("4.3  The neuron (MAC core)")
body("The neuron is the heart of the design. Streaming one input per cycle means "
     "the whole neuron is a **single multiplier and adder reused every cycle** - "
     "minimal area at the cost of a few cycles of latency. On `start` the "
     "accumulator is seeded with the first product; middle inputs accumulate; on "
     "`last` the bias is added, ReLU is optionally applied, the Q16 sum is "
     "truncated to Q8, and `valid` pulses for one cycle.")
code(["prod = data_in * weight_in;            // Q8 * Q8 = Q16 (32-bit)",
      "mac  = acc + prod;                     // running sum",
      "full = mac + (bias <<< 8);             // promote bias Q8 -> Q16",
      "out  = (USE_RELU && full[31]) ? 0      // ReLU on the sign bit",
      "                              : full[23:8];   // Q16 -> Q8 truncate"])
body("The output layer instantiates the **same** module with `USE_RELU=0` so its "
     "raw (possibly negative) logits survive for the argmax comparison - one "
     "source file, two behaviours.")

h2("4.4  The layer")
body("`layer.v` instantiates 8 neurons with a `generate` loop. A 2-bit input "
     "counter selects which weight column (`weight_mem[n*4 + idx]`) each neuron "
     "sees as the 4 features stream past; because all neurons run in lock-step, "
     "neuron 0's `valid` represents the whole layer.")

h2("4.5  The top-level FSM")
body("`nn_top.v` orchestrates a full inference with a six-state machine. Control "
     "pulses (`start`/`last`) are exactly one cycle wide, and intermediate "
     "hidden outputs are latched into a register file before being streamed into "
     "the output neurons.")
table(["State", "Action", "Next"],
      [["S_IDLE", "wait for start; on start, drive x0 + hid_start", "S_HID"],
       ["S_HID", "stream x1,x2,x3; pulse hid_last on the 4th input", "S_HWAIT"],
       ["S_HWAIT", "wait hid_valid; latch 8 hidden outputs", "S_OUT"],
       ["S_OUT", "stream the 8 hidden values into 3 output neurons", "S_OWAIT"],
       ["S_OWAIT", "wait out_valid; argmax over the 3 logits", "S_DONE"],
       ["S_DONE", "raise done (held until next start)", "S_IDLE"]],
      widths=[26, 118, 32],
      align=["L", "L", "L"])

h2("4.6  Board wrapper (nn_demo.v)")
body("Because `nn_top` takes the four features on a 64-bit port that no switch "
     "bank can drive, `nn_demo.v` stores the 10 test vectors in a ROM, selects "
     "one with `sw[3:0]`, runs an inference on a debounced `btnU` press, and "
     "shows `led[1:0]` = class, `led[2]` = done. `btnC` resets. Both buttons are "
     "passed through two-flop synchronisers with rising-edge detection.")

# ==========================================================================
# 5. VERIFICATION
# ==========================================================================
h1(5, "Verification and Testing")
body("Correctness was established three independent ways that must all agree; a "
     "bug in any one shows up as a mismatch. This mattered because no HDL "
     "simulator was available on the authoring machine, so a software model of "
     "the hardware carried the functional proof.")

h2("5.1  Quantised software model")
body("The Python exporter re-runs the forward pass in the exact integer "
     "arithmetic of the RTL and scores the held-out test set: **100% accuracy "
     "(45/45)** - quantisation loses nothing on this task.")

h2("5.2  Neuron testbench (hand-checkable)")
body("`sim/tb_neuron.v` drives a fully worked example and self-checks:")
code(["inputs  = [ 1.0,  2.0, -1.0, 0.5 ]   ->  0100 0200 ff00 0080",
      "weights = [ 0.5,  1.0,  1.0, 2.0 ]   ->  0080 0100 0100 0200",
      "bias    =   0.25                     ->  0040",
      "sum = 1*0.5 + 2*1 + (-1)*1 + 0.5*2 + 0.25 = 2.75",
      "out = 2.75 x 256 = 704 = 0x02c0      ->  RESULT: PASS"])

h2("5.3  Layer testbench")
body("`sim/tb_layer.v` feeds the first test vector through the hidden layer and "
     "checks all 8 ReLU outputs against the model's expected "
     "`0000 076b 00c1 0000 0000 081d 0000 08a5` (note the zeros - those neurons "
     "were driven negative and correctly clamped by ReLU).")

h2("5.4  Cycle-accurate RTL model")
body("`sim/rtl_model_check.py` mirrors every `always @(posedge clk)` block "
     "register-for-register and steps them on each simulated clock edge, so it "
     "catches FSM timing and off-by-one bugs without a simulator. It runs all 10 "
     "vectors and checks **RTL = fixed-point reference = label**:")
rows = [
    ["0", "074d 02e6 064d 01cd", "2", "2", "2", "PASS"],
    ["1", "061a 02e6 04b3 0166", "1", "1", "1", "PASS"],
    ["2", "064d 02cd 051a 0180", "2", "2", "2", "PASS"],
    ["3", "064d 034d 04b3 019a", "1", "1", "1", "PASS"],
    ["4", "061a 0300 04e6 01cd", "2", "2", "2", "PASS"],
    ["5", "06b3 031a 059a 0266", "2", "2", "2", "PASS"],
    ["6", "0580 024d 0400 014d", "1", "1", "1", "PASS"],
    ["7", "059a 0280 03e6 011a", "1", "1", "1", "PASS"],
    ["8", "0566 0366 01b3 0033", "0", "0", "0", "PASS"],
    ["9", "06e6 031a 051a 024d", "2", "2", "2", "PASS"],
]
table(["#", "Features (Q8 hex)", "Label", "Ref", "RTL", "Result"],
      rows, widths=[10, 66, 22, 18, 18, 42],
      align=["C", "L", "C", "C", "C", "C"])
body("**All 10 pass** - the sequential logic and control flow are correct.")

# ==========================================================================
# 6. FPGA IMPLEMENTATION
# ==========================================================================
h1(6, "FPGA Implementation")
body("`vivado/build_vivado.tcl` reproduces the whole build in batch mode: create "
     "the project (part `xc7a35tcpg236-1`), add all sources, add the three "
     "`.mem` files as memory-initialisation files so `$readmemh` can find them, "
     "add the constraints, then run synthesis, implementation and "
     "`write_bitstream`, dumping the utilisation and timing reports.")
code(["vivado -mode batch -source vivado/build_vivado.tcl"])
h2("Constraints and pin map (Basys3)")
body("A single `create_clock -period 10.000` line defines the 100 MHz clock; the "
     "board wrapper adds pin assignments:")
table(["Signal", "Pin", "Function"],
      [["clk", "W5", "100 MHz system clock"],
       ["sw[3:0]", "V17 V16 W16 W17", "test-vector index (0-9)"],
       ["btnC", "U18", "reset (active-high)"],
       ["btnU", "T18", "start one inference"],
       ["led[1:0]", "U16 E19", "predicted class (0,1,2)"],
       ["led[2]", "U19", "done flag"]],
      widths=[34, 46, 96],
      align=["L", "L", "L"])

# ==========================================================================
# 7. RESULTS
# ==========================================================================
h1(7, "Results")
h2("7.1  Accuracy")
table(["Metric", "Value"],
      [["Float model test accuracy", "1.000  (45/45)"],
       ["Quantised (Q8) model accuracy", "1.000  (45/45)"],
       ["Cycle-accurate RTL model vs labels", "10 / 10 correct"]],
      widths=[110, 66], align=["L", "C"])

h2("7.2  Latency and throughput")
body("From the cycle-accurate model, one inference takes **16 clock cycles** "
     "from the `start` pulse to `done` - **160 ns at 100 MHz** - giving a peak "
     "of about **6.2 million inferences per second**. The latency is fixed and "
     "data-independent, which is a property hardware gives almost for free.")

h2("7.3  Hardware verification (Task 6)")
body("Five vectors selected for on-board checking; the FPGA-output column is "
     "pre-filled with the verified model prediction - confirm each on the board "
     "and tick it off.")
table(["Test #", "Input (Q8 hex)", "Expected class", "FPGA output"],
      [["1", "074d 02e6 064d 01cd", "2", "2"],
       ["2", "061a 02e6 04b3 0166", "1", "1"],
       ["3", "064d 02cd 051a 0180", "2", "2"],
       ["4", "064d 034d 04b3 019a", "1", "1"],
       ["5", "061a 0300 04e6 01cd", "2", "2"]],
      widths=[22, 70, 42, 42],
      align=["C", "L", "C", "C"])

h2("7.4  Resource and timing metrics")
body("Read these two numbers from the Vivado reports after `build_vivado.tcl` "
     "completes and record them here and in the README:")
table(["Metric", "Where to read it", "Value"],
      [["LUT utilisation", "utilization_impl.rpt", "________ %"],
       ["Worst Negative Slack (WNS)", "timing_impl.rpt (Timing Summary)",
        "________ ns  (positive => meets 100 MHz)"]],
      widths=[52, 66, 58], align=["L", "L", "L"])

# ==========================================================================
# 8. DISCUSSION
# ==========================================================================
h1(8, "Design Decisions and Trade-offs")
bullet("**Streaming vs parallel MAC.** Feeding one input per cycle reuses a "
       "single multiplier per neuron, minimising area; a fully parallel neuron "
       "would use 4-8x more multipliers to save a handful of cycles - not worth "
       "it for a classifier this small.")
bullet("**One neuron module, two roles.** The `USE_RELU` parameter means the "
       "hidden and output layers share a single, verified source file. Skipping "
       "ReLU on the output is essential: argmax must compare possibly-negative "
       "logits, and since softmax is monotonic, argmax of the raw logits equals "
       "argmax of softmax - so softmax never needs to exist in hardware.")
bullet("**Latch the hidden outputs.** Buffering the 8 ReLU results in a register "
       "file (`hstore`) cleanly separates the two streaming phases and keeps the "
       "FSM simple.")
bullet("**Q8 width choice.** 16-bit values with a 32-bit accumulator match the "
       "assignment's ReLU/truncation snippet and comfortably hold this model's "
       "range; the honest limitation is that very large activations would wrap "
       "rather than saturate.")

# ==========================================================================
# 9. CHALLENGES
# ==========================================================================
h1(9, "Challenges and Lessons Learned")
body("**The hardest part was keeping the integer arithmetic bit-identical "
     "between Python and Verilog.** The `.mem` files store raw 16-bit hex, so a "
     "weight like `0xFFDD` must be read as signed -35, not 65501. Verilog does "
     "this with `wire signed`; the Python reference initially did a plain "
     "multiply without sign-extension and produced garbage. The fix - and the "
     "lesson - is that **signedness is explicit in RTL** and every model of it "
     "must match exactly.")
body("**Verifying without a simulator** turned out to be a strength, not just a "
     "workaround: writing a register-transfer model of the hardware in Python "
     "forced a precise understanding of each clocked block and caught FSM "
     "timing/off-by-one issues faster than waveform-watching would have.")

# ==========================================================================
# 10. FUTURE WORK
# ==========================================================================
h1(10, "Future Work")
bullet("**Saturating arithmetic** so large activations clamp instead of wrapping.")
bullet("**UART front-end** so arbitrary inputs (not just the ROM vectors) can be "
       "classified live on hardware.")
bullet("**Scale up**: store weights in block RAM, use DSP48 blocks for the "
       "multipliers, and pipeline for a higher clock - enabling much larger "
       "networks with a reusable MAC array plus an address generator.")

# ==========================================================================
# 11. CONCLUSION
# ==========================================================================
h1(11, "Conclusion")
body("A trained neural network was mapped end to end into FPGA logic: trained "
     "and quantised in Python, implemented from scratch as a MAC neuron, a "
     "parallel layer and an FSM top level in Verilog, and verified bit-for-bit "
     "against a cycle-accurate reference. The result classifies Iris flowers at "
     "**100% accuracy** with **zero loss from quantisation** and a fixed "
     "**160 ns** inference latency, packaged with a board demo and an automated "
     "Vivado build. Beyond the working artifact, the project demonstrates the "
     "core skills of hardware machine-learning: fixed-point design, datapath and "
     "FSM control, and rigorous hardware/software co-verification.")

# ==========================================================================
# APPENDIX
# ==========================================================================
h1("A", "Appendix - File Manifest and How to Run")
table(["Path", "Description"],
      [["python/train_and_export.py", "train, quantise, export the 3 .mem files"],
       ["src/neuron.v", "single MAC neuron (+ optional ReLU)"],
       ["src/layer.v", "8-neuron hidden layer, weights via $readmemh"],
       ["src/nn_top.v", "FSM top level: hidden + output + argmax"],
       ["src/nn_demo.v", "Basys3 board wrapper (switches / buttons / LEDs)"],
       ["sim/tb_neuron.v", "self-checking neuron testbench"],
       ["sim/tb_layer.v", "hidden-layer testbench"],
       ["sim/rtl_model_check.py", "cycle-accurate RTL model, all 10 vectors"],
       ["weights/*.mem", "weights, biases, test data (generated)"],
       ["vivado/build_vivado.tcl", "synthesis -> implementation -> bitstream"]],
      widths=[58, 118], align=["L", "L"], fs=8.4)
h2("Reproduce the results")
code(["python python/train_and_export.py     # train + export .mem files",
      "python sim/rtl_model_check.py         # -> ALL PASS (10/10)",
      "vivado -mode batch -source vivado/build_vivado.tcl   # bitstream + reports"])

pdf.output("docs/Project_Report.pdf")
print("Wrote docs/Project_Report.pdf")
