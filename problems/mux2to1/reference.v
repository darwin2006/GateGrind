// Reference Solution: 2-to-1 Multiplexer

module mux2to1 (
    input wire a,
    input wire b,
    input wire sel,
    output wire y
);

    assign y = sel ? b : a;

endmodule
