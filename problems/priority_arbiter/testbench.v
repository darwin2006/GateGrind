`timescale 1ns/1ps

module testbench;
    reg  [3:0] req;
    wire [3:0] grant;

    priority_arbiter uut (
        .req(req),
        .grant(grant)
    );

    integer i;
    reg [3:0] exp_grant;

    function [3:0] calc_exp_grant(input [3:0] r);
        begin
            if (r[3])      calc_exp_grant = 4'b1000;
            else if (r[2]) calc_exp_grant = 4'b0100;
            else if (r[1]) calc_exp_grant = 4'b0010;
            else if (r[0]) calc_exp_grant = 4'b0001;
            else           calc_exp_grant = 4'b0000;
        end
    endfunction

    initial begin
        for (i = 0; i < 16; i = i + 1) begin
            req = i[3:0];
            #10;
            exp_grant = calc_exp_grant(req);

            // Check exact grant result
            if (grant !== exp_grant) begin
                $display("FAIL: Mismatch for req=%b: expected grant=%b, got grant=%b", req, exp_grant, grant);
                $finish;
            end

            // Check one-hot or all-zero invariant
            if (grant != 4'b0000 && grant != 4'b0001 && grant != 4'b0010 && grant != 4'b0100 && grant != 4'b1000) begin
                $display("FAIL: Multi-grant or invalid grant detected for req=%b: got grant=%b", req, grant);
                $finish;
            end
        end

        $display("PASS: All 16 arbitration test vectors passed.");
        $finish;
    end
endmodule
