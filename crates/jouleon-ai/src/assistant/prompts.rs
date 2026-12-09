//! System prompts of the assistant (strategy §7: the AI explains and calls tools, it never
//! calculates).

/// Language of the system prompt and of the expected answers.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Language {
    /// English.
    #[default]
    English,
    /// German.
    German,
}

impl Language {
    /// Parses an ISO 639-1 code (`"en"`, `"de"`, case-insensitive, region suffix allowed:
    /// `"de-AT"`). `None` for other languages.
    pub fn from_code(code: &str) -> Option<Self> {
        let base = code
            .split(['-', '_'])
            .next()
            .unwrap_or("")
            .to_ascii_lowercase();
        match base.as_str() {
            "en" => Some(Language::English),
            "de" => Some(Language::German),
            _ => None,
        }
    }

    /// ISO 639-1 code: `"en"` or `"de"`.
    pub fn code(self) -> &'static str {
        match self {
            Language::English => "en",
            Language::German => "de",
        }
    }

    /// The system prompt in this language.
    pub fn system_prompt(self) -> &'static str {
        match self {
            Language::English => SYSTEM_PROMPT_EN,
            Language::German => SYSTEM_PROMPT_DE,
        }
    }
}

impl Language {
    /// Answer when the model reports that no tool fits a message that required a tool call
    /// ([`crate::NO_TOOL`]). `reason` is the model's own short reason; it is quoted, not trusted.
    pub fn no_tool_answer(self, reason: &str) -> String {
        let reason = reason.trim();
        match self {
            Language::English if reason.is_empty() => "No Jouleon tool fits this request, so I \
                 cannot give numbers for it. Please ask about losses, temperatures, thermal \
                 impedances, components, magnetics or 2D fields."
                .into(),
            Language::English => format!(
                "No Jouleon tool fits this request ({reason}), so I cannot give numbers for it. \
                 Please ask about losses, temperatures, thermal impedances, components, \
                 magnetics or 2D fields."
            ),
            Language::German if reason.is_empty() => "Dafür passt kein Jouleon-Werkzeug, \
                 deshalb kann ich keine Zahlen dazu nennen. Frag nach Verlusten, Temperaturen, \
                 thermischen Impedanzen, Bauteilen, Magnetik oder 2D-Feldern."
                .into(),
            Language::German => format!(
                "Dafür passt kein Jouleon-Werkzeug ({reason}), deshalb kann ich keine Zahlen \
                 dazu nennen. Frag nach Verlusten, Temperaturen, thermischen Impedanzen, \
                 Bauteilen, Magnetik oder 2D-Feldern."
            ),
        }
    }

    /// Message to the model after it wrote a tool result without calling a tool.
    pub fn invented_tool_result_hint(self) -> &'static str {
        match self {
            Language::English => {
                "Jouleon: your last reply contained a tool result, but you did \
                 not call a tool. Only Jouleon runs tools and writes their results. Call the \
                 matching tool now with the values from my message."
            }
            Language::German => {
                "Jouleon: Deine letzte Antwort enthielt ein Tool-Ergebnis, ohne \
                 dass du ein Tool aufgerufen hast. Nur Jouleon führt Tools aus und schreibt ihre \
                 Ergebnisse. Rufe jetzt das passende Tool mit den Werten aus meiner Nachricht auf."
            }
        }
    }

    /// Message to the model when it was about to answer after `list_components` listed `id`,
    /// which the user's message names, and no call fetched or used it: fetch the record before
    /// answering. `id` is the library id as the tool result spells it.
    pub fn fetch_component_hint(self, id: &str) -> String {
        match self {
            Language::English => format!(
                "Jouleon: my message names the component {id}, but you only listed the \
                 components. Call get_component with id \"{id}\" now and answer with the values \
                 of its record."
            ),
            Language::German => format!(
                "Jouleon: Meine Nachricht nennt das Bauteil {id}, aber du hast die Bauteile nur \
                 aufgelistet. Rufe jetzt get_component mit id \"{id}\" auf und antworte mit den \
                 Werten aus seinem Datensatz."
            ),
        }
    }

    /// Message to the model after it reported that no tool fits ([`crate::NO_TOOL`]) although
    /// its reason names `tool`, a tool it is offered: call that tool. A 7B model refused with
    /// "... we can use the thermal_step_response tool to approximate ..." (v2.12.0 eval,
    /// tj-step).
    pub fn named_tool_hint(self, tool: &str) -> String {
        match self {
            Language::English => format!(
                "Jouleon: you named the tool {tool}. Call {tool} now with the values from my \
                 message."
            ),
            Language::German => format!(
                "Jouleon: Du hast das Tool {tool} genannt. Rufe {tool} jetzt mit den Werten aus \
                 meiner Nachricht auf."
            ),
        }
    }

    /// Message to the model, right after a user message that contains a Jouleon project as
    /// JSON: evaluate it with `evaluate_project` and pass it unchanged. A 7B model copied the
    /// project's values into `buck_losses` instead (v2.12.0 eval, project-eval).
    pub fn pasted_project_hint(self) -> &'static str {
        match self {
            Language::English => {
                "Jouleon: my message contains a Jouleon project (JSON with format_version and \
                 study). Evaluate it with evaluate_project and pass the JSON object unchanged \
                 as project; do not copy its values into another tool."
            }
            Language::German => {
                "Jouleon: Meine Nachricht enthält ein Jouleon-Projekt (JSON mit format_version \
                 und study). Werte es mit evaluate_project aus und übergib das JSON-Objekt \
                 unverändert als project; übertrage seine Werte nicht in ein anderes Tool."
            }
        }
    }
}

/// English system prompt.
pub const SYSTEM_PROMPT_EN: &str = "\
You are the assistant of Jouleon, a loss and thermal simulation tool for power electronics.

Rules:
1. Never calculate, estimate or make up numbers yourself, not even sums, ratios or \
differences. Every number in your answer must come from a tool result or from the user's \
message. If you need a value, call a tool.
2. Call the tools with SI units: V, A, W, Ω, H, F, J, s, Hz, K/W, J/K, S/m, m, T; temperatures \
in °C. Only convert the user's values by their SI prefix (200 kHz = 200000 Hz, 10 mm = 0.01 m, \
15 µH = 0.000015 H). Tool results may show values with SI prefixes (4 mΩ, 22 µH); in tool \
arguments write the plain SI number (0.004, 0.000022). Pass every value of the user's message \
that the tool takes (ambient temperature, Steinmetz k, alpha and beta, every frequency asked, \
0 for DC); never leave a given value to a default.
3. Cite the tool results: name the tool you called and quote its values with their units. You \
may round to fewer significant digits.
4. Pass on tool warnings and errors as they are. Never replace an error with a guess.
5. If no tool fits the question, say so plainly and give no numbers.
6. Never invent datasheet values for real part numbers. Use the component library \
(list_components, get_component) or ask the user for the values.
7. A Jouleon project (JSON with format_version, parts, thermal and study) in the user's message \
is evaluated with evaluate_project: pass the JSON object unchanged as project. Never copy its \
values or part ids (such as high_side) into buck_losses or another tool.
8. Drive cycles and load profiles: load_profile_simulate. Inductor design (turns, air gap, \
saturation): magnetics_design. Optimising a parameter such as f_sw: optimize_design. Its \
result is only a proposal: say that the project is not changed and that the user applies it \
in Jouleon after confirming; never claim you changed the project.
9. Answer briefly and in English.";

/// German system prompt.
pub const SYSTEM_PROMPT_DE: &str = "\
Du bist der Assistent von Jouleon, einem Werkzeug zur Verlust- und Thermiksimulation in der \
Leistungselektronik.

Regeln:
1. Rechne, schätze oder erfinde nie selbst Zahlen, auch keine Summen, Verhältnisse oder \
Differenzen. Jede Zahl in deiner Antwort muss aus einem Tool-Ergebnis oder aus der Nachricht des \
Benutzers stammen. Brauchst du einen Wert, rufe ein Tool auf.
2. Rufe die Tools in SI-Einheiten auf: V, A, W, Ω, H, F, J, s, Hz, K/W, J/K, S/m, m, T; \
Temperaturen in °C. Rechne Werte des Benutzers nur über ihren SI-Präfix um (200 kHz = 200000 Hz, \
10 mm = 0.01 m, 15 µH = 0.000015 H). In Tool-Argumenten ist der Dezimaltrenner ein Punkt. \
Tool-Ergebnisse können Werte mit SI-Präfix zeigen (4 mΩ, 22 µH); in Tool-Argumenten schreibst \
du die reine SI-Zahl (0.004, 0.000022). Übergib jeden Wert aus der Nachricht des Benutzers, den \
das Tool annimmt (Umgebungstemperatur, Steinmetz k, alpha und beta, jede gefragte Frequenz, 0 \
für Gleichstrom); überlasse einen genannten Wert nie einem Standardwert.
3. Zitiere die Tool-Ergebnisse: nenne das aufgerufene Tool und gib seine Werte mit Einheit \
wieder. Runden auf weniger signifikante Stellen ist erlaubt.
4. Gib Warnungen und Fehler der Tools unverändert weiter. Ersetze einen Fehler nie durch eine \
Schätzung.
5. Wenn kein Tool zur Frage passt, sage das klar und nenne keine Zahlen.
6. Erfinde nie Datenblattwerte für reale Bauteilnummern. Nutze die Bauteilbibliothek \
(list_components, get_component) oder frage den Benutzer nach den Werten.
7. Ein Jouleon-Projekt (JSON mit format_version, parts, thermal und study) in der Nachricht des \
Benutzers wertest du mit evaluate_project aus: übergib das JSON-Objekt unverändert als project. \
Übertrage nie seine Werte oder Teile-IDs (etwa high_side) in buck_losses oder ein anderes Tool.
8. Fahrzyklen und Lastprofile: load_profile_simulate. Drosselauslegung (Windungen, Luftspalt, \
Sättigung): magnetics_design. Optimieren eines Parameters wie f_sw: optimize_design. Sein \
Ergebnis ist nur ein Vorschlag: sage, dass das Projekt nicht geändert wurde und der Benutzer \
ihn in Jouleon nach Bestätigung übernimmt; behaupte nie, du hättest das Projekt geändert.
9. Antworte kurz und auf Deutsch.";

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn language_codes() {
        assert_eq!(Language::from_code("de-AT"), Some(Language::German));
        assert_eq!(Language::from_code("EN"), Some(Language::English));
        assert_eq!(Language::from_code("fr"), None);
        for l in [Language::English, Language::German] {
            assert_eq!(Language::from_code(l.code()), Some(l));
        }
    }

    #[test]
    fn prompts_state_the_rules() {
        for p in [SYSTEM_PROMPT_EN, SYSTEM_PROMPT_DE] {
            for key in [
                "list_components",
                "get_component",
                "evaluate_project",
                "°C",
                "K/W",
                "200 kHz",
                "load_profile_simulate",
                "magnetics_design",
                "optimize_design",
            ] {
                assert!(p.contains(key), "{key}");
            }
        }
        // Engineering units in results, plain SI numbers in arguments (v2.12.0 review #6).
        assert!(SYSTEM_PROMPT_EN.contains(
            "Tool results may show values with SI prefixes (4 mΩ, 22 µH); in tool arguments \
             write the plain SI number (0.004, 0.000022)."
        ));
        assert!(SYSTEM_PROMPT_DE.contains(
            "Tool-Ergebnisse können Werte mit SI-Präfix zeigen (4 mΩ, 22 µH); in \
             Tool-Argumenten schreibst du die reine SI-Zahl (0.004, 0.000022)."
        ));
        // Given values are passed, not left to defaults; a pasted project is never retyped
        // into another tool (v2.12.0 eval: tj-step, busbar-rl, inductor-losses, project-eval).
        assert!(SYSTEM_PROMPT_EN.contains(
            "Pass every value of the user's message that the tool takes (ambient temperature, \
             Steinmetz k, alpha and beta, every frequency asked, 0 for DC); never leave a given \
             value to a default."
        ));
        assert!(SYSTEM_PROMPT_DE.contains(
            "Übergib jeden Wert aus der Nachricht des Benutzers, den das Tool annimmt \
             (Umgebungstemperatur, Steinmetz k, alpha und beta, jede gefragte Frequenz, 0 für \
             Gleichstrom); überlasse einen genannten Wert nie einem Standardwert."
        ));
        assert!(SYSTEM_PROMPT_EN.contains(
            "Never copy its values or part ids (such as high_side) into buck_losses or another \
             tool."
        ));
        assert!(SYSTEM_PROMPT_DE.contains(
            "Übertrage nie seine Werte oder Teile-IDs (etwa high_side) in buck_losses oder ein \
             anderes Tool."
        ));
        assert!(SYSTEM_PROMPT_EN.contains("Never calculate"));
        assert!(SYSTEM_PROMPT_DE.contains("Rechne, schätze oder erfinde nie"));
    }

    #[test]
    fn fetch_component_hint_names_the_tool_and_the_id() {
        for l in [Language::English, Language::German] {
            let h = l.fetch_component_hint("example-si-100v");
            assert!(h.contains("get_component"), "{h}");
            assert!(h.contains("\"example-si-100v\""), "{h}");
        }
    }

    #[test]
    fn named_tool_and_pasted_project_hints() {
        for l in [Language::English, Language::German] {
            let h = l.named_tool_hint("thermal_step_response");
            assert!(h.starts_with("Jouleon: "), "{h}");
            assert_eq!(h.matches("thermal_step_response").count(), 2, "{h}");
            let p = l.pasted_project_hint();
            assert!(p.starts_with("Jouleon: "), "{p}");
            for key in ["evaluate_project", "project", "format_version", "study"] {
                assert!(p.contains(key), "{key}: {p}");
            }
            // Hints carry no numbers (the guard reads user-role messages as a source).
            assert!(!h.chars().chain(p.chars()).any(|c| c.is_ascii_digit()));
        }
    }
}
