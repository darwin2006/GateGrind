// Broken Solution 3: Uses bitwise AND instead of multiplexer logic
module mux2to1 (
    input wire a,
    input wire b,
    input wire sel,
    output wire y
);

    assign y = a & b & sel;

endmodule
