// ============================================================================
// neuron.v  -  single Multiply-Accumulate (MAC) neuron with ReLU
// ----------------------------------------------------------------------------
// One input value and its weight arrive per clock cycle. The neuron multiplies
// them and adds the product to an internal accumulator. When `last` is pulsed
// (on the final input), it adds the bias and, if USE_RELU is set, applies the
// ReLU activation, then presents the result on `out` with `valid` high for one
// cycle.
//
// Fixed-point (Q8):
//   data_in, weight_in, bias   : signed 16-bit, Q8   (real value = q / 256)
//   product  = data_in*weight  : signed 32-bit, Q16
//   acc      = sum of products : signed 32-bit, Q16
//   full     = acc + (bias<<8) : signed 32-bit, Q16  (bias promoted Q8 -> Q16)
//   out      = full[23:8]      : signed 16-bit, Q8   (arithmetic >> 8)
//
// USE_RELU = 1 (default) -> hidden-layer neuron (ReLU applied)
// USE_RELU = 0           -> output-layer neuron (raw logit, needed for argmax)
// ============================================================================
module neuron #(
    parameter USE_RELU = 1
) (
    input  wire        clk,
    input  wire        rst_n,      // active-low reset
    input  wire        start,      // pulse high for 1 cycle on the FIRST input
    input  wire [15:0] data_in,    // one input value at a time (Q8 format)
    input  wire [15:0] weight_in,  // matching weight for that input
    input  wire [15:0] bias,       // bias value (Q8 format)
    input  wire        last,       // pulse high on the final input
    output reg  [15:0] out,        // result after ReLU (Q8 format)
    output reg         valid       // high for 1 cycle when output is ready
);

    // ---- signed views of the ports ----------------------------------------
    wire signed [15:0] d = data_in;
    wire signed [15:0] w = weight_in;
    wire signed [15:0] b = bias;

    // ---- combinational MAC math -------------------------------------------
    wire signed [31:0] prod = d * w;                 // Q8 * Q8 = Q16
    reg  signed [31:0] acc;                           // running accumulator
    wire signed [31:0] mac  = acc + prod;            // acc + current product
    wire signed [31:0] full = mac + ({{16{b[15]}}, b} <<< 8); // + bias (Q8->Q16)

    // ReLU + Q16->Q8 truncation (bits [23:8]).  For output neurons (USE_RELU=0)
    // the sign is kept so argmax can compare negative logits.
    wire [15:0] relu_out = (USE_RELU && full[31]) ? 16'd0 : full[23:8];

    always @(posedge clk) begin
        if (!rst_n) begin
            acc   <= 32'sd0;
            out   <= 16'd0;
            valid <= 1'b0;
        end else begin
            valid <= 1'b0;                 // default: pulse valid only on `last`
            if (last) begin
                out   <= relu_out;         // final result (bias added, activated)
                valid <= 1'b1;
                acc   <= 32'sd0;           // clear for the next inference
            end else if (start) begin
                acc   <= prod;             // first input starts a fresh sum
            end else begin
                acc   <= mac;              // accumulate middle inputs
            end
        end
    end

endmodule
