module priority_arbiter (
    input  wire [3:0] req,
    output reg  [3:0] grant
);

    // Bug: Asserts multiple grant bits (no priority masking)
    always @(*) begin
        grant = req;
    end

endmodule
