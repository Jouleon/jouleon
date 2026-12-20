//! `jouleon diff` and `jouleon merge` (Git support G2, #353): readable changes between two
//! versions of a project, library record or workspace manifest file, and the three-way merge by
//! meaning, usable as Git merge driver:
//!
//! ```text
//! git config merge.jouleon.name "Jouleon merge by meaning"
//! git config merge.jouleon.driver "jouleon merge %O %A %B --path %P"
//! ```
//!
//! together with the `.gitattributes` a Jouleon workspace has (`*.jouleon merge=jouleon`, ...).
//! Both only compare and choose values (`jouleon_io::workspace`); nothing is calculated.

use jouleon_io::workspace::{self as ws, FileMerge, WorkspaceFileKind};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

/// Arguments of `jouleon diff`.
#[derive(clap::Args)]
pub struct DiffArgs {
    /// The older file.
    pub old: PathBuf,
    /// The newer file.
    pub new: PathBuf,
}

/// Arguments of `jouleon merge`.
#[derive(clap::Args)]
pub struct MergeArgs {
    /// Common ancestor (Git: %O). An empty file means both sides added the file.
    pub base: PathBuf,
    /// Local version (Git: %A); receives the result.
    pub ours: PathBuf,
    /// Incoming version (Git: %B).
    pub theirs: PathBuf,
    /// Path of the file in the workspace (Git: %P), to tell project, library and manifest files
    /// apart; without it the kind is taken from the content.
    #[arg(long)]
    pub path: Option<String>,
    /// Write the result to this file instead of OURS.
    #[arg(long, short)]
    pub output: Option<PathBuf>,
}

fn read(p: &Path) -> Result<String, String> {
    std::fs::read_to_string(p).map_err(|e| format!("{}: {e}", p.display()))
}

fn kind_of(path: Option<&str>, file: &Path, content: &str) -> WorkspaceFileKind {
    let by_path = ws::file_kind(path.unwrap_or(&file.to_string_lossy()));
    if by_path == WorkspaceFileKind::Other {
        ws::content_kind(content)
    } else {
        by_path
    }
}

/// `jouleon diff OLD NEW`: one line per change, exit 0 (also when there are no changes).
pub fn diff(args: &DiffArgs) -> Result<ExitCode, String> {
    let old = read(&args.old)?;
    let new = read(&args.new)?;
    let kind = kind_of(None, &args.new, &new);
    let changes = ws::diff_files(kind, &old, &new).map_err(|e| e.to_string())?;
    if changes.is_empty() {
        println!("no changes");
    }
    for c in changes {
        println!("{c}");
    }
    Ok(ExitCode::SUCCESS)
}

/// `jouleon merge BASE OURS THEIRS`: writes the merged file to OURS (or `--output`), exit 0;
/// on conflicts OURS stays unchanged, the conflicts go to stderr and the exit code is 1 (Git
/// then marks the file as conflicted).
pub fn merge(args: &MergeArgs) -> Result<ExitCode, String> {
    let base = read(&args.base)?;
    let ours = read(&args.ours)?;
    let theirs = read(&args.theirs)?;
    let kind = kind_of(args.path.as_deref(), &args.ours, &ours);
    if kind == WorkspaceFileKind::Other {
        eprintln!(
            "jouleon merge: not a Jouleon project, library or workspace file; merge it by hand"
        );
        return Ok(ExitCode::from(1));
    }
    let base = (!base.trim().is_empty()).then_some(base.as_str());
    let out = args.output.as_ref().unwrap_or(&args.ours);
    match ws::merge_file(kind, base, &ours, &theirs, &BTreeMap::new()).map_err(|e| e.to_string())? {
        FileMerge::Clean(text) => {
            std::fs::write(out, text).map_err(|e| format!("{}: {e}", out.display()))?;
            Ok(ExitCode::SUCCESS)
        }
        FileMerge::Conflicts(cs) => {
            eprintln!(
                "jouleon merge: {} value(s) changed differently on both sides:",
                cs.len()
            );
            for c in cs {
                let show = |v: &Option<String>| v.clone().unwrap_or_else(|| "(removed)".into());
                eprintln!(
                    "  {}: mine {}, theirs {}",
                    c.path,
                    show(&c.ours),
                    show(&c.theirs)
                );
            }
            Ok(ExitCode::from(1))
        }
        FileMerge::Invalid(why) => {
            eprintln!("jouleon merge: the combined changes do not form a valid file: {why}");
            Ok(ExitCode::from(1))
        }
    }
}
