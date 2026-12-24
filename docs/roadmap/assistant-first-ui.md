# Plan: the assistant as the main input, with side tabs (v3.3.0 to v3.5.0)

As of 2026-12-23. Request from Lukas (2026-12-22): within version 3 the interface switches to the
assistant as the main input, and pages pop up as side tabs like in Claude Desktop. This document
is the concept and the plan. Lukas accepted it and gave the go on 2026-12-22. U0 to U10 (v3.3.0
to v3.5.0) are built; open are the evaluation with a cloud model (U7) and the field test on desktop
and phone (U10). The local model is measured in [model-eval.md](../assistant/model-eval.md). The contracts of
U0 are in [§11](#11-contracts-u0).

## Summary

- **One conversation on the left, side tabs on the right.** The chat column replaces the
  navigation rail as the way into the app. Every page of today (project, results, schematic,
  plot, 2D field, …) becomes a tab in a side panel.
- **Tabs open by themselves** when the assistant or a command produces something to look at, and
  can always be opened by hand with "+". They never take the keyboard focus from the user.
- **The assistant operates the app.** Today it can only answer; it gets a small set of app
  actions (create a project, change values, calculate, open a view, plot a signal). A change to
  the project appears as a **change card** with old and new values and is one undo step.
- **It works without AI.** The input line also takes commands (`/new buck 48V 12V 20A 200k`,
  `f_sw 400k`) that run at once, without a model. "The assistant is the main input" does not
  become "Jouleon needs an AI".
- **Three milestones:** v3.3.0 side tabs, v3.4.0 assistant operates the app and becomes the
  default, v3.5.0 phone, web demo and completion. Roughly **12–15 agent days**.
- v3.2.0 stays free for the Git follow-ups that are already on `main` (jouleon-app #9,
  jouleon-vcs 3.0.2 with two fixes against data loss on pull). They should ship first, because
  this plan rebuilds the app shell.

## 1. Where we start

Read from `jouleon-app` (`086bd53`) and `jouleon-ai` (`1c968a3`):

| Today | Consequence for the plan |
|---|---|
| `HomeShell` (`app/lib/src/app.dart`) shows one page at a time from a navigation rail; the assistant is a 420 px panel on the right, hidden until an AI backend is configured | The shell is replaced; the pages stay |
| The state of the pages is in Riverpod and survives switching pages | Tabs can be opened and closed without losing work |
| There is **one** open project; every page works on it | One tab per view, not several projects side by side |
| Pages choose their layout from the **window** width (`layout.dart`, used in five feature files) | A page in a 600 px pane of a 1440 px window would pick the desktop layout. This must follow the pane width first (U1) |
| The assistant loop calls `jouleon_ai::tools`, which compute but cannot touch the app. A proposed project appears as "Review proposal …" inside the collapsed tool list | App actions are new; the diff behind the proposal (`projectFileDiff`) is reused for the change card |
| Rust already calls back into Dart during a turn (`assistant_create_platform`, `assistant_create_claude_code`) | The same mechanism carries app actions |
| The chat lives in memory; a change of language or backend clears it. Old messages are never dropped, and a prompt longer than the local context (12 288 tokens) is an error | Saved chats and trimming are needed before the chat can be the main input (U6) |
| The local 7B model took 4.7 to 10.7 minutes per answer on 4 CPU cores ([model-eval.md](../assistant/model-eval.md)) | Simple steps must not need the model: commands and direct editing stay equal ways |
| In the same evaluation the model twice said that a proposal "has been applied" although nothing had changed | What happened is shown by the app itself, never taken from the model's text (§4) |

## 2. Window layout (desktop)

```
┌───────────┬───────────────────────────┬──────────────────────────────────────┐
│ Jouleon   │ Buck 48 V → 12 V          │ ≡ Project ×  ▮ Results ×  +     ⤢  ▯ │
│ + New     ├───────────────────────────┼──────────────────────────────────────┤
│ Open      │        How hot do the     │                                      │
│           │        MOSFETs get?       │  the view itself, fully usable by    │
│ Projects  │ ✓ Project created         │  mouse and keyboard: form, results,  │
│  Buck …   │ ✓ Calculated              │  schematic editor, plot, 2D field …  │
│  B6 …     │ answer                    │                                      │
│           │ [ result card ]           │                                      │
│ Sync      │                           │                                      │
│ Help      │ ┌───────────────────────┐ │                                      │
│ Settings  │ │ Ask or type a command │ │                                      │
└───────────┴─┴───────────────────────┴─┴──────────────────────────────────────┘
```

- **Sidebar** (collapsible): new project, open, recent projects, and at the bottom sync state,
  help, settings, MCP state.
- **Conversation:** the messages of the open project, receipts of what the app did, result cards
  and change cards, and the input line with the active backend ("local", "cloud", "no AI").
- **Side panel:** hidden while no tab is open; then the conversation is centred. The divider can
  be dragged. "Expand" gives the panel the whole window, for schematic and field work.
- **Width classes:** from 1200 px all three columns; 840 to 1200 px the sidebar collapses; below
  840 px one column at a time (§6).

## 3. Side tabs

Like in Claude Desktop, the panel is to the right of the conversation, shows one tab at a time,
has "+" at the end of the tab bar and closes tabs with "×"
([Claude Code Desktop docs](https://code.claude.com/docs/en/desktop)). Jouleon follows the
behaviour, not the look.

| Tab | Today | Opens by itself when |
|---|---|---|
| Project | left half of the project page | a project is created or opened, or a change card is shown |
| Results | right half of the project page | a calculation finishes |
| Schematic | page | an own circuit is created or opened |
| Plot | page | a signal is asked for |
| 2D field | page | a field calculation on the open project finishes |
| Magnetics, Load profile, Optimizer (with sweep), Measurement chain | pages | the matching tool or action has a result for the project |
| Datasheet import | dialog in the settings | a PDF is dropped on the conversation |
| Report | PDF export without preview | a report is asked for (new: preview, saving stays a button) |
| Versions | full-screen page of the Git workspace | a compare is asked for |
| Help, Settings | help window, page | only by hand |

Rules:

1. **One tab per view.** Asking for the schematic again brings the open tab to the front.
2. **Popping up never disturbs.** The keyboard focus stays where it is. While the user is
   editing in a tab, a new tab opens in the background and is marked with a dot.
3. **A tab closed by hand stays closed** for results of the same kind until the user asks for it
   or opens it again; the result card in the conversation always leads to it.
4. **Open tabs are remembered per project** on this device.
5. Tabs can be reordered by dragging; the context menu has Close, Close others, Close to the
   right.
6. Keyboard: Ctrl+W close, Ctrl+Tab next, Ctrl+Shift+A input line (today: the panel), Ctrl+T
   the "+" menu. Shortcuts of a view (Ctrl+S, Ctrl+Z, Ctrl+Enter) act on the active tab.
   In the web demo the browser keeps Ctrl+W, Ctrl+T and Ctrl+Tab for itself.
7. "+" replaces "Settings › Tabs" and "More tools" on the start page: every view is always
   offered, so nothing is hidden any more.

Two views side by side (drag a tab to the edge) are useful for schematic and plot, but are left
for after v3.5.0.

## 4. The assistant operates the app

### App actions

Defined once in `jouleon-ai` like all tools, but executed by the app:

| Action | Does | Needs approval |
|---|---|---|
| `app_open_view` | opens a view, optionally at a field or part | no |
| `app_calculate` | runs the project in its simulation mode | no |
| `app_plot` | shows signals or expressions in the plot | no |
| `app_new_project` | new project from a template with values, or an own circuit from a SPICE netlist (uses the automatic placement of `schematic_to_netlist`) | only if unsaved work would be replaced |
| `app_open_project` | opens an example or a recent project | only if unsaved work would be replaced |
| `app_change_project` | sets values, parts or cooling of the open project | **change card** |
| `app_undo` | takes back the last change by the assistant | no |

- **Change card:** parameter, old value, new value, with "Apply and calculate" and "Discard". A
  switch at the input line changes from "ask" (default) to "apply directly"; each change stays
  one undo step in both cases. A command typed by the user is applied directly.
- **Receipts come from the app.** "✓ Calculated" is written by the app after the action, with the
  same style everywhere. The model's text can explain, but cannot claim an action.
- **One calculation, shown twice.** With an open project `app_calculate` runs the app's own
  calculation; the result goes to the results tab and as tool result to the model, so card, tab
  and answer cannot differ. Every number still comes from the core, and the number guard stays.
- **Never as an action:** overwriting or deleting files, pushing or releasing versions, settings,
  consent, API keys. The assistant can open the matching view; the user presses the button.
  Text from datasheets, project names or team workspaces therefore cannot trigger anything that
  is not visible and undoable.
- **Released versions stay read-only:** `app_change_project` is refused there, like typing is.

### Where the code goes

| Part | Repo | Content |
|---|---|---|
| Applying changes | `jouleon-io` | `edit`: apply a list of (parameter, value) to a project document with the checks of the template registry; returns the new document and the readable diff of `workspace.rs` |
| Actions and commands | `jouleon-ai` | action definitions, `AppHost` trait, command parser (`commands.rs`) that gives the same actions; a headless host for tests, CLI and evaluation; restoring and trimming a conversation |
| Bridge | `jouleon-ffi` in `jouleon-app` | `AppHost` as a Dart callback, as already done for Gemini Nano and Claude Code |
| Shell, tabs, cards | `jouleon-app` | view registry, side panel, conversation, cards, saved chats |

`jouleon-mcp` and `jouleon-python` do not offer the app actions: they have no app to operate.
The project file format does not change.

### Models

- **Cloud** (API key or Claude subscription): all tools plus the app actions.
- **Local 7B and Gemini Nano:** the compact tool set is close to its size limit (26 500 bytes),
  so the actions need short schemas and probably replace tools they make redundant. U7 measures
  this with new evaluation prompts instead of assuming it.
- **1.5B:** passed 0 of 8 prompts in the evaluation. It is not recommended as main input; the app
  says so and offers commands.

## 5. Without AI

- The conversation and its input line are always there, also with the assistant "off" (today the
  assistant button is hidden then).
- Commands work with every backend and without one: `/new`, `/open`, `/calc`, `/show <view>`,
  `/plot <expression>`, `/undo`, `/report`, and `<parameter> <value>` such as `f_sw 400k`. Names
  come from the template registry, with completion while typing, in German and English.
- Other text searches views, parameters, examples and the user guide.
- Everything remains possible by hand in the tabs. Rule for reviews: **every action has three
  ways: say it, type it, click it.**
- The assistant stays **off by default** and the consent dialog for the cloud stays. Its text is
  updated, because the assistant can now change the project after approval.

## 6. Phone and web demo

- **Phone (below 600 px):** the conversation is the start page. Tabs open full screen with the
  tab bar at the top and "Chat" as its first entry; Android "back" returns to the conversation.
  On the phone a tab does not cover the conversation by itself: the result card appears and a
  button shows the number of open tabs. The bottom navigation bar goes away.
- **Web demo:** no AI there. It gets the new shell with commands, project, results and sweep, so
  that the demo shows the real interface.

## 7. Saved conversations

- One conversation per project by default, "New chat" starts another one. Stored as JSON in
  Jouleon's data folder on this device, **not** in the project file and not in the Git
  workspace, because a conversation can contain things that should not reach a team repository.
- Can be deleted one by one or all together in the settings.
- The model gets the project summary and the latest messages that fit its context; older ones
  stay visible to the user. A change of language or backend keeps the visible conversation.

## 8. Steps and milestones

| Step | Content | Done when | Depends on |
|---|---|---|---|
| **v3.3.0 – Side tabs** | | | |
| **U0 – Contracts** ([#376](https://github.com/jouleon/jouleon/issues/376)) | View registry (id, title, icon, builder, minimum width), action names and schemas, test plan | Reviewed by the integrator role; tasks written | go by Lukas, release of the Git follow-ups |
| **U1 – Pages follow the pane** ([#377](https://github.com/jouleon/jouleon/issues/377)) | Layout from the pane width instead of the window width; project page split into project and results; workspace, datasheet import, help and settings usable as views | Every view without overflow at 480, 720 and 1200 px pane width (widget tests), German and English | U0 |
| **U2 – Side panel** ([#378](https://github.com/jouleon/jouleon/issues/378)) | Tab bar, "+" menu, close, reorder, expand, divider, shortcuts, remembered tabs | Rules 1 to 7 of §3 as widget tests; no work lost when a tab closes | U1 |
| **U3 – Conversation on the left** ([#379](https://github.com/jouleon/jouleon/issues/379)) | New shell with sidebar, result cards, tabs pop up from calculations and tool results; classic layout selectable in the settings | The examples can be opened, calculated and shown in both layouts | U2 |
| **v3.4.0 – Assistant as the main input** | | | |
| **U4 – App actions** ([#380](https://github.com/jouleon/jouleon/issues/380)) | `jouleon-io::edit`, actions and `AppHost` in `jouleon-ai`, bridge | Headless test: create, change, calculate and undo give the same project file as the same steps by hand | U0 |
| **U5 – Change cards and commands** ([#381](https://github.com/jouleon/jouleon/issues/381)) | Change card, ask/apply switch, one undo step per change, receipts, command line with completion | Every action works by word, command and click; nothing is changed without a receipt | U3, U4 |
| **U6 – Saved conversations** ([#382](https://github.com/jouleon/jouleon/issues/382)) | Storage, restore, trimming, new chat, delete | Restart keeps the conversation; a chat longer than the local context still gets answers | U3 |
| **U7 – Evaluation and default** ([#383](https://github.com/jouleon/jouleon/issues/383)) | Evaluation prompts for actions (final project file is checked, not the text); new layout becomes the default | Cloud model: at least 9 of 10 action prompts by majority over 3 runs; local 7B measured and documented | U5, U6 |
| **v3.5.0 – Phone, web demo, completion** | | | |
| **U8 – Phone** ([#384](https://github.com/jouleon/jouleon/issues/384)) | Layout of §6, Android back, actions with Gemini Nano | All views reachable and usable on the phone; device test by Lukas | U5 |
| **U9 – Web demo** ([#385](https://github.com/jouleon/jouleon/issues/385)) | New shell with commands | Browser test in Chromium and Firefox green, still no request to third parties | U5 |
| **U10 – Completion** ([#386](https://github.com/jouleon/jouleon/issues/386)) | User guide, wiki, store texts and screenshots; classic layout removed | Field test by Lukas: one real project from the first question to the PDF report | U7, U8, U9 |

| Milestone | Effort (agent days) | Date |
|---|---|---|
| v3.3.0 – Side tabs | 4–5 | 2027-01-29 |
| v3.4.0 – Assistant as the main input | 5–6 | 2027-02-26 |
| v3.5.0 – Phone, web demo, completion | 3–4 | 2027-03-19 |

The dates assume a start after the holidays (2027-01-07) and contain the usual 30 % buffer. The
GitHub issues for U0 to U10 are #376 to #386 in this repository.

## 9. Risks

| Risk | Countermeasure |
|---|---|
| Users without a strong model see a chat that cannot do much | Commands and direct editing are part of v3.4.0, before the new layout becomes the default |
| Local model too slow or unreliable for actions | Measured in U7; change cards catch wrong values; commands bypass the model |
| Small pane: schematic and 2D field need space | Pane-based layouts first (U1), "Expand", minimum width per view |
| Two shells at the same time double the UI tests | Classic layout only from v3.3.0 to v3.4.x, removed in U10 |
| Assistant changes something unnoticed | Change card by default, receipts from the app, undo, no actions on files, Git or settings |
| More tool calls per question with the Claude subscription (1 to 3 s start-up per model turn) | Actions that belong together in one call; result cards appear before the answer text is finished |

## 10. Decisions taken

Recommended and accepted with the plan (Lukas, 2026-12-22); each can still be changed before U0:

1. Conversation left, tabs right, one tab visible at a time.
2. Jouleon stays fully usable without AI, and the assistant stays off by default.
3. Changes by the assistant ask first; "apply directly" is a switch.
4. Conversations stay on the device, outside project file and Git workspace.
5. The classic layout is a fallback until v3.4.x and is then removed.
6. One open project at a time; several projects side by side are not part of this plan.

## 11. Contracts (U0)

### Views

`AppView` in `app/lib/src/shell/app_view.dart` (jouleon-app) is the registry: the names below are
stored on the device and are the ids of `app_open_view`, so they are never renamed. The builder is
`buildAppView`; the widths are what the panel opens with where the window allows it. Every view
works from 480 px on.

| Id | Title (English) | Width in px |
|---|---|---|
| `project` | Project | 420 |
| `results` | Results | 520 |
| `schematic` | Schematic | 720 |
| `plot` | Plot | 640 |
| `field` | Field 2D | 720 |
| `magnetics` | Magnetics | 560 |
| `mission` | Load profile | 560 |
| `optimizer` | Optimizer | 560 |
| `measurement` | Measurement chain | 560 |
| `datasheet` | Datasheet | 640 |
| `versions` | Versions | 480 |
| `report` | Report | 560 |
| `help` | Help | 420 |
| `settings` | Settings | 480 |

A page opens another one through `ViewHost`, which only exists in the assistant layout; without it
the page falls back to a window page or a dialog. `report` joined with U5: the tables of the PDF
report and the button that saves it.

### App actions

Defined in `jouleon-ai` as `ToolSpec`s of their own list `app_specs()`, so that MCP and Python do
not offer them. All objects have `additionalProperties: false`; quantities are SI values.

| Action | Input | Result |
|---|---|---|
| `app_open_view` | `view` (id above) | `{"opened": view}` |
| `app_calculate` | none | the main numbers of the run: total loss in W, efficiency, devices with loss in W and junction temperature in °C, warnings |
| `app_plot` | `signals` (names or expressions, 1 to 8) | the plotted names |
| `app_new_project` | `template` (template id) with optional `values` (list of `{parameter, value}`), or `netlist` (SPICE text); optional `name` | name and inputs of the new project; in the analytic mode also the main numbers |
| `app_open_project` | `example` (example id) or `recent` (number in the list, from 0) | name and inputs of the project, with the main numbers if it calculates at once |
| `app_change_project` | `changes`: list of `{parameter, value}`; parameter keys of the template registry of `jouleon-io` | `applied`, `discarded` by the user or `refused` (read-only version), with the old and new values; after `applied` also the main numbers of the new calculation |
| `app_undo` | none | the values taken back |

Input that does not fit is an error text for the model, like in the other tools. An action that
needs approval (§4) returns after the user has decided.

### Host

```rust
/// Runs app actions; implemented by the bridge (app) and by a headless project (tests, CLI).
pub trait AppHost: Send + Sync {
    /// Runs the validated `action` and returns its result, or an error text for the model.
    fn run(&self, action: AppAction) -> Result<serde_json::Value, String>;

    /// The project that is open now, asked after every action, so that the rest of the turn
    /// sees the changed project.
    fn project(&self) -> Option<serde_json::Value>;
}
```

`AppAction` is an enum with one variant per action, produced from a tool call or from a typed
command, so both ways end in the same place. The bridge takes the host as a Dart callback
`Fn(AppActionDto) -> DartFnFuture<AppActionReplyDto>`, the pattern of
`assistant_create_platform`. The app writes the receipt when the action has run; the model's text
is never the source of a receipt.

An assistant with a host gets the actions in addition to its tools. In the compact set of local
models they replace `buck_losses`, `half_bridge_losses` and `b6_losses`: a small model then has one
way to answer a question about a converter, and the set stays within its size limit.

### Paths and tests

| Step | Paths | Checked by |
|---|---|---|
| U1–U3 | jouleon-app: `app/lib/src/{layout.dart,shell/,features/}`, `app/test/shell/` | widget tests: views at three pane widths in two languages, one test per tab rule, all examples in both layouts |
| U4 | jouleon-io: `src/edit.rs`; jouleon-ai: `src/app_actions.rs`, `src/commands.rs`; jouleon-app: `jouleon-ffi/src/{app_actions,assistant}.rs` | headless: the same steps by action and by hand give the same project file |
| U5, U6 | jouleon-app: `app/lib/src/shell/`, `app/lib/src/features/assistant/`; jouleon-ai: `src/commands.rs`, conversation restore and trimming | widget tests: every action by word, command and click; restart keeps the conversation |
| U7 | umbrella: `docs/assistant/model-eval.md` and the evaluation prompts | evaluation runs; the final project file is compared |
| U8–U10 | jouleon-app: `app/lib/src/{shell,web}/`, `docs/user/`; umbrella: `docs/wiki/` | widget and browser tests; field test by Lukas |

### Differences from the concept in v3.3.0

- Tool results of the assistant do not open the matching page: the pages show their own input, not
  the tool's, so the tab would not show the answer. A proposed project brings the project tab in
  the background. Since v3.4.0 the app actions open the matching tab.
- Phones keep the classic layout until U8.

### Differences from the concept in v3.4.0

- Dropping a PDF on the conversation is left out: Flutter needs a plugin for it, a new dependency
  for one shortcut. "Datasheet" in the tab menu opens the import.
- Text that is no command does not search views, parameters and the guide while the assistant is
  off. The line says so and names `/help`; completion lists views, examples and parameters.
- The tab "Report" shows the tables of the report, not the pages of the PDF, which would need a PDF
  viewer.
- Turns that a local model answered are not sent to the cloud when a conversation goes on with
  another backend, neither the question nor the answer.

### Differences from the concept in v3.5.0

- Gemini Nano reads about 4 000 tokens at once, less than the full tool list needs. Below 10 000
  tokens the assistant gets the app actions and a few calculation tools only
  (`Assistant::fit_context` in jouleon-ai).
- A phone in landscape stays with one column: it is wide enough for two, but too low.
- The web demo has the tabs project, results, report and help (since v3.7.0 also schematic and
  plot). Commands for other pages answer that
  they are in the desktop app. Conversations are not saved there, and the browser keeps Ctrl+T,
  Ctrl+W, Ctrl+Tab and Ctrl+N for itself.
- With the classic layout the choice of pages ("Settings" → "Tabs") and "More tools" on the start
  page are gone: "+" lists every page.
