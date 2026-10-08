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
            3'b000: begin // ADD
                {carry, result} = a + b;
                overflow = (a[DATA_WIDTH-1] == b[DATA_WIDTH-1]) && (result[DATA_WIDTH-1] != a[DATA_WIDTH-1]);
            end
            3'b001: begin // SUB
                result = a - b;
                carry  = (a < b);
                overflow = (a[DATA_WIDTH-1] != b[DATA_WIDTH-1]) && (result[DATA_WIDTH-1] != a[DATA_WIDTH-1]);
            end
            3'b010: begin // AND
                result = a & b;
            end
            3'b011: begin // OR
                result = a | b;
            end
            3'b100: begin // XOR
                result = a ^ b;
            end
            3'b101: begin // SHL
                result = a << b[2:0];
            end
            3'b110: begin // SHR
                result = a >> b[2:0];
            end
            3'b111: begin // NOP / RESERVED
                result = {DATA_WIDTH{1'b0}};
            end
            default: begin
                result = {DATA_WIDTH{1'b0}};
            end
        endcase

        zero = (result == {DATA_WIDTH{1'b0}});
    end

endmodule
