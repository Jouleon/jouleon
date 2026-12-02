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
            "flyback", "--v-in", "48", "--v-out", "12", "--i-out", "2", "--n", "2", "--l-m",
            "1e-4", "--f-sw", "1e5",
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
