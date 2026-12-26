#!/usr/bin/env bash
# Install the command-line simulators for the cross-simulator comparison on Ubuntu 24.04
# (GitHub runner ubuntu-24.04 or a developer machine). Needs sudo and internet access.
#
#   benchmarks/xsim/setup-linux.sh            ngspice + OpenModelica (apt) + Julia (juliaup) + MTK
#   benchmarks/xsim/setup-linux.sh --conda P  ngspice (apt), OpenModelica and Julia from conda-forge
#                                             into prefix P, MSL 4.0.0 from GitHub (for networks
#                                             where build.openmodelica.org / julialang.org are blocked)
#
# Both also build GeckoCIRCUITS (GPL-3.0, Java) from its GitHub source into ~/.xsim-gecko. It stays an
# external program: nothing of it is linked into Jouleon or stored in this repository.
#
# Afterwards build the kernel CLI: cargo build --release -p jouleon-cli
set -euo pipefail
cd "$(dirname "$0")"

conda_prefix=""
if [[ "${1:-}" == "--conda" ]]; then
  conda_prefix="${2:?--conda needs a prefix}"
fi

echo "==> ngspice and NumPy (apt)"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ngspice python3-numpy curl gnupg lsb-release unzip

if [[ -z "$conda_prefix" ]]; then
  echo "==> OpenModelica (official apt repository) with the MSL 4.0.0"
  curl -fsSL https://build.openmodelica.org/apt/openmodelica.asc \
    | sudo gpg --dearmor --yes -o /usr/share/keyrings/openmodelica-keyring.gpg
  echo "deb [arch=amd64 signed-by=/usr/share/keyrings/openmodelica-keyring.gpg] https://build.openmodelica.org/apt $(lsb_release -cs) stable" \
    | sudo tee /etc/apt/sources.list.d/openmodelica.list >/dev/null
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends omc
  # The MSL package (omlib-modelica-4.0.0) is not published for every Ubuntu release; fall back
  # to the MSL 4.0.0 release zip from GitHub and point the adapter at it (XSIM_MSL_DIR).
  if ! sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends omlib-modelica-4.0.0; then
    msl_dir="$HOME/.xsim-msl"
    tmp="$(mktemp -d)"
    curl -fsSL -o "$tmp/msl.zip" https://github.com/modelica/ModelicaStandardLibrary/releases/download/v4.0.0/ModelicaStandardLibrary_v4.0.0.zip
    mkdir -p "$msl_dir"
    unzip -q -o "$tmp/msl.zip" -d "$msl_dir"
    rm -rf "$tmp"
    echo "    MSL 4.0.0 from GitHub in $msl_dir: export XSIM_MSL_DIR=$msl_dir"
    if [[ -n "${GITHUB_ENV:-}" ]]; then
      echo "XSIM_MSL_DIR=$msl_dir" >> "$GITHUB_ENV"
    fi
  fi

  echo "==> Julia (juliaup, release channel)"
  if ! command -v julia >/dev/null; then
    curl -fsSL https://install.julialang.org | sh -s -- --yes --default-channel release
    export PATH="$HOME/.juliaup/bin:$PATH"
  fi
  julia_bin="julia"
else
  echo "==> OpenModelica and Julia from conda-forge into $conda_prefix"
  mm="$conda_prefix/.micromamba"
  mkdir -p "$mm"
  curl -fsSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.9.0-0.tar.bz2 | tar -xj -C "$mm" bin/micromamba
  MAMBA_ROOT_PREFIX="$mm/root" "$mm/bin/micromamba" create -y -q -p "$conda_prefix/env" -c conda-forge openmodelica-omc julia
  echo "==> Modelica Standard Library 4.0.0 (GitHub release)"
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/msl.zip" https://github.com/modelica/ModelicaStandardLibrary/releases/download/v4.0.0/ModelicaStandardLibrary_v4.0.0.zip
  mkdir -p "$conda_prefix/msl"
  unzip -q -o "$tmp/msl.zip" -d "$conda_prefix/msl"
  rm -rf "$tmp"
  julia_bin="$conda_prefix/env/bin/julia"
  echo "export PATH=$conda_prefix/env/bin:\$PATH XSIM_MSL_DIR=$conda_prefix/msl JULIA_PKG_SERVER=" > "$conda_prefix/env.sh"
  echo "    source $conda_prefix/env.sh before running benchmarks/xsim/run.py"
  # Without the Julia package server, Pkg clones the registry and packages from GitHub.
  export JULIA_PKG_SERVER=""
fi

echo "==> ModelingToolkit + OrdinaryDiffEq (Julia project benchmarks/xsim/julia)"
# Best effort: if the Julia packages do not resolve or precompile, say so and go on; the julia-mtk
# cases then fail in the report instead of failing the whole setup.
"$julia_bin" --project=julia -e 'using Pkg; Pkg.instantiate(); Pkg.precompile(); using ModelingToolkit, OrdinaryDiffEq' \
  || echo "WARNING: ModelingToolkit setup failed, julia-mtk cases will report errors"

echo "==> GeckoCIRCUITS (source from GitHub, Maven build)"
# Best effort like Julia: without the jar the benchmark leaves geckocircuits out, everything else runs.
gecko_commit="bb07d4160432836f55be0a99f21926795aa1efb9"  # main of 2026-02-23
gecko_dir="$HOME/.xsim-gecko"
setup_gecko() {
  local pkgs=() src
  # Java 21, the version the adapter was tested with: of the GitHub runner (whose default is 17), else
  # from apt. Not the headless package, the program opens its (hidden) window on the Xvfb display.
  gecko_java="${JAVA_HOME_21_X64:-/usr/lib/jvm/java-21-openjdk-$(dpkg --print-architecture)}"
  [[ -n "${JAVA_HOME_21_X64:-}" ]] || pkgs+=(openjdk-21-jdk)
  command -v mvn >/dev/null || pkgs+=(maven)
  command -v Xvfb >/dev/null || pkgs+=(xvfb)
  if [[ ${#pkgs[@]} -gt 0 ]]; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "${pkgs[@]}" || return 1
  fi
  src="$(mktemp -d)" || return 1
  git init -q "$src" \
    && timeout 300 git -C "$src" fetch -q --depth 1 https://github.com/geckocircuits/GeckoCIRCUITS "$gecko_commit" \
    && git -C "$src" checkout -q FETCH_HEAD \
    && JAVA_HOME="$gecko_java" timeout 1200 mvn -q -B -f "$src/pom.xml" -DskipTests package assembly:single \
    && mkdir -p "$gecko_dir" \
    && cp "$src/target/gecko-1.0-jar-with-dependencies.jar" "$gecko_dir/gecko.jar" \
    && echo "$gecko_commit" > "$gecko_dir/commit" || { rm -rf "$src"; return 1; }
  rm -rf "$src"
  # Smoke test: one small case through the adapter, so that a jar that does not run here is not used.
  XSIM_GECKO_JAR="$gecko_dir/gecko.jar" XSIM_JAVA_HOME="$gecko_java" timeout 300 python3 - <<'PY'
import sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from xsim import cases, compare, references
from xsim.tools import Options, geckocircuits
case = cases.load(Path("cases/rc-step.json"))[0]
with tempfile.TemporaryDirectory() as d:
    r = geckocircuits.run(case, Path(d), Options(repeat=1))
error = compare.max_rel_error(r.samples["v_c"], references.analytic(case)["v_c"])
print(f"    geckocircuits {r.version}: rc-step error {error:.1e}")
sys.exit(0 if error < case.tolerance else 1)
PY
}
if setup_gecko; then
  if [[ -n "${GITHUB_ENV:-}" ]]; then
    { echo "XSIM_GECKO_JAR=$gecko_dir/gecko.jar"; echo "XSIM_JAVA_HOME=$gecko_java"; } >> "$GITHUB_ENV"
  fi
  if [[ -n "$conda_prefix" ]]; then
    echo "export XSIM_GECKO_JAR=$gecko_dir/gecko.jar XSIM_JAVA_HOME=$gecko_java" >> "$conda_prefix/env.sh"
  else
    echo "    export XSIM_GECKO_JAR=$gecko_dir/gecko.jar XSIM_JAVA_HOME=$gecko_java before running benchmarks/xsim/run.py"
  fi
else
  echo "WARNING: GeckoCIRCUITS setup failed, geckocircuits is left out of the benchmark"
fi

echo "==> done"
ngspice -v | head -2 || true
