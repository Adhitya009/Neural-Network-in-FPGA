// ============================================================================
// layer.v  -  one fully-connected layer built from 8 parallel neurons
// ----------------------------------------------------------------------------
// The hidden layer of the network: 8 neurons, each with 4 inputs and ReLU.
// The 4-element input vector is streamed in one value per cycle (start on the
// first value, last on the 4th). All 8 neurons share the same data_in / start /
// last but each uses its own row of weights, so all 8 outputs become valid on
// the same cycle.
//
// Weight memory layout (weights.mem, neuron-major):
//   weight_mem[n*4 + i]  =  weight of input i for neuron n   (n=0..7, i=0..3)
// Only the first 32 entries (the hidden layer) are used here.
//
// Bias memory layout (biases.mem):
//   bias_mem[n]  =  bias for hidden neuron n   (n=0..7)
// ============================================================================
module layer #(
    parameter N_NEURONS = 8,
    parameter N_INPUTS  = 4
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,                       // pulse on first input
    input  wire [15:0] data_in,                     // one Q8 feature per cycle
    input  wire        last,                        // pulse on last input
    output wire        valid,                        // high when all 8 ready
    output wire [N_NEURONS*16-1:0] out_flat          // 8 x 16-bit Q8 outputs
);

    // ---- weight / bias memories loaded from the Python-generated files -----
    reg [15:0] weight_mem [0:31];   // 8 neurons x 4 inputs (hidden portion)
    reg [15:0] bias_mem   [0:7];    // 8 hidden biases

    initial begin
        $readmemh("weights.mem", weight_mem, 0, 31);
        $readmemh("biases.mem",  bias_mem,   0, 7);
    end

    // ---- input index counter: selects which weight column to present -------
    // idx is 0 on the `start` cycle, then 1,2,3 on the following cycles.
    localparam IW = $clog2(N_INPUTS);        // index width (2 bits for 4 inputs)
    reg  [IW-1:0] cnt;
    wire [IW-1:0] idx = start ? {IW{1'b0}} : cnt;

    always @(posedge clk) begin
        if (!rst_n)      cnt <= 0;
        else if (start)  cnt <= 1;
        else             cnt <= cnt + 1'b1;
    end

    // ---- instantiate the 8 neurons ----------------------------------------
    wire [N_NEURONS-1:0] valid_bus;

    genvar n;
    generate
        for (n = 0; n < N_NEURONS; n = n + 1) begin : GEN_NEURON
            neuron #(.USE_RELU(1)) u_neuron (
                .clk       (clk),
                .rst_n     (rst_n),
                .start     (start),
                .data_in   (data_in),
                .weight_in (weight_mem[n*N_INPUTS + idx]),
                .bias      (bias_mem[n]),
                .last      (last),
                .out       (out_flat[n*16 +: 16]),
                .valid     (valid_bus[n])
            );
        end
    endgenerate

    // All neurons run in lock-step, so any neuron's valid represents the layer.
    assign valid = valid_bus[0];

endmodule
