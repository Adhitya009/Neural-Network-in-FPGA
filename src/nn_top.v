// ============================================================================
// nn_top.v  -  top-level 4-8-3 neural network inference engine
// ----------------------------------------------------------------------------
// Connects the 8-neuron hidden layer (layer.v, ReLU) to a 3-neuron output
// layer (raw logits) and reports the argmax as the predicted Iris class.
//
// Operation (started by a 1-cycle pulse on `start`):
//   1. Stream the 4 input features x0..x3 into the hidden layer.
//   2. Latch the 8 ReLU hidden outputs.
//   3. Stream those 8 values into the 3 output neurons (no ReLU).
//   4. argmax over the 3 logits -> class_out (0,1,2);  done goes high.
//
// Inputs arrive packed:  x_flat = { x3, x2, x1, x0 }, each 16-bit Q8.
// On a real board this port would be driven by a UART/switch wrapper; the
// testbench drives it directly from test_data.mem.
// ============================================================================
module nn_top (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,          // pulse high to begin one inference
    input  wire [63:0] x_flat,         // 4 x 16-bit Q8 input features
    output reg  [1:0]  class_out,      // predicted class (0,1,2)
    output reg         done            // high when class_out is valid
);

    // ---- output-layer parameters loaded from the same .mem files -----------
    // weights.mem holds 56 values: [0..31] hidden, [32..55] output (neuron-major)
    // biases.mem  holds 11 values: [0..7] hidden, [8..10] output
    reg [15:0] w_all [0:55];
    reg [15:0] b_all [0:10];
    initial begin
        $readmemh("weights.mem", w_all, 0, 55);
        $readmemh("biases.mem",  b_all, 0, 10);
    end

    // ---- unpack the 4 input features --------------------------------------
    wire [15:0] x0 = x_flat[16*0 +: 16];
    wire [15:0] x1 = x_flat[16*1 +: 16];
    wire [15:0] x2 = x_flat[16*2 +: 16];
    wire [15:0] x3 = x_flat[16*3 +: 16];

    // ---- FSM ---------------------------------------------------------------
    localparam S_IDLE  = 3'd0,
               S_HID   = 3'd1,   // streaming inputs into hidden layer
               S_HWAIT = 3'd2,   // waiting for hidden layer result
               S_OUT   = 3'd3,   // streaming hidden outputs into output layer
               S_OWAIT = 3'd4,   // waiting for output layer result
               S_DONE  = 3'd5;

    reg [2:0] state;
    reg [2:0] step;              // input index within a streaming phase

    // ---- hidden layer instance --------------------------------------------
    reg  [15:0] hid_data;
    reg         hid_start, hid_last;
    wire        hid_valid;
    wire [8*16-1:0] hid_out_flat;

    layer #(.N_NEURONS(8), .N_INPUTS(4)) u_hidden (
        .clk(clk), .rst_n(rst_n),
        .start(hid_start), .data_in(hid_data), .last(hid_last),
        .valid(hid_valid), .out_flat(hid_out_flat)
    );

    // captured hidden outputs (Q8)
    reg [15:0] hstore [0:7];

    // ---- output layer: 3 raw-logit neurons --------------------------------
    reg  [15:0] out_data;
    reg         out_start, out_last;
    wire [2:0]  out_valid;
    wire [15:0] logit [0:2];

    genvar o;
    generate
        for (o = 0; o < 3; o = o + 1) begin : GEN_OUT
            neuron #(.USE_RELU(0)) u_out (
                .clk(clk), .rst_n(rst_n),
                .start(out_start),
                .data_in(out_data),
                .weight_in(w_all[32 + o*8 + step]),  // step = current input k
                .bias(b_all[8 + o]),
                .last(out_last),
                .out(logit[o]),
                .valid(out_valid[o])
            );
        end
    endgenerate

    // signed views for argmax
    wire signed [15:0] l0 = logit[0];
    wire signed [15:0] l1 = logit[1];
    wire signed [15:0] l2 = logit[2];

    // ---- control -----------------------------------------------------------
    integer i;
    always @(posedge clk) begin
        if (!rst_n) begin
            state     <= S_IDLE;
            step      <= 3'd0;
            done      <= 1'b0;
            class_out <= 2'd0;
            hid_start <= 1'b0; hid_last <= 1'b0; hid_data <= 16'd0;
            out_start <= 1'b0; out_last <= 1'b0; out_data <= 16'd0;
        end else begin
            // default de-assert of the 1-cycle control pulses
            hid_start <= 1'b0; hid_last <= 1'b0;
            out_start <= 1'b0; out_last <= 1'b0;

            case (state)
            // ---------------------------------------------------------------
            S_IDLE: begin
                if (start) begin
                    done      <= 1'b0;
                    step      <= 3'd0;
                    hid_data  <= x0;
                    hid_start <= 1'b1;      // first hidden input this cycle
                    state     <= S_HID;
                end
            end
            // ---------------------------------------------------------------
            S_HID: begin
                // step advances 0->1->2->3 while feeding x1,x2,x3
                step <= step + 1'b1;
                case (step)
                    3'd0: hid_data <= x1;
                    3'd1: hid_data <= x2;
                    3'd2: begin hid_data <= x3; end
                endcase
                if (step == 3'd2) hid_last <= 1'b1;   // x3 is the last input
                if (step == 3'd3) state <= S_HWAIT;    // last driven, now wait
            end
            // ---------------------------------------------------------------
            S_HWAIT: begin
                if (hid_valid) begin
                    for (i = 0; i < 8; i = i + 1)
                        hstore[i] <= hid_out_flat[i*16 +: 16];
                    // begin streaming into output layer next cycle
                    step      <= 3'd0;
                    out_data  <= hid_out_flat[0 +: 16];
                    out_start <= 1'b1;
                    state     <= S_OUT;
                end
            end
            // ---------------------------------------------------------------
            S_OUT: begin
                step <= step + 1'b1;
                out_data <= hstore[step + 1'b1];   // next hidden value
                if (step == 3'd6) out_last <= 1'b1; // 8th input (index 7)
                if (step == 3'd7) state <= S_OWAIT;
            end
            // ---------------------------------------------------------------
            S_OWAIT: begin
                if (out_valid[0]) begin
                    // argmax over the three signed logits
                    if (l0 >= l1 && l0 >= l2)      class_out <= 2'd0;
                    else if (l1 >= l2)             class_out <= 2'd1;
                    else                           class_out <= 2'd2;
                    state <= S_DONE;
                end
            end
            // ---------------------------------------------------------------
            S_DONE: begin
                done  <= 1'b1;             // result held until next `start`
                state <= S_IDLE;
            end
            endcase
        end
    end

endmodule
