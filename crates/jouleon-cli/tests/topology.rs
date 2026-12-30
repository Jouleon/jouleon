//! V23-AI-01: the mode-1 topology subcommands print the tool result.

use std::process::Command;

fn run(args: &[&str]) -> (bool, String, String) {
    let o = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .output()
        .unwrap();
    (
        o.status.success(),
        String::from_utf8_lossy(&o.stdout).into_owned(),
        String::from_utf8_lossy(&o.stderr).into_owned(),
    )
}

#[test]
fn boost_json_has_the_closed_form_duty() {
    let (ok, out, err) = run(&[
        "boost",
        "--v-in",
        "12",
        "--v-out",
        "48",
        "--i-out",
        "5",
        "--i-ripple",
        "4",
        "--f-sw",
        "200e3",
        "--json",
    ]);
    assert!(ok, "{err}");
    let v: serde_json::Value = serde_json::from_str(&out).unwrap();
    // Erickson & Maksimovic: D = 1 - V_in/V_out = 0.75 (CCM).
    assert!((v["duty"].as_f64().unwrap() - 0.75).abs() < 1e-12);
    assert!((v["i_l_peak_a"].as_f64().unwrap() - 22.0).abs() < 1e-9);
}

#[test]
fn dab_flyback_full_bridge_push_pull_run() {
    let cases: [&[&str]; 4] = [
        &[
            "dab",
            "--v-in",
            "800",
            "--v-out",
            "400",
            "--n",
            "2",
            "--l-s",
            "6e-5",
            "--phase-shift",
            "-0.5",
            "--f-sw",
            "1e5",
        ],
        &[
            "flyback",
            "--v-in",
            "48",
            "--v-out",
            "12",
            "--i-out",
            "2",
            "--n",
            "2",
            "--l-m",
            "1e-4",
            "--f-sw",
            "1e5",
            "--c-oss",
            "1e-9",
            "--e-on-tc",
            "0.004",
            "--e-rec",
            "1e-5",
        ],
        &[
            "full-bridge",
            "--v-in",
            "400",
            "--v-out",
            "48",
            "--i-out",
            "20",
            "--n",
            "4",
            "--l-lk",
            "5e-6",
            "--i-ripple",
            "4",
            "--f-sw",
            "1e5",
        ],
        &[
            "push-pull",
            "--v-in",
            "48",
            "--v-out",
            "5",
            "--i-out",
            "20",
            "--n",
            "4",
            "--i-ripple",
            "6",
            "--f-sw",
            "2e5",
            "--sync-rectifier",
        ],
    ];
    for a in cases {
        let (ok, out, err) = run(a);
        assert!(ok, "{a:?}: {err}");
        assert!(out.contains("Total switch losses"), "{a:?}: {out}");
    }
}

#[test]
fn invalid_input_fails_with_a_message() {
    let (ok, _, err) = run(&[
        "boost", "--v-in", "48", "--v-out", "12", "--i-out", "5", "--f-sw", "1e5",
    ]);
    assert!(!ok);
    assert!(err.contains("v_out"), "{err}");
}

/// V23-AI-03: the resonant subcommands run both directions; the JSON output is the tool result.
#[test]
fn cllc_and_bidirectional_cll_run_in_both_directions() {
    // Tanks of tests/reference/topology/{cllc-fha,bidirectional-cll-fha}.
    let cllc =
        |dir: &'static str, v_out: &'static str, f_sw: &'static str, method: &'static str| {
            run(&[
                "cllc",
                "--v-in",
                "400",
                "--v-out",
                v_out,
                "--n",
                "1",
                "--l-r1",
                "30e-6",
                "--c-r1",
                "37.5e-9",
                "--l-r2",
                "30e-6",
                "--c-r2",
                "37.5e-9",
                "--l-m",
                "150e-6",
                "--f-sw",
                f_sw,
                "--direction",
                dir,
                "--method",
                method,
                "--r-ds-on",
                "0.05",
                "--json",
            ])
        };
    let (ok, out, err) = cllc("forward", "380", "162e3", "fha");
    assert!(ok, "{err}");
    let v: serde_json::Value = serde_json::from_str(&out).unwrap();
    // Case topology/cllc-fha (oracle: |H(R_ac)| = 0.95): P = 2986.38 W.
    assert!((v["p_out_w"].as_f64().unwrap() - 2986.3785076217).abs() < 1e-2);
    assert_eq!(v["direction"], "forward");
    // The symmetric tank reverse with the voltages swapped transfers the same power backwards.
    let (ok, out, err) = run(&[
        "cllc",
        "--v-in",
        "380",
        "--v-out",
        "400",
        "--n",
        "1",
        "--l-r1",
        "30e-6",
        "--c-r1",
        "37.5e-9",
        "--l-r2",
        "30e-6",
        "--c-r2",
        "37.5e-9",
        "--l-m",
        "150e-6",
        "--f-sw",
        "162e3",
        "--direction",
        "reverse",
        "--method",
        "fha",
        "--r-ds-on",
        "0.05",
        "--json",
    ]);
    assert!(ok, "{err}");
    let r: serde_json::Value = serde_json::from_str(&out).unwrap();
    assert!(
        (r["p_out_w"].as_f64().unwrap() + 2986.3785076217).abs() < 1e-2,
        "{r}"
    );

    let (ok, out, err) = run(&[
        "bidirectional-cll",
        "--v-in",
        "450",
        "--v-out",
        "30",
        "--n",
        "12.5",
        "--c-s",
        "7.5e-9",
        "--l-s",
        "172e-6",
        "--l-p",
        "172e-6",
        "--f-sw",
        "150e3",
        "--r-ds-on",
        "0.05",
    ]);
    assert!(ok, "{err}");
    assert!(out.contains("Total switch losses"), "{out}");
    assert!(out.contains("P_out (W)"), "{out}");
    assert!(out.contains("method: \"exact\""), "{out}");

    // Gain not reachable at f_sw: the core's message passes through, exit code 1.
    let (ok, _, err) = cllc("forward", "400", "400e3", "fha");
    assert!(!ok);
    assert!(err.contains("first-harmonic"), "{err}");
    let (ok, _, err) = cllc("forward", "400", "400e3", "exact");
    assert!(!ok);
    assert!(err.contains("no power"), "{err}");
}

/// `--l-lk` reaches the tool: a larger leakage lowers the switching loss of the push-pull.
#[test]
fn push_pull_takes_the_leakage() {
    let loss = |l_lk: &'static str| {
        let (ok, out, err) = run(&[
            "push-pull",
            "--v-in",
            "24",
            "--v-out",
            "12",
            "--i-out",
            "10",
            "--n",
            "1.5",
            "--i-ripple",
            "2",
            "--f-sw",
            "1e5",
            "--l-lk",
            l_lk,
            "--e-on",
            "6e-5",
            "--e-off",
            "4e-5",
            "--i-ref",
            "50",
            "--v-ref",
            "50",
            "--json",
        ]);
        assert!(ok, "{err}");
        let v: serde_json::Value = serde_json::from_str(&out).unwrap();
        v["switches"]["a"]["switching_w"].as_f64().unwrap()
    };
    assert!(loss("1e-7") < loss("1e-9"));
}

/// The options for the freewheeling device reach the tool: a Schottky diode takes the second energy, and without it
/// a warning says so.
#[test]
fn boost_takes_the_turn_on_energy_of_its_diode() {
    let boost = |more: &[&str]| {
        let mut args = vec![
            "boost",
            "--v-in",
            "400",
            "--v-out",
            "800",
            "--i-out",
            "10",
            "--i-ripple",
            "8",
            "--f-sw",
            "5e4",
            "--e-on",
            "4e-4",
            "--e-off",
            "1e-4",
            "--i-ref",
            "40",
            "--v-ref",
            "800",
            "--diode",
            "--diode-recovery",
            "without-recovery",
            "--e-on-diode",
            "with-recovery",
            "--json",
        ];
        args.extend(more);
        let (ok, out, err) = run(&args);
        assert!(ok, "{err}");
        serde_json::from_str::<serde_json::Value>(&out).unwrap()
    };
    // On at 16 A, off at 24 A: 50 kHz·(E_on·16/40 + 100 µJ·24/40).
    let known = boost(&["--e-on-other", "2e-4"]);
    let w = known["low_side"]["switching_w"].as_f64().unwrap();
    assert!((w - 7.0).abs() < 1e-9, "{w}");
    assert!(!known["warnings"].to_string().contains("too high"));
    let missing = boost(&[]);
    let w = missing["low_side"]["switching_w"].as_f64().unwrap();
    assert!((w - 11.0).abs() < 1e-9, "{w}");
    assert!(missing["warnings"].to_string().contains("too high"));

    // Without a diode in the circuit its kind would be ignored.
    let (ok, _, err) = run(&[
        "boost",
        "--v-in",
        "400",
        "--v-out",
        "800",
        "--i-out",
        "10",
        "--i-ripple",
        "8",
        "--f-sw",
        "5e4",
        "--diode-recovery",
        "without-recovery",
    ]);
    assert!(!ok && err.contains("--diode"), "{err}");

    // The second energy needs to know which one the first is, its coefficient needs the energy.
    let (ok, _, err) = run(&["boost", "--e-on-other", "2e-4"]);
    assert!(!ok && err.contains("--e-on-diode"), "{err}");
    let (ok, _, err) = run(&["boost", "--e-on-other-tc", "1e-3"]);
    assert!(!ok && err.contains("--e-on-other"), "{err}");
}
