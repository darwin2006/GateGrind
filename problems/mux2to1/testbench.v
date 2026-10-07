`timescale 1ns/1ps

module testbench;
    reg a;
    reg b;
    reg sel;
    wire y;

    // Instantiate Device Under Test
    mux2to1 dut (
        .a(a),
        .b(b),
        .sel(sel),
        .y(y)
    );

    reg expected_y;
    integer i;
    reg failed;

    initial begin
        failed = 0;
        for (i = 0; i < 8; i = i + 1) begin
            {sel, a, b} = i[2:0];
            #1;
            expected_y = sel ? b : a;
            if (y !== expected_y) begin
                $display("FAIL: Mismatch at sel=%b, a=%b, b=%b: expected y=%b, got y=%b", sel, a, b, expected_y, y);
                failed = 1;
                $finish;
            end
        end

        if (!failed) begin
            $display("PASS: All 8 test cases passed.");
        end
        $finish;
    end
endmodule
