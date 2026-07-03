// ============================================================================
// tb_neuron.v  -  self-checking testbench for the single MAC neuron
// ----------------------------------------------------------------------------
// Drives 4 known inputs/weights + a bias and checks the ReLU output.
//
// Worked example (Q8, all real values):
//   inputs  = [ 1.0,  2.0, -1.0,  0.5 ]   -> hex 0100 0200 ff00 0080
//   weights = [ 0.5,  1.0,  1.0,  2.0 ]   -> hex 0080 0100 0100 0200
//   bias    =  0.25                        -> hex 0040
//   sum = 1*0.5 + 2*1.0 + (-1)*1.0 + 0.5*2.0 + 0.25 = 2.75  (>0, ReLU passes)
//   out = 2.75 in Q8 = 2.75*256 = 704 = 0x02c0
// These expected numbers were also confirmed by the bit-accurate Python model
// in python/train_and_export.py.
// ============================================================================
`timescale 1ns/1ps
module tb_neuron;

    reg         clk = 0, rst_n = 0, start = 0, last = 0;
    reg  [15:0] data_in = 0, weight_in = 0, bias = 0;
    wire [15:0] out;
    wire        valid;

    // 100 MHz clock
    always #5 clk = ~clk;

    // device under test
    neuron #(.USE_RELU(1)) dut (
        .clk(clk), .rst_n(rst_n), .start(start),
        .data_in(data_in), .weight_in(weight_in), .bias(bias),
        .last(last), .out(out), .valid(valid)
    );

    // stimulus vectors
    reg [15:0] xin  [0:3];
    reg [15:0] win  [0:3];
    localparam [15:0] EXPECTED = 16'h02c0;   // 2.75 in Q8

    integer k;
    initial begin
        xin[0]=16'h0100; xin[1]=16'h0200; xin[2]=16'hff00; xin[3]=16'h0080;
        win[0]=16'h0080; win[1]=16'h0100; win[2]=16'h0100; win[3]=16'h0200;
        bias = 16'h0040;

        // reset
        rst_n = 0; start = 0; last = 0;
        repeat (3) @(posedge clk);
        rst_n = 1;
        @(posedge clk);

        // feed the 4 inputs, one per cycle
        for (k = 0; k < 4; k = k + 1) begin
            data_in   <= xin[k];
            weight_in <= win[k];
            start     <= (k == 0);
            last      <= (k == 3);
            @(posedge clk);
        end
        start <= 0; last <= 0;

        // wait for the result
        wait (valid == 1'b1);
        @(negedge clk);   // sample away from the edge

        $display("--------------------------------------------------");
        $display("neuron output = 0x%04h (Q8 dec=%0d, real=%f)",
                 out, $signed(out), $signed(out)/256.0);
        $display("expected      = 0x%04h (real=2.750000)", EXPECTED);
        if (out === EXPECTED)
            $display("RESULT: PASS");
        else
            $display("RESULT: FAIL");
        $display("--------------------------------------------------");

        repeat (2) @(posedge clk);
        $finish;
    end

    // safety timeout
    initial begin
        #10000;
        $display("RESULT: FAIL (timeout - valid never asserted)");
        $finish;
    end

endmodule
