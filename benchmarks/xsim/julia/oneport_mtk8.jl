# OnePort and Winding for ModelingToolkit 8 (Julia 1.9): defaults of algebraic unknowns are
# start guesses of the initialization there (XsimComponents.jl).

@mtkmodel OnePort begin
    @components begin
        p = Pin()
        n = Pin()
    end
    @variables begin
        v(t) = 0.0
        i(t) = 0.0
    end
    @equations begin
        v ~ p.v - n.v
        0 ~ p.i + n.i
        i ~ p.i
    end
end

# One winding of a coupled-inductor group: v = R i + L_kk di/dt + vm, where the mutual voltage
# vm = sum_j M_kj di_j/dt is tied to the other windings by an equation in the generated script.
@mtkmodel Winding begin
    @extend v, i = oneport = OnePort()
    @parameters begin
        L
        R = 0.0
    end
    @variables begin
        il(t), [irreducible = true]
        vm(t) = 0.0
    end
    @equations begin
        il ~ i
        v ~ R * i + L * D(il) + vm
    end
end
