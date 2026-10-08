module configurable_alu #(
    parameter DATA_WIDTH = 8
) (
    input  wire [DATA_WIDTH-1:0] a,
    input  wire [DATA_WIDTH-1:0] b,
    input  wire [2:0]            opcode,
    output reg  [DATA_WIDTH-1:0] result,
    output reg                   zero,
    output reg                   carry,
    output reg                   overflow
);

    always @(*) begin
        result   = {DATA_WIDTH{1'b0}};
        carry    = 1'b0;
        overflow = 1'b0;

        case (opcode)
            3'b000: begin
                {carry, result} = a + b;
                overflow = (a[DATA_WIDTH-1] == b[DATA_WIDTH-1]) && (result[DATA_WIDTH-1] != a[DATA_WIDTH-1]);
            end
            3'b001: begin
                result = a - b;
                carry  = (a < b);
                overflow = (a[DATA_WIDTH-1] != b[DATA_WIDTH-1]) && (result[DATA_WIDTH-1] != a[DATA_WIDTH-1]);
            end
            3'b010: result = a & b;
            3'b011: result = a | b;
            3'b100: result = a ^ b;
            3'b101: result = a >> b[2:0]; // Bug: SHL performs right shift instead of left shift
            3'b110: result = a >> b[2:0];
            3'b111: result = {DATA_WIDTH{1'b0}};
            default: result = {DATA_WIDTH{1'b0}};
        endcase

        zero = (result == {DATA_WIDTH{1'b0}});
    end

endmodule
