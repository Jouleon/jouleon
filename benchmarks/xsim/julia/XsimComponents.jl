# Minimal acausal electrical components for the cross-simulator comparison, written with the
# ModelingToolkit DSL (same equations as ModelingToolkitStandardLibrary.Electrical, kept local so
# the comparison does not depend on that library's version). SI units.
module XsimComponents

using ModelingToolkit

# MTK >= 9 provides the unitless independent variable; MTK 8 (the last line for Julia 1.9)
# expects the model code to declare it.
if isdefined(ModelingToolkit, :t_nounits)
    const t = ModelingToolkit.t_nounits
    const D = ModelingToolkit.D_nounits
else
    @variables t
    const D = Differential(t)
end

export Pin, Ground, Resistor, Capacitor, Inductor, Winding, VSource, ISource, PwmSwitch, Diode, Igbt, gate_r, t, D

const _System = isdefined(ModelingToolkit, :System) ? ModelingToolkit.System : ModelingToolkit.ODESystem

@connector Pin begin
    v(t)
    i(t), [connect = Flow]
end

@mtkmodel Ground begin
    @components begin
        g = Pin()
    end
    @equations begin
        g.v ~ 0
    end
end

@mtkmodel OnePort begin
    @components begin
        p = Pin()
        n = Pin()
    end
    # Start guesses for the algebraic unknowns of a DAE (e.g. a switch current); the
    # initialization of the solver makes them consistent.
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

@mtkmodel Resistor begin
    @extend v, i = oneport = OnePort()
    @parameters begin
        R
    end
    @equations begin
        v ~ i * R
    end
end

@mtkmodel Capacitor begin
    @extend v, i = oneport = OnePort()
    @parameters begin
        C
    end
    # The capacitor voltage is kept as the state (irreducible), so its initial value is the
    # element's v0 whatever state selection the simplification would otherwise make.
    @variables begin
        vc(t), [irreducible = true]
    end
    @equations begin
        vc ~ v
        D(vc) ~ i / C
    end
end

@mtkmodel Inductor begin
    @extend v, i = oneport = OnePort()
    @parameters begin
        L
    end
    # Inductor current as irreducible state, see Capacitor.
    @variables begin
        il(t), [irreducible = true]
    end
    @equations begin
        il ~ i
        D(il) ~ v / L
    end
end

"""Ideal voltage source v(t) = f(t); `f` maps the symbolic time to an expression in V."""
function VSource(f; name)
    @named oneport = OnePort()
    @unpack v = oneport
    extend(_System([v ~ f(t)], t, [], []; name = name), oneport)
end

"""Ideal current source, current f(t) in A from p through the source to n."""
function ISource(f; name)
    @named oneport = OnePort()
    @unpack i = oneport
    extend(_System([i ~ f(t)], t, [], []; name = name), oneport)
end

"""Switch resistance in Ω: r_on while the PWM gate is on, i.e. mod(t - start, period) < width
(periodic, also for t < start: a window that wraps around the period start is on at t = 0), else
r_off. start, width and period in s from `gate_window` (benchmarks/xsim/xsim/cases.py)."""
gate_r(tt, start, period, width, r_on, r_off) =
    (mod(tt - start, period) < width) ? r_on : r_off
@register_symbolic gate_r(tt, start, period, width, r_on, r_off)

function PwmSwitch(start, period, width, r_on, r_off; name)
    @named oneport = OnePort()
    @unpack v, i = oneport
    extend(_System([v ~ i * gate_r(t, start, period, width, r_on, r_off)], t, [], []; name = name), oneport)
end


"""Piecewise linear diode (kernel `Diode`): i = v/r_off + max(v - v_f0, 0)/r_on, anode p, cathode n
(v = p.v - n.v). UNTESTED: Julia is not installed where this was written."""
function Diode(v_f0, r_on, r_off; name)
    @named oneport = OnePort()
    @unpack v, i = oneport
    extend(_System([i ~ v / r_off + ifelse(v > v_f0, (v - v_f0) / r_on, 0.0)], t, [], []; name = name), oneport)
end

"""IGBT (kernel `Igbt`): the diode characteristic with threshold v_ce0, only while the PWM gate (window
as for `PwmSwitch`) is on. UNTESTED."""
function Igbt(start, period, width, v_ce0, r_on, r_off; name)
    @named oneport = OnePort()
    @unpack v, i = oneport
    extend(_System([i ~ v / r_off + gate_r(t, start, period, width, 1.0, 0.0) * ifelse(v > v_ce0, (v - v_ce0) / r_on, 0.0)],
                   t, [], []; name = name), oneport)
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

end
