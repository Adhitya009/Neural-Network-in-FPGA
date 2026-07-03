// ============================================================================
// tb_layer.v  -  self-checking testbench for the 8-neuron hidden layer
// ----------------------------------------------------------------------------
// Feeds one complete 4-value input vector into the layer and checks all 8
// ReLU outputs against the values produced by the bit-accurate Python model.
//
// Input vector (first row of weights/test_data.mem), Q8 hex:
//   074d 02e6 064d 01cd   (Iris sample: 7.30, 2.90, 6.30, 1.80)
// Expected hidden outputs (Q8 hex):
//   0000 076b 00c1 0000 0000 081d 0000 08a5
//   (neurons 0,3,4,6 are driven negative and clamped to 0 by ReLU)
//
// NOTE: layer.v loads weights.mem / biases.mem with $readmemh. Run the
// simulator from the project root, or make sure those two files are on the
// simulator's file-search path (in Vivado, add them as design sources).
// ============================================================================
`timescale 1ns/1ps
module tb_layer;

    reg         clk = 0, rst_n = 0, start = 0, last = 0;
    reg  [15:0] data_in = 0;
    wire        valid;
    wire [8*16-1:0] out_flat;

    always #5 clk = ~clk;

    layer #(.N_NEURONS(8), .N_INPUTS(4)) dut (
        .clk(clk), .rst_n(rst_n),
        .start(start), .data_in(data_in), .last(last),
        .valid(valid), .out_flat(out_flat)
    );

    // input vector and expected outputs
    reg [15:0] xin      [0:3];
    reg [15:0] expected [0:7];

    integer k, errors;
    reg [15:0] got;

    initial begin
        xin[0]=16'h074d; xin[1]=16'h02e6; xin[2]=16'h064d; xin[3]=16'h01cd;
        expected[0]=16'h0000; expected[1]=16'h076b;
        expected[2]=16'h00c1; expected[3]=16'h0000;
        expected[4]=16'h0000; expected[5]=16'h081d;
        expected[6]=16'h0000; expected[7]=16'h08a5;

        errors = 0;
        rst_n = 0; start = 0; last = 0;
        repeat (3) @(posedge clk);
        rst_n = 1;
        @(posedge clk);

        // stream the 4 features
        for (k = 0; k < 4; k = k + 1) begin
            data_in <= xin[k];
            start   <= (k == 0);
            last    <= (k == 3);
            @(posedge clk);
        end
        start <= 0; last <= 0;

        wait (valid == 1'b1);
        @(negedge clk);

        $display("--------------------------------------------------");
        $display("Hidden layer outputs (Q8 hex):");
        for (k = 0; k < 8; k = k + 1) begin
            got = out_flat[k*16 +: 16];
            $display("  neuron %0d: got=0x%04h  expected=0x%04h  %s",
                     k, got, expected[k],
                     (got === expected[k]) ? "ok" : "MISMATCH");
            if (got !== expected[k]) errors = errors + 1;
        end
        if (errors == 0) $display("RESULT: PASS");
        else             $display("RESULT: FAIL (%0d mismatches)", errors);
        $display("--------------------------------------------------");

        repeat (2) @(posedge clk);
        $finish;
    end

    initial begin
        #20000;
        $display("RESULT: FAIL (timeout - valid never asserted)");
        $finish;
    end

endmodule
