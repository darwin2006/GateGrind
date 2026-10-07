// Broken Solution 2: Always outputs input a
module mux2to1 (
    input wire a,
    input wire b,
    input wire sel,
    output wire y
);

    assign y = a;

endmodule
