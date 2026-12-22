# Git support

Since Jouleon 3.0 your projects and your own part library can live in a **Git workspace**: an
ordinary Git repository on your device that Jouleon keeps in sync with GitHub, GitLab, Gitea,
your own Git server or a folder on a network drive. There is no Jouleon server, the app keeps
working offline, and without a workspace Jouleon works exactly as before. Desktop (Windows,
Linux) and Android; the web demo has no Git.

| What | How |
|------|-----|
| **Sync between devices** | Clone the same workspace on each device. In automatic mode every save is a commit, and Jouleon syncs on start, before a project opens and shortly after a save; manual mode syncs with your own commit message. Since 3.2 Android can also sync in the background about every hour (off by default). Status in the app bar: synced, changes pending, offline, sign-in needed, conflict. |
| **Merge by meaning** | Changes are merged part by part and value by value, not line by line. Only a value changed differently on two devices asks you: mine, theirs, or both as copies. |
| **Released versions** | "Release version" tags a project (`project/<name>/vX.Y.Z`) or the library (`library/vX.Y.Z`) with release notes; old versions open read-only (since 3.2 in the project editor) and compare with the current state value by value, since 3.2 also with the calculated results side by side. On GitHub the app can also create a release with the project file and the PDF report (since 3.2, off by default). |
| **Team library** | A shared library workspace pinned at a tag; its parts appear read-only in the part pickers, with an update hint when the team releases a newer version. |
| **Team work** | Branches, merge, history with readable changes ("f_sw: 200 kHz → 250 kHz"), restore an older state as a new commit, and "Open pull request" on GitHub, GitLab or Gitea (since 3.2 created directly from the app on GitHub). |
| **Sign-in** | Personal access token for any host, or "Sign in with GitHub" with a code (no password typed). Tokens stay in the operating system's key store, never in the workspace. |
| **Assistant and MCP** | The read-only tool `workspace_changes_since_tag` answers "what changed since version 1.0.0?". |

Built in the building block [jouleon-vcs](https://github.com/jouleon/jouleon-vcs) (pure Rust: no
libgit2 and no installed `git` needed); the merge by meaning comes from `jouleon-io` and
`jouleon-library`.

## More

- User guide, [chapter 19 "Sync and versions with Git"](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#19-sync-and-versions-with-git):
  [set up a workspace](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#create-clone-or-connect-a-workspace),
  [sign-in](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#sign-in),
  [conflicts](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#conflicts),
  [versions](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#release-a-version),
  [branches](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#branches),
  [command-line Git](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md#command-line-git)
- File layout of a workspace: [project-format.md, "Git workspaces"](https://github.com/jouleon/jouleon/blob/main/docs/project-format.md#git-workspaces)
- Plan and status: [git-in-the-app.md](https://github.com/jouleon/jouleon/blob/main/docs/roadmap/git-in-the-app.md)
