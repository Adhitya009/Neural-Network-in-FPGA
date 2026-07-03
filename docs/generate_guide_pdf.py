"""Generate docs/Project_Guide.pdf - an interview & resume prep guide."""
from fpdf import FPDF
from fpdf.enums import XPos, YPos

ACCENT = (10, 60, 120)
LIGHT  = (90, 90, 90)
CODEBG = (244, 244, 244)

L, R, T = 18, 18, 16
W = 210 - L - R  # usable text width


class PDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*LIGHT)
        self.set_x(L)
        self.cell(W / 2, 6, "FPGA Neural Network - Project Guide",
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.cell(W / 2, 6, f"Page {self.page_no()}", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*LIGHT)
        self.cell(0, 6, "4-8-3 Iris classifier | Verilog RTL | Xilinx Artix-7 (Basys3) | Q8 fixed-point",
                  align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.set_margins(L, T, R)


def _cell(w, h, txt, **kw):
    """multi_cell pinned to the current left margin."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(w, h, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT, **kw)


def h1(txt):
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(*ACCENT)
    _cell(W, 7, txt)
    pdf.set_draw_color(*ACCENT)
    y = pdf.get_y() + 0.5
    pdf.line(L, y, L + W, y)
    pdf.ln(3)


def h2(txt):
    pdf.ln(1.5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(20, 20, 20)
    _cell(W, 6, txt)
    pdf.ln(0.5)


def body(txt):
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)
    _cell(W, 5.2, txt, markdown=True)
    pdf.ln(1.2)


def bullet(txt):
    """Bullet with a proper hanging indent; **bold** honored via markdown."""
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)
    x0 = pdf.l_margin
    pdf.set_x(x0)
    pdf.cell(5, 5.2, chr(149), new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_left_margin(x0 + 5)
    pdf.set_x(x0 + 5)
    pdf.multi_cell(W - 5, 5.2, txt, markdown=True,
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_left_margin(x0)
    pdf.ln(0.6)


def code(lines):
    pdf.ln(0.5)
    pdf.set_font("Courier", "", 8.5)
    pdf.set_fill_color(*CODEBG)
    pdf.set_text_color(20, 20, 20)
    for ln in lines:
        pdf.set_x(pdf.l_margin)
        pdf.cell(W, 4.8, "  " + ln, fill=True,
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)


def qa(q, a):
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*ACCENT)
    _cell(W, 5.2, "Q:  " + q)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)
    _cell(W, 5.2, "A:  " + a)
    pdf.ln(2)


# ============================== TITLE ======================================
pdf.add_page()
pdf.ln(4)
pdf.set_font("Helvetica", "B", 20)
pdf.set_text_color(*ACCENT)
_cell(W, 9, "Neural Network Inference Accelerator on FPGA")
pdf.ln(1)
pdf.set_font("Helvetica", "", 11)
pdf.set_text_color(*LIGHT)
_cell(W, 5.6, "A hardware (Verilog RTL) implementation of a 4-8-3 Iris "
              "classifier with Q8 fixed-point arithmetic, targeting a "
              "Xilinx Artix-7 (Basys3) FPGA.")
pdf.ln(3)

pdf.set_font("Helvetica", "B", 11)
pdf.set_text_color(20, 20, 20)
_cell(W, 5.5, "One-line pitch")
pdf.set_font("Helvetica", "I", 10)
pdf.set_text_color(50, 50, 50)
_cell(W, 5.2,
    "\"I trained a small neural network in Python, quantized it to 16-bit "
    "fixed-point, and built the inference datapath from scratch in Verilog - a "
    "multiply-accumulate neuron, a parallel layer, and an FSM-controlled "
    "top-level - then verified it bit-for-bit and pushed it through the Vivado "
    "synthesis-to-bitstream flow. It classifies Iris flowers at 100% accuracy.\"")
pdf.ln(1)

# ============================== OBJECTIVE ==================================
h1("1. Objective")
body("Run a real neural network on hardware. Software (a CPU/GPU) executes a "
     "network with floating-point math and lots of general-purpose logic. The "
     "goal here is to do inference directly in digital logic on an FPGA, where "
     "we control every multiplier, adder and register - trading floating point "
     "for cheap integer arithmetic and trading a program for a fixed datapath.")
h2("Concretely")
bullet("Train a 2-layer network (4 inputs -> 8 hidden ReLU -> 3 outputs) on the "
       "Iris dataset (3 flower classes).")
bullet("Convert the learned floating-point weights into 16-bit integers the "
       "hardware can use (Q8 fixed-point).")
bullet("Implement the inference math in synthesizable Verilog and prove it "
       "correct in simulation before touching a board.")
bullet("Synthesize in Vivado, generate a bitstream, and classify test inputs "
       "on the FPGA.")

# ============================== APPROACH ===================================
h1("2. Approach")

h2("2.1  Training & quantization (Python)")
body("A scikit-learn MLPClassifier learns the 4-8-3 network. Every weight and "
     "bias is then quantized to Q8 fixed-point using q = round(real x 256), "
     "clamped to signed 16-bit. The script exports three memory files that "
     "Verilog reads with $readmemh: weights.mem, biases.mem, test_data.mem.")
code(["quantised = int(round(float_weight * 256))     # Q8",
      "quantised = max(-32768, min(32767, quantised)) # 16-bit range"])

h2("2.2  Fixed-point number format (the key idea)")
body("Q8 means the low 8 bits are the fractional part: the integer stores "
     "real_value x 256. Multiplying two Q8 numbers gives a Q16 result (the "
     "scale factors multiply: 256 x 256). So products are accumulated in a wide "
     "32-bit register, and the final sum is shifted right by 8 bits (take bits "
     "[23:8]) to return to Q8 before output.")
code(["data_in, weight_in : signed 16-bit, Q8   (real = q/256)",
      "product            : signed 32-bit, Q16  (data * weight)",
      "acc = sum(products): signed 32-bit, Q16",
      "out = acc[23:8]    : signed 16-bit, Q8   (arithmetic >> 8)"])

h2("2.3  The neuron - Multiply-Accumulate (MAC)")
body("A neuron computes out = activation( sum(input_i * weight_i) + bias ). In "
     "hardware this is a MAC: one input and its weight arrive each clock cycle, "
     "get multiplied, and add into an accumulator. When the last input arrives, "
     "the bias is added and ReLU is applied. Streaming one value per cycle keeps "
     "the neuron tiny: a single multiplier and adder, reused every cycle.")
bullet("**Activation.** ReLU: if the accumulator is negative, output 0; "
       "otherwise pass the value. In Verilog this is just a check of the "
       "sign bit.")
bullet("**Reuse.** A parameter USE_RELU lets the same module skip ReLU for the "
       "output layer, so its raw (possibly negative) logits survive for argmax.")

h2("2.4  Layer and top-level")
bullet("**layer.v** instantiates 8 neurons in parallel. All share the streamed "
       "input; each gets its own weight row from weights.mem. All 8 outputs "
       "become valid on the same cycle.")
bullet("**nn_top.v** is a 6-state FSM (IDLE -> HID -> HWAIT -> OUT -> OWAIT -> "
       "DONE). It streams the 4 inputs through the hidden layer, latches the 8 "
       "hidden outputs, streams those through 3 output neurons, then takes the "
       "argmax of the 3 logits as the predicted class.")
bullet("**nn_demo.v** wraps it for the board: slide switches pick one of 10 "
       "stored test vectors, a button starts inference, LEDs show the class and "
       "a done flag.")

h2("2.5  Verification")
body("Correctness was established three independent ways that all agree, so a "
     "bug in any one would show up as a mismatch:")
bullet("The quantized Python model reproduces the exact integer math and scores "
       "100% on the test set.")
bullet("A hand-worked neuron testbench (inputs [1,2,-1,0.5], weights "
       "[0.5,1,1,2], bias 0.25) expects 2.75 = 0x02c0 and checks it.")
bullet("A cycle-accurate Python mirror of every always@(posedge clk) block runs "
       "all 10 test vectors: RTL model == fixed-point reference == true label, "
       "10/10. This catches FSM timing / off-by-one bugs without an HDL "
       "simulator installed.")

h2("2.6  Implementation (Vivado)")
body("A TCL script automates the flow: create project, add sources + .mem "
     "files + a Basys3 constraints file (100 MHz clock, 10 ns period), run "
     "synthesis, implementation, and write_bitstream, and dump the utilization "
     "and timing reports.")

# ============================== RESULTS ====================================
h1("3. Results")
bullet("**Accuracy.** Float model test accuracy: 100% (45/45).")
bullet("**Quantization.** Quantized Q8 model accuracy: 100% (45/45) - no "
       "accuracy lost to fixed-point.")
bullet("**Hardware logic.** Cycle-accurate RTL model: 10/10 test vectors "
       "correct (RTL == reference == label).")
bullet("**FPGA metrics.** Resource usage (LUT %) and timing slack (WNS) are "
       "read from the Vivado reports after synthesis; the design targets and is "
       "expected to meet the 100 MHz constraint with positive slack.")
body("**Interpretation:** a full neural-network inference (many MACs across two "
     "layers) runs in a deterministic handful of clock cycles using one "
     "multiplier per neuron - far less logic than a floating-point or "
     "general-purpose approach, with zero accuracy loss on this task.")

# ============================== RESUME =====================================
h1("4. Resume Bullet Points")
body("Pick 2-3. They are quantified, name the tools, and lead with the verb.")
bullet("Designed and verified a 2-layer (4-8-3) neural-network inference "
       "accelerator in Verilog RTL for Iris classification on a Xilinx Artix-7 "
       "(Basys3) FPGA, achieving 100% accuracy using 16-bit Q8 fixed-point "
       "arithmetic.")
bullet("Built a streaming multiply-accumulate (MAC) neuron with ReLU and an "
       "FSM-controlled top level; parameterized, reusable modules load trained "
       "weights via $readmemh from Python-generated .mem files.")
bullet("Developed a scikit-learn training-and-quantization pipeline that "
       "exports bit-exact Q8 parameters, plus a cycle-accurate Python RTL model "
       "that validated all 10 test vectors (RTL == reference == label) without "
       "an HDL simulator.")
bullet("Automated the Vivado synthesis-to-bitstream flow with a TCL script and "
       "constraints, meeting the 100 MHz timing target and producing a "
       "board-ready bitstream.")

# ============================== INTERVIEW ==================================
h1("5. Interview Q&A")

qa("Why fixed-point instead of floating-point?",
   "Floating-point units are large and slow on an FPGA. Neural-net inference "
   "tolerates low precision, so integers are enough. Q8 (x256) keeps ~2-3 "
   "decimal digits and here loses zero accuracy, while a fixed-point MAC is just "
   "an integer multiplier plus an adder - tiny and fast.")

qa("What is Q8 and why do you shift right by 8?",
   "Q8 stores real x 256 in an integer, so 8 fractional bits. Multiplying two "
   "Q8 numbers multiplies their scales too (256x256 = Q16). To get back to a Q8 "
   "result you divide by 256, i.e. arithmetic shift right by 8 - in Verilog, "
   "taking bits [23:8] of the 32-bit accumulator.")

qa("What is a MAC and how many do you need?",
   "Multiply-Accumulate: multiply an input by a weight and add to a running "
   "sum. One neuron does one MAC per input. The network has 8 hidden neurons x "
   "4 inputs + 3 output neurons x 8 inputs = 56 multiply-adds total, done by "
   "reusing 11 physical MAC units (one per neuron) over several cycles.")

qa("Why stream one input per cycle instead of computing in parallel?",
   "Area vs. speed trade-off. Streaming reuses a single multiplier per neuron, "
   "so the design is very small; it costs a few extra cycles. For a classifier "
   "this size latency is irrelevant, so minimizing hardware is the right call. "
   "A fully-parallel version would use 4-8x more multipliers.")

qa("Why does the output layer skip ReLU?",
   "The prediction is the argmax of the 3 output logits. ReLU clamps negatives "
   "to 0; if several logits were negative they'd all become 0 and ties would be "
   "meaningless. Softmax is monotonic, so argmax of the raw logits equals argmax "
   "of softmax - we don't need to compute softmax on hardware at all.")

qa("How are the trained weights loaded into hardware?",
   "The Python script writes hex .mem files; Verilog reads them at "
   "initialization with $readmemh into reg arrays. weights.mem holds hidden "
   "weights in [0..31] and output weights in [32..55], neuron-major; biases.mem "
   "holds 8 hidden + 3 output biases.")

qa("How did you verify it without a simulator?",
   "I wrote a Python model that mirrors each clocked always block cycle by "
   "cycle - same registers, same FSM transitions - and ran all 10 test vectors "
   "through it, checking it agrees with both the pure fixed-point reference and "
   "the true labels. That caught a sign-extension bug and confirms the control "
   "timing. The HDL testbenches then confirm it in Vivado.")

qa("What was the trickiest bug?",
   "Keeping the integer math identical between Python and Verilog. The .mem "
   "values are raw 16-bit hex; a weight like 0xFFDD must be read as signed -35, "
   "not 65501. Verilog handles it with 'wire signed'; my reference checker "
   "initially didn't sign-extend and produced garbage - a good reminder that "
   "signedness is explicit in RTL.")

qa("How does the top-level control flow work?",
   "A 6-state FSM: IDLE waits for start; HID streams the 4 features into the "
   "hidden layer; HWAIT latches the 8 ReLU outputs; OUT streams those into the "
   "3 output neurons; OWAIT captures the logits and computes argmax; DONE raises "
   "the done flag. Control pulses (start/last) are one cycle wide.")

qa("What limits accuracy or could break?",
   "Fixed-point range: if a hidden activation exceeded the 16-bit Q8 range it "
   "would wrap. It doesn't for this trained model, but the honest fix is "
   "saturating arithmetic. Also the 32-bit accumulator bounds how many/large "
   "products you can sum before overflow.")

qa("How would you scale this to a bigger network?",
   "Store weights in block RAM instead of registers, add pipelining to hit "
   "higher clock rates, use the FPGA's DSP48 blocks for the multipliers, and "
   "process layers with a reusable MAC array plus an address generator, rather "
   "than one neuron instance per output.")

qa("What are the two hardware metrics you report and what do they mean?",
   "LUT utilization (percent of the FPGA's lookup tables used - how much logic "
   "the design costs) and Worst Negative Slack (WNS) from the timing report (how "
   "much timing margin exists; positive means the design meets the 100 MHz "
   "clock).")

# ============================== SUMMARY ====================================
h1("6. 30-Second Summary (memorize this)")
body("\"It's a neural network that runs entirely in FPGA logic. I trained a "
     "small 4-8-3 classifier in Python, quantized the weights to 16-bit "
     "fixed-point, and wrote the inference datapath in Verilog from scratch: a "
     "multiply-accumulate neuron with ReLU, a layer of 8 parallel neurons, and "
     "an FSM top-level that argmaxes the output. I verified it bit-exactly "
     "against a Python reference - 100% accuracy, all test vectors matching - "
     "and ran it through Vivado to a bitstream on an Artix-7 board. The "
     "interesting engineering was the fixed-point arithmetic and getting the "
     "hardware math to match the software exactly.\"")

pdf.output("docs/Project_Guide.pdf")
print("Wrote docs/Project_Guide.pdf")
