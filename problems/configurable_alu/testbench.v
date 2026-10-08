`timescale 1ns/1ps

module testbench;
    parameter DATA_WIDTH = 8;

    reg  [DATA_WIDTH-1:0] a;
    reg  [DATA_WIDTH-1:0] b;
    reg  [2:0]            opcode;
    wire [DATA_WIDTH-1:0] result;
    wire                  zero;
    wire                  carry;
    wire                  overflow;

    configurable_alu #(
        .DATA_WIDTH(DATA_WIDTH)
    ) uut (
        .a(a),
        .b(b),
        .opcode(opcode),
        .result(result),
        .zero(zero),
        .carry(carry),
        .overflow(overflow)
    );

    integer i;
    reg [DATA_WIDTH-1:0] exp_res;
    reg exp_zero, exp_carry, exp_overflow;

    task check_alu;
        input [DATA_WIDTH-1:0] in_a;
        input [DATA_WIDTH-1:0] in_b;
        input [2:0]            in_op;
        input [DATA_WIDTH-1:0] e_res;
        input                  e_zero;
        input                  e_carry;
        input                  e_overflow;
        input [256:1]          test_name;
        begin
            a = in_a;
            b = in_b;
            opcode = in_op;
            #10;
            if (result !== e_res || zero !== e_zero || carry !== e_carry || overflow !== e_overflow) begin
                $display("FAIL: %s (op=%b a=0x%h b=0x%h) -> Got (res=0x%h z=%b c=%b ov=%b), Expected (res=0x%h z=%b c=%b ov=%b)",
                         test_name, in_op, in_a, in_b, result, zero, carry, overflow, e_res, e_zero, e_carry, e_overflow);
                $finish;
            end
        end
    endtask

    initial begin
        // 1. ADD Normal
        check_alu(8'h05, 8'h03, 3'b000, 8'h08, 1'b0, 1'b0, 1'b0, "ADD_Normal");
        // 2. ADD Zero Result
        check_alu(8'h00, 8'h00, 3'b000, 8'h00, 1'b1, 1'b0, 1'b0, "ADD_Zero");
        // 3. ADD Carry Generation (Unsigned Wrap)
        check_alu(8'hFF, 8'h01, 3'b000, 8'h00, 1'b1, 1'b1, 1'b0, "ADD_Carry_Wrap");
        // 4. ADD Signed Overflow (Pos + Pos = Neg)
        check_alu(8'h7F, 8'h01, 3'b000, 8'h80, 1'b0, 1'b0, 1'b1, "ADD_Signed_Overflow_Pos");
        // 5. ADD Signed Overflow (Neg + Neg = Pos)
        check_alu(8'h80, 8'h80, 3'b000, 8'h00, 1'b1, 1'b1, 1'b1, "ADD_Signed_Overflow_Neg");

        // 6. SUB Normal
        check_alu(8'h0A, 8'h04, 3'b001, 8'h06, 1'b0, 1'b0, 1'b0, "SUB_Normal");
        // 7. SUB Zero Result
        check_alu(8'h15, 8'h15, 3'b001, 8'h00, 1'b1, 1'b0, 1'b0, "SUB_Zero");
        // 8. SUB Borrow Out (Unsigned Underflow a < b)
        check_alu(8'h00, 8'h01, 3'b001, 8'hFF, 1'b0, 1'b1, 1'b0, "SUB_Borrow_Out");
        // 9. SUB Signed Overflow (Pos - Neg = Neg, a < b so borrow out = 1)
        check_alu(8'h7F, 8'h80, 3'b001, 8'hFF, 1'b0, 1'b1, 1'b1, "SUB_Signed_Overflow");

        // 10. AND Normal
        check_alu(8'hF0, 8'hAA, 3'b010, 8'hA0, 1'b0, 1'b0, 1'b0, "AND_Normal");
        // 11. OR Normal
        check_alu(8'h0F, 8'h50, 3'b011, 8'h5F, 1'b0, 1'b0, 1'b0, "OR_Normal");
        // 12. XOR Normal
        check_alu(8'hAA, 8'hAA, 3'b100, 8'h00, 1'b1, 1'b0, 1'b0, "XOR_Zero");

        // 13. SHL Shift by 0
        check_alu(8'h45, 8'h00, 3'b101, 8'h45, 1'b0, 1'b0, 1'b0, "SHL_Zero");
        // 14. SHL Shift by 3
        check_alu(8'h03, 8'h03, 3'b101, 8'h18, 1'b0, 1'b0, 1'b0, "SHL_3");
        // 15. SHR Shift by 4
        check_alu(8'hF0, 8'h04, 3'b110, 8'h0F, 1'b0, 1'b0, 1'b0, "SHR_4");

        // 16. Reserved Opcode 3'b111
        check_alu(8'hFF, 8'hFF, 3'b111, 8'h00, 1'b1, 1'b0, 1'b0, "RESERVED_OP");

        $display("PASS: All 16 test cases passed.");
        $finish;
    end
endmodule
