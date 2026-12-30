"""Unit tests of the xsim translators, references and case files (no simulator is run).

    python3 -m unittest discover -s benchmarks/xsim/tests

The expected values are written out by hand (closed forms, turn counts of a netlist) and never come
from a simulator.
"""

from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import work_precision  # noqa: E402
from xsim import baseline  # noqa: E402
from xsim import cases as case_mod  # noqa: E402
from xsim import compare, references, report, report_html  # noqa: E402
from xsim.tools import Options, ToolResult, geckocircuits, jouleon_spice, julia_mtk, ngspice, openmodelica  # noqa: E402

CASES = HERE / "cases"


def load(name: str):
    return case_mod.load(CASES / f"{name}.json")[0]


class WorkPrecision(unittest.TestCase):
    def test_fastest_run_within_the_target(self):
        P = work_precision.Point
        points = [P("a", 5e-3, 0.010), P("b", 9e-4, 0.030), P("c", 2e-4, 0.025), P("d", 1e-6, 0.200)]
        self.assertEqual(work_precision.fastest(points, 1e-2).setting, "a")
        # The tighter run c is the faster of the two that reach 1e-3.
        self.assertEqual(work_precision.fastest(points, 1e-3).setting, "c")
        self.assertEqual(work_precision.fastest(points, 1e-4).setting, "d")
        self.assertIsNone(work_precision.fastest(points, 1e-7))

    def test_error_is_the_worst_probe_and_no_common_point_is_no_result(self):
        case = load("rc-step")
        names = [p["name"] for p in case.probes]
        ref = {n: np.array([0.0, 2.0, 4.0]) for n in names}
        samples = {n: np.array([0.0, 2.0, 4.0]) for n in names}
        samples[names[-1]] = np.array([0.0, 2.1, 4.0])
        self.assertAlmostEqual(work_precision.error(case, samples, ref), 0.1 / 4.0)
        samples[names[0]] = np.full(3, np.nan)
        self.assertEqual(work_precision.error(case, samples, ref), math.inf)

    def test_settings_per_tool(self):
        s = work_precision.settings("jouleon", [1e-3, 1e-4])
        self.assertEqual([x[0] for x in s], ["rel_tol 1e-03", "rel_tol 1e-04",
                                             "rel_tol 1e-03, 10 dt_max", "rel_tol 1e-04, 10 dt_max"])
        for _, factor, options in work_precision.settings("geckocircuits", [1e-3]):
            self.assertEqual((factor, list(options)), (1, ["step_divisor"]))

    def test_fixed_step_of_geckocircuits_hits_the_gate_edges(self):
        # sync-buck: the switch turns off after 0.25 * 5 us = 12.5 * dt_max, so k has to be even.
        case = load("sync-buck")
        for k, usable in ((1, 2), (2, 2), (5, 6), (10, 10)):
            self.assertEqual(geckocircuits.time_step(case, k), case.dt_max / usable)
        self.assertEqual(geckocircuits.time_step(case), case.dt_max / 10)

    def test_table_names_missed_targets(self):
        row = {"id": "x", "description": "d", "deviation": {"ngspice": 2e-5},
               "points": {"jouleon": [work_precision.Point("rel_tol 1e-03", 5e-4, 0.0123)]}}
        md = work_precision.markdown([], [row], [1e-3, 1e-5])
        self.assertIn("| jouleon | 12.30 ms (rel_tol 1e-03, error 5.0e-04) | not reached |", md)
        self.assertIn("ngspice 2.0e-05", md)


class GateWindow(unittest.TestCase):
    def test_plain_gate(self):
        s, w, t = case_mod.gate_window({"f_sw": 2e5, "duty": 0.25})
        self.assertAlmostEqual(s, 0.0)
        self.assertAlmostEqual(w, 1.25e-6, places=15)
        self.assertAlmostEqual(t, 5e-6, places=15)

    def test_complementary_without_dead_time(self):
        s, w, _ = case_mod.gate_window({"f_sw": 2e5, "duty": 0.25, "complementary": True})
        self.assertAlmostEqual(s, 1.25e-6, places=15)
        self.assertAlmostEqual(w, 3.75e-6, places=15)

    def test_phase_and_dead_time(self):
        # T = 50 us, D = 0.75, phase 0.1, t_dead 2 us: high side on [5 + 2, 5 + 37.5) us,
        # low side on [5 + 37.5 + 2, 5 + 50) us = [44.5, 55) us, which wraps around t = T.
        g = {"f_sw": 2e4, "duty": 0.75, "phase": 0.1, "t_dead": 2e-6}
        s, w, t = case_mod.gate_window(g)
        self.assertAlmostEqual(s * 1e6, 7.0, places=9)
        self.assertAlmostEqual(w * 1e6, 35.5, places=9)
        s, w, t = case_mod.gate_window({**g, "complementary": True})
        self.assertAlmostEqual(s * 1e6, 44.5, places=9)
        self.assertAlmostEqual(w * 1e6, 10.5, places=9)
        self.assertGreater(s + w, t)  # wraps
        edges = case_mod.gate_edges({**g, "complementary": True}, 1.2e-4)
        self.assertEqual([round(x * 1e6, 6) for x in edges], [5.0, 44.5, 55.0, 94.5, 105.0])

    def test_edges_cover_phase_before_first_period(self):
        # T = 50 us, phase 0.3, D = 0.8: on in [15, 55) us + k T. The period before t = 0 started
        # at -35 us, so the gate is still on at t = 0 and turns off at 5 us.
        edges = case_mod.gate_edges({"f_sw": 2e4, "duty": 0.8, "phase": 0.3}, 1e-4)
        self.assertEqual([round(x * 1e6, 6) for x in edges], [5.0, 15.0, 55.0, 65.0])


class Translators(unittest.TestCase):
    def test_ngspice_diode_igbt_and_wrapped_gate(self):
        deck = ngspice.deck(load("igbt-half-bridge"), Options(), "x.dat")
        # IGBT = gated B source with threshold, diode = B source; leg A S2 gate wraps (inverse pulse).
        self.assertIn("B_S1A in swA I = v(in,swA)/1000000.0 + (v(g_S1A) > 0.5 && v(in,swA) > 1.0 ?", deck)
        self.assertIn("B_D2A 0 swA I = v(0,swA)/1000000.0 + (v(0,swA) > 0.8 ?", deck)
        # S1A on [7, 42.5) us; S2A on [44.5, 55) us wraps -> inverse pulse, off in [5, 44.5) us.
        g1 = [x for x in deck.splitlines() if x.startswith("VG_S1A")][0].split()
        self.assertEqual(g1[3][:6], "PULSE(")
        self.assertAlmostEqual(float(g1[5]), 7e-6, places=15)
        g2 = [x for x in deck.splitlines() if x.startswith("VG_S2A")][0].split()
        self.assertEqual((g2[3], g2[4]), ("PULSE(1", "0"))
        self.assertAlmostEqual(float(g2[5]), 5e-6, places=15)
        self.assertAlmostEqual(float(g2[8]), 39.5e-6 - 1e-10, places=14)

    def test_ngspice_transformer_coupling(self):
        deck = ngspice.deck(load("transformer-4w"), Options(), "x.dat")
        # n = (1, 2, 0.5, 0.25), L_m = 200 uH: L_kk = L_m n^2 + L_sigma; M_12 = 2 L_m = 400 uH.
        self.assertIn("R_T1B s2 xr_T1B 0.2", deck)  # winding resistance in series, dot at s2
        self.assertIn("L_T1B xr_T1B 0 0.000808", deck)
        k12 = 4e-4 / math.sqrt((2e-4 + 2e-6) * (8e-4 + 8e-6))
        line = [x for x in deck.splitlines() if x.startswith("K_T1_T1B")][0]
        self.assertAlmostEqual(float(line.split()[-1]), k12, places=12)
        self.assertEqual(len([x for x in deck.splitlines() if x.startswith("K_")]), 6)  # 4 windings: 6 pairs

    def test_openmodelica_diode_igbt_transformer(self):
        m = openmodelica.model(load("igbt-half-bridge"))
        self.assertIn("IdealDiode D_D1A(Ron=0.02, Goff=1e-06, Vknee=0.8)", m)
        self.assertIn("IdealDiode I_S1A(Ron=0.03, Goff=2e-06, Vknee=1.0)", m)
        self.assertIn("IdealOpeningSwitch S_S2A", m)  # wrapped window: opens on the off-window pulse
        self.assertIn("IdealClosingSwitch S_S1A", m)
        t = openmodelica.model(load("transformer-4w"))
        # packed upper triangle of L: row 1 = (L11, M12, M13, M14) = (202 uH, 400 uH, 100 uH, 50 uH)
        self.assertIn("M_Transformer T_T1(N=4, L={0.000202, 0.0004, 0.0001, 5e-05, 0.000808,", t)

    def test_julia_scripts_name_the_new_components(self):
        js = julia_mtk.script(load("igbt-half-bridge"), Options(), "x.csv")
        self.assertIn("Igbt(", js)
        self.assertIn("Diode(0.8, 0.02, 1000000.0)", js)
        js = julia_mtk.script(load("flyback"), Options(), "x.csv")
        self.assertIn("c_T1.vm ~ 5e-05 * D(c_T1S.il)", js)  # M = n L_m = 0.5 * 100 uH

    def test_jouleon_spice_netlist(self):
        net = jouleon_spice.netlist(load("flyback"))
        self.assertIn("L_T1.lk1 in xl_T1_1 1e-07", net)
        self.assertIn("L_T1.m1 xl_T1_1 d 0.0001", net)
        self.assertIn("NT=20.0", net)
        self.assertIn("K_T1 L_T1.m1 L_T1.m2 1", net)
        # coupled inductor of winding 2 is (10/20)^2 L_m = 25 uH
        self.assertIn(f"L_T1.m2 xl_T1_2 sec {25e-6!r}", net)
        self.assertTrue(jouleon_spice.handles(load("flyback")))
        self.assertFalse(jouleon_spice.handles(load("diode-buck")))


class GeckoCircuits(unittest.TestCase):
    """Circuit files for GeckoCIRCUITS; the expected values are worked out by hand from the case files."""

    @staticmethod
    def blocks(case, dt, tag):
        """{component name: {keyword: rest of the line}} of the <Element...> blocks of one kind."""
        out, cur = {}, None
        for line in geckocircuits.circuit(case, dt, 10).splitlines():
            if line == f"<{tag}>":
                cur = {}
            elif line == f"<\\{tag}>":
                out[cur["idStringDialog"]] = cur
                cur = None
            elif cur is not None:
                key, _, rest = line.partition(" ")
                cur[key] = rest
        return out

    @staticmethod
    def numbers(block):
        return [float(x) for x in block["parameter[]"].split()]

    def test_time_step(self):
        # dt_max / 10 for every case: each gate edge is a multiple of it.
        for name, dt in (("rc-step", 1e-6), ("sync-buck", 1e-8), ("diode-buck", 1e-8),
                         ("igbt-half-bridge", 5e-8), ("flyback", 2e-8), ("transformer-4w", 5e-8)):
            self.assertAlmostEqual(geckocircuits.time_step(load(name)) / dt, 1.0, places=9, msg=name)
        # T = 1 us, D = 0.35, dt_max = 0.2 us: the edge at 0.35 us misses the grids of 0.2/10 us
        # (17.5 steps) and 0.2/11 us (T is 55 steps, the edge 19.25); 0.2/12 us gives 21 and 60 steps.
        case = copy.deepcopy(load("diode-buck"))
        case.dt_max = 2e-7
        for e in case.elements():
            if "gate" in e:
                e["gate"] = {"f_sw": 1e6, "duty": 0.35}
        self.assertAlmostEqual(geckocircuits.time_step(case) * 1e6, 0.2 / 12, places=12)

    def test_step_grid_out_of_reach_is_refused(self):
        case = copy.deepcopy(load("diode-buck"))
        for e in case.elements():
            if "gate" in e:
                e["gate"] = {"f_sw": 1e5, "duty": 1.0 / math.pi}
        with self.assertRaises(ValueError):
            geckocircuits.time_step(case)

    def test_components(self):
        case = load("igbt-half-bridge")
        lk = self.blocks(case, 5e-8, "ElementLK")
        self.assertEqual(len(lk), 14)
        # parameters: present resistance (off at the start), forward voltage, r_on, r_off
        self.assertEqual((lk["S1A"]["typ"], self.numbers(lk["S1A"])[:4]), ("10", [1e6, 1.0, 0.03, 1e6]))
        self.assertEqual((lk["D2A"]["typ"], self.numbers(lk["D2A"])[:4]), ("6", [1e6, 0.8, 0.02, 1e6]))
        self.assertEqual((lk["D2A"]["labelAnfangsKnoten[]"], lk["D2A"]["labelEndKnoten[]"]), ("/n_0", "/n_swA"))
        self.assertTrue(lk["S1A"]["parameterString[]"].startswith("/GATE_S1A/"))

    def test_gate_signal_equals_the_gate_window(self):
        # The program evaluates A sin(2 pi f t - phase) > constant at the label t = n dt and uses the
        # result for the step from t to t + dt. Leg A (T = 50 us): S1A on [7, 42.5) us, S2A on
        # [44.5, 55) us, so on at t = 0 until 5 us and from 44.5 us on.
        case, dt = load("igbt-half-bridge"), 5e-8
        control = self.blocks(case, dt, "ElementCONTROL")

        def on(name, n):
            _, a, f, offset, phase = self.numbers(control[f"SIN_{name}"])[:5]
            level = self.numbers(control[f"CONST_{name}"])[0]
            return a * math.sin(2.0 * math.pi * f * n * dt - math.radians(phase)) + offset > level

        for n in range(3000):  # three periods
            t = n % 1000  # steps of 0.05 us in the period
            self.assertEqual(on("S1A", n), 140 <= t < 850, n)
            self.assertEqual(on("S2A", n), t < 100 or t >= 890, n)

    def test_transformer_coupling(self):
        lk = self.blocks(load("transformer-4w"), 5e-8, "ElementLK")
        # As in the ngspice deck: L_22 = 200 uH * 2^2 + 8 uH, M_12 = 200 uH * 2.
        self.assertAlmostEqual(self.numbers(lk["T1B"])[0], 8.08e-4, places=15)
        self.assertEqual(self.numbers(lk["R_T1B"])[0], 0.2)
        k12 = 4e-4 / math.sqrt((2e-4 + 2e-6) * (8e-4 + 8e-6))
        self.assertAlmostEqual(self.numbers(lk["K_T1_T1B"])[0], k12, places=12)
        self.assertTrue(lk["K_T1_T1B"]["parameterString[]"].startswith("/T1/T1B/"))
        self.assertEqual(len([x for x in lk if x.startswith("K_")]), 6)

    def test_sine_source_is_advanced_by_one_step(self):
        # The first step (0 to dt) is computed under the label 0, so without gates the source has to
        # give its value at t + dt: A sin(2 pi f t - phase) with
        # phase = -(90 + 360 f dt) degrees; the case starts its 20 kHz sine at pi/2.
        case = load("transformer-4w")
        src = [e for e in case.elements() if e["kind"] == "voltage_source"][0]
        par = self.numbers(self.blocks(case, 5e-8, "ElementLK")[src["name"]])
        self.assertEqual(par[0], 402.0)
        self.assertEqual(par[2], 2e4)
        self.assertAlmostEqual(par[4], -(90.0 + 360.0 * 2e4 * 5e-8), places=9)

    def test_unsupported_input_is_refused(self):
        case = copy.deepcopy(load("rc-step"))
        for e in case.elements():
            if e["kind"] == "voltage_source":
                e["waveform"] = {"kind": "step", "t": 1e-3}
        with self.assertRaisesRegex(ValueError, "waveform step"):
            geckocircuits.circuit(case, 1e-6, 10)
        case = copy.deepcopy(load("sync-buck"))
        for e in case.elements():
            if e["kind"] == "capacitor":
                e["v0"] = 5.0
        with self.assertRaisesRegex(ValueError, "initial values"):
            geckocircuits.circuit(case, 1e-8, 10)
        case = copy.deepcopy(load("diode-buck"))
        for e in case.elements():
            if e["kind"] == "diode":
                e["r_off"] = 1e4
        with self.assertRaisesRegex(ValueError, "r_off"):
            geckocircuits.circuit(case, 1e-8, 10)
        case = copy.deepcopy(load("sync-buck"))
        for e in case.elements():
            if e["kind"] == "voltage_source":
                e["waveform"] = {"kind": "sine", "amplitude": 48.0, "f": 50.0}
        with self.assertRaisesRegex(ValueError, "sine source"):
            geckocircuits.circuit(case, 1e-8, 10)
        ladder = [c for c in case_mod.load(CASES / "rc-ladder.json") if c.id == "rc-ladder-1000"][0]
        with self.assertRaisesRegex(ValueError, "2001 elements"):
            geckocircuits.circuit(ladder, 1e-7, 10)

    def test_offset_of_a_sine_current_source(self):
        # The program computes -(A sin) + offset for a current source and A sin + offset for a voltage.
        w = {"kind": "sine", "amplitude": 2.0, "f": 50.0, "offset": 3.0}
        for typ, sign in ((4, 1.0), (5, -1.0)):
            block = geckocircuits._source(typ, "S", "a", "b", w, None, 0.0)
            par = [ln for ln in block if ln.startswith("parameter[]")][0].split()[1:]
            self.assertEqual((float(par[3]), float(par[20])), (sign * 3.0, 2.0))

    def test_time_axis(self):
        # Without gates the values under the label 0 belong to the end of the first step.
        self.assertEqual(geckocircuits.time_axis([0.0, 0.5, 1.0], False, 0.5).tolist(), [0.5, 1.0, 1.5])
        self.assertEqual(geckocircuits.time_axis([0.0, 0.5, 1.0], True, 0.5).tolist(), [0.0, 0.5, 1.0])

    def test_gated_circuit_must_be_idle_without_its_switches(self):
        # Leakage of the switches that are off, some 1e-4 A of 25 A.
        geckocircuits.check_idle(np.array([3e-4, 0.0]), np.array([[3e-4, 0.0], [25.0, 12.0]]))
        with self.assertRaises(RuntimeError):  # boost inductor: V dt/L = 48 V * 10 ns / 22 uH = 0.022 A
            geckocircuits.check_idle(np.array([0.022, 0.0]), np.array([[0.022, 0.0], [25.0, 12.0]]))


@unittest.skipUnless(geckocircuits.available(), "GeckoCIRCUITS is not installed")
class GeckoCircuitsRun(unittest.TestCase):
    """Runs of the program against closed forms: an offset of one step in the time axis shows up."""

    @staticmethod
    def run_case(case):
        with tempfile.TemporaryDirectory() as d:
            return geckocircuits.run(case, Path(d), Options(repeat=1))

    def test_time_axis_without_gates(self):
        # omega0 = 1e5 rad/s and dt = 10 ns: one step of offset would be an error of about 1e-3.
        case = load("rlc-ringdown")
        r = self.run_case(case)
        self.assertLess(compare.max_rel_error(r.samples["v_c"], references.analytic(case)["v_c"]), 1e-5)

    def test_time_axis_with_gates(self):
        # End of the first on-time of the buck, t = D T = 1.25 us: L di/dt = 48 V - R_on i - v_out.
        # i = 48 * 1.25 / 22 = 2.7273 A without the drops; R_on i takes 0.5 * R_on t/L * i = 0.0008 A
        # and v_out (a quadratic rise, i t/(2 C) = 0.017 V at the end, a third on average) 0.0003 A.
        # The turn-on inside the trapezoidal rule delays the edge by half a step (5 ns, 0.0109 A), so the
        # expected value is 2.7153 A; an offset of one step (10 ns) would move it by 0.0218 A.
        case = copy.deepcopy(load("sync-buck"))
        case.grid = np.array([1.25e-6])
        case.t_stop = 1e-5
        r = self.run_case(case)
        self.assertAlmostEqual(r.samples["i_l"][0], 2.7153, delta=0.002)


class Consensus(unittest.TestCase):
    def test_fixed_step_tool_is_not_part_of_the_reference(self):
        results = {n: ToolResult(n, samples={"v": [y]}) for n, y in
                   (("jouleon", 1.0), ("ngspice", 1.002), ("geckocircuits", 1.5))}
        self.assertEqual(compare.consensus(results, "v", exclude="jouleon").tolist(), [1.002])
        self.assertAlmostEqual(compare.consensus(results, "v", exclude="geckocircuits")[0], 1.001, places=12)
        self.assertIsNone(compare.consensus({"geckocircuits": results["geckocircuits"]}, "v", exclude="jouleon"))


class RcLadderReference(unittest.TestCase):
    def test_matches_matrix_exponential(self):
        # Independent path: exp(A t) by the (non-symmetric) eigen solver for a 12-section ladder.
        n, r, c = 12, 10.0, 1e-6
        a = -(2.0 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1))
        a[-1, -1] = -1.0
        a /= r * c
        lam, vec = np.linalg.eig(a)
        t = np.linspace(0.0, 2e-4, 9)
        ref = references.rc_ladder(t, n, 1.0, r, c)
        b = np.zeros(n)
        b[0] = 1.0 / (r * c)
        vinf = np.ones(n)
        for k in (1, 5, 10):
            y = [vinf[k - 1] + (vec @ np.diag(np.exp(lam * tt)) @ np.linalg.solve(vec, -vinf))[k - 1].real for tt in t]
            np.testing.assert_allclose(ref[f"v_{k}"], y, atol=1e-12)

    def test_long_ladder_truncation_is_exact(self):
        t = np.linspace(0.0, 1e-3, 21)
        a = references.rc_ladder(t, 1000, 1.0, 10.0, 1e-6)  # truncated at 240 sections
        b = references.rc_ladder(t, 1000, 1.0, 10.0, 1e-6, depth_sigma=1e9)  # all 1000 sections
        for k in a:
            np.testing.assert_allclose(a[k], b[k], atol=1e-12)

    def test_limits(self):
        t = np.array([0.0, 1e-9, 5e-2])
        y = references.rc_ladder(t, 10, 1.0, 10.0, 1e-6)
        self.assertAlmostEqual(y["v_5"][0], 0.0, places=12)
        self.assertAlmostEqual(y["v_10"][2], 1.0, places=12)  # fully charged after 5000 RC
        # first-order small-time expansion: C1 charges through R only, v_1 ~ t / (R C) for t << RC
        self.assertAlmostEqual(y["v_1"][1] / (1e-9 / 1e-5), 1.0, places=3)


class CaseFiles(unittest.TestCase):
    def test_all_cases_load(self):
        ids = {c.id for c in case_mod.load_all(CASES, include_heavy=True)}
        for want in ("diode-buck", "igbt-half-bridge", "flyback", "transformer-4w", "rc-ladder-10000", "sync-buck"):
            self.assertIn(want, ids)

    def test_heavy_case_only_when_named(self):
        default = {c.id for c in case_mod.load_all(CASES)}
        self.assertNotIn("rc-ladder-10000", default)
        self.assertIn("rc-ladder-1000", default)
        self.assertNotIn("rc-ladder-10000", {c.id for c in case_mod.load_all(CASES, ["rc-ladder"])})
        self.assertIn("rc-ladder-10000", {c.id for c in case_mod.load_all(CASES, ["rc-ladder-10000"])})
        self.assertIn("rc-ladder-10000", {c.id for c in case_mod.load_all(CASES, include_heavy=True)})

    def test_ladder_10000_size(self):
        c = [x for x in case_mod.load_all(CASES, ["rc-ladder-10000"])][0]
        self.assertEqual(c.size, 20001)
        self.assertTrue(c.heavy)

    def test_every_new_case_has_a_check_with_derivation(self):
        for name in ("diode-buck", "igbt-half-bridge", "flyback", "transformer-4w"):
            c = load(name)
            self.assertTrue(c.checks, name)
            for chk in c.checks:
                self.assertGreater(len(chk["source"]), 80)
                self.assertGreater(chk["tol_abs"], 0.0)

    def test_closed_forms_in_the_case_files(self):
        # diode buck: V_out = (D V_in - (1-D) V_F0) / (1 + (D R_sw + (1-D) R_d)/R)
        d, vin, vf, rs, rd, r = 0.25, 48.0, 0.5, 0.01, 0.01, 0.6
        vo = (d * vin - (1 - d) * vf) / (1 + (d * rs + (1 - d) * rd) / r)
        self.assertAlmostEqual(load("diode-buck").checks[0]["expected"], vo, places=9)
        # IGBT leg A: D_eff = (D T - t_dead)/T
        deff = (0.75 * 50e-6 - 2e-6) / 50e-6
        i = (deff * (24 - 1.0) - (1 - deff) * (24 + 0.8)) / (2.0 + deff * 0.03 + (1 - deff) * 0.02)
        self.assertAlmostEqual(load("igbt-half-bridge").checks[0]["expected"], i, places=3)
        # flyback
        n, dd = 0.5, 0.4
        vo = (dd * 48 - (1 - dd) * 0.5 / n) / ((1 - dd) / n + dd * 0.02 * n / (4 * (1 - dd)) + 0.02 / (n * 4))
        self.assertAlmostEqual(load("flyback").checks[0]["expected"], vo, places=3)

    def test_transformer_phasors(self):
        c = load("transformer-4w")
        tr, wd = c.transformers()[0]
        ws = [tr] + wd
        n = np.array([w["turns"] / tr["turns"] for w in ws])
        lk = np.array([w["l_leak"] for w in ws])
        lmat = tr["l_m"] * np.outer(n, n) + np.diag(lk)
        load_r = np.array([0.0] + [c.element(x)["r"] for x in ("R2", "R3", "R4")])
        z = np.diag(np.array([w["r"] for w in ws]) + load_r) + 1j * 2 * np.pi * 2e4 * lmat
        cur = np.linalg.solve(z, np.array([20.0, 0, 0, 0], dtype=complex))
        want = [abs(load_r[k] * cur[k]) for k in (1, 2, 3)] + [abs(cur[0])]
        got = [chk["expected"] for chk in c.checks]
        np.testing.assert_allclose(got, want, atol=6e-5)

    def test_validation_rejects_ideal_diode_and_unknown_winding(self):
        raw = json.loads((CASES / "diode-buck.json").read_text())
        bad = copy.deepcopy(raw)
        bad["circuit"]["elements"][2]["r_on"] = 0.0
        p = Path("/tmp/xsim-test-bad.json")
        p.write_text(json.dumps(bad))
        with self.assertRaises(ValueError):
            case_mod.load(p)
        raw = json.loads((CASES / "flyback.json").read_text())
        raw["circuit"]["elements"][2]["transformer"] = "nope"
        p.write_text(json.dumps(raw))
        with self.assertRaises(ValueError):
            case_mod.load(p)


def _row(cid, t, error=None):
    return {"id": cid, "tools": {"jouleon": {"error": error, "timings": {} if t is None else {"total_wall_s": t}}}}


class BaselineTests(unittest.TestCase):
    """Synthetic results stand in for a slowed-down kernel: no simulator, no delay injected into product code."""

    base = {"cases": [_row("a", 1.0), _row("b", 0.005), _row("c", 2.0), _row("d", 0.5), _row("e", 1.0)]}

    def status(self, rows, **kw):
        return {e["id"]: e["status"] for e in baseline.compare(self.base, rows, **kw)}

    def test_slowdown_is_detected(self):
        st = self.status([_row("a", 1.6)])
        self.assertEqual(st["a"], "regression")
        self.assertEqual(len(baseline.failures(baseline.compare(self.base, [_row("a", 1.6)]), 1.5)), 1)

    def test_within_factor_is_ok(self):
        self.assertEqual(self.status([_row("a", 1.4)])["a"], "ok")
        self.assertEqual(self.status([_row("a", 1.4)], factor=1.3)["a"], "regression")

    def test_improvement_is_reported_not_failed(self):
        ents = baseline.compare(self.base, [_row("c", 0.5)])
        self.assertEqual(ents[0]["status"], "improvement")
        self.assertEqual(baseline.failures(ents, 1.5), [])

    def test_short_runs_are_noise(self):
        # 5 ms -> 15 ms is 3x but both are below the 20 ms floor
        self.assertEqual(self.status([_row("b", 0.015)])["b"], "noise")
        # 5 ms -> 100 ms is a real slowdown
        self.assertEqual(self.status([_row("b", 0.100)])["b"], "regression")

    def test_absolute_slack(self):
        base = {"cases": [_row("x", 0.021)]}
        # 21 ms -> 40 ms: 1.9x and 19 ms more, above the 10 ms slack -> regression; with 50 ms slack -> ok
        self.assertEqual(baseline.compare(base, [_row("x", 0.040)])[0]["status"], "regression")
        self.assertEqual(baseline.compare(base, [_row("x", 0.040)], min_delta_s=0.05)[0]["status"], "ok")

    def test_missing_and_failed_cases_are_skipped(self):
        st = self.status([_row("new", 1.0), _row("d", None, error="boom"), _row("e", None)])
        self.assertEqual(st, {"new": "skipped", "d": "skipped", "e": "skipped"})

    def test_table_names_the_regression(self):
        ents = baseline.compare(self.base, [_row("a", 3.0)])
        self.assertIn("REGRESSION", baseline.table(ents, 1.5))
        self.assertIn("3.00x", baseline.table(ents, 1.5))


if __name__ == "__main__":
    unittest.main()


class RunTimeReportTests(unittest.TestCase):
    """Both run times per tool reach the Markdown report, with the description of what they cover."""

    def fastest_row(self, **tools):
        """One case with tolerance 1e-3; each tool = (solver time in s, error) or an error text."""
        return {"tolerance": 1e-3, "tools": {
            t: {"error": v, "errors": {}, "timings": {}} if isinstance(v, str) else
               {"error": None, "errors": {"v": v[1]}, "timings": {"solve_s": v[0], "total_wall_s": 2 * v[0]}}
            for t, v in tools.items()}}

    def test_fastest_tool_of_a_case(self):
        tools = ["jouleon", "ngspice", "openmodelica"]
        row = self.fastest_row(jouleon=(0.010, 1e-5), ngspice=(0.030, 1e-5), openmodelica=(0.020, 1e-5))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["jouleon"])
        self.assertEqual(report.fastest(row, tools, "total_wall_s"), ["jouleon"])
        # Another tool can win; the mark does not depend on the order or on the name.
        row = self.fastest_row(jouleon=(0.030, 1e-5), ngspice=(0.010, 1e-5), openmodelica=(0.020, 1e-5))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["ngspice"])

    def test_fastest_needs_a_valid_result_and_a_rival(self):
        tools = ["jouleon", "ngspice", "openmodelica"]
        # Too inaccurate and failed tools do not count.
        row = self.fastest_row(jouleon=(0.001, 1e-2), ngspice=(0.030, 1e-5), openmodelica=(0.020, 1e-5))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["openmodelica"])
        row = self.fastest_row(jouleon=(0.010, 1e-5), ngspice="failed")
        self.assertEqual(report.fastest(row, tools, "solve_s"), [])
        # Without a reference (NaN) the time still counts.
        row = self.fastest_row(jouleon=(0.010, math.nan), ngspice=(0.030, math.nan))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["jouleon"])

    def test_fastest_within_the_resolution_of_ngspice(self):
        tools = ["jouleon", "ngspice"]
        # ngspice prints 0 ms for anything below half a millisecond.
        row = self.fastest_row(jouleon=(0.0004, 1e-5), ngspice=(0.0, 1e-5))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["jouleon", "ngspice"])
        row = self.fastest_row(jouleon=(0.0004, 1e-5), ngspice=(0.001, 1e-5))
        self.assertEqual(report.fastest(row, tools, "solve_s"), ["jouleon"])

    def test_solver_and_total_time_tables(self):
        rows = [{"id": "rc", "size": 3, "description": "RC", "reference": "analytic", "tolerance": 1e-3,
                 "probes": [], "checks": [], "checkpoints": [], "tools": {
            "jouleon": {"error": None, "timings": {"total_wall_s": 0.003, "solve_s": 0.0004}},
            "openmodelica": {"error": None, "timings": {"total_wall_s": 2.5, "build_s": 2.4, "run_wall_s": 0.1,
                                                         "solve_s": 0.02}},
        }}]
        md = report.markdown({"cpu": "x", "cores": 1, "os": "y", "versions": {}, "rel_tol": 1e-6,
                              "abs_tol": 1e-9, "repeat": 3}, rows, ["jouleon", "openmodelica"])
        solver = md[md.index("### Solver time"):md.index("### Total time")]
        total = md[md.index("### Total time"):]
        self.assertIn("| rc | 3 | ★ **400 µs** | 20.0 ms |", solver)
        self.assertIn("| rc | 3 | ★ **3.0 ms** | 2.50 s (build 2.40 s + run 100.0 ms) |", total)
        # The interactive report carries the same marks.
        page = report_html.build({"cpu": "x", "cores": 1, "versions": {}, "rel_tol": 1e-6, "abs_tol": 1e-9, "repeat": 3},
                                 rows, ["jouleon", "openmodelica"], {"rc": {"t": [0.0], "probes": {}}})
        self.assertIn('"fastest": {"total": ["jouleon"], "solver": ["jouleon"]}', page)
        self.assertIn(report.TIME_SCOPE["jouleon"][1], md)
        self.assertIn(report.TIME_SCOPE["openmodelica"][0], md)
        # Tools with a just-in-time compiler show the first solve next to the warm one.
        self.assertEqual(report.solver_cell("geckocircuits", {"solve_s": 0.02, "first_solve_s": 0.1}),
                         "20.0 ms (first 100.0 ms)")
        # A tool that reports no solver time shows a dash, not its total time.
        self.assertEqual(report.solver_cell("jouleon", {"total_wall_s": 0.1}), "–")
