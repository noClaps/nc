use napi_derive::napi;
use tree_sitter_highlight::{HighlightConfiguration, HighlightEvent, Highlighter};

#[napi]
pub struct Token {
    pub line: i64,
    pub column_start: i64,
    pub column_end: i64,
    pub class: String,
}

#[napi]
pub fn highlight(code: String, captures: Vec<String>) -> Vec<Token> {
    let mut config = HighlightConfiguration::new(
        tree_sitter_nc::LANGUAGE.into(),
        "nc",
        tree_sitter_nc::HIGHLIGHTS_QUERY,
        "",
        "",
    )
    .unwrap();
    config.configure(&captures);

    let mut line_starts = vec![0];
    for (idx, b) in code.bytes().enumerate() {
        if b == b'\n' {
            line_starts.push(idx + 1);
        }
    }

    let mut highlighter = Highlighter::new();
    let highlights = highlighter
        .highlight(&config, code.as_bytes(), None, |_| None)
        .unwrap();

    let mut tokens = Vec::new();
    let mut class_stack = Vec::new();
    for hl in highlights {
        match hl.unwrap() {
            HighlightEvent::HighlightStart(h) => class_stack.push(captures[h.0].clone()),
            HighlightEvent::Source { start, end } => {
                let start_line_idx = line_starts
                    .binary_search(&start)
                    .unwrap_or_else(|next| next - 1);
                let end_line_idx = line_starts
                    .binary_search(&end)
                    .unwrap_or_else(|next| next - 1);

                for line in start_line_idx..=end_line_idx {
                    let line_start = line_starts[line];
                    let start_col = if line == start_line_idx {
                        start - line_start
                    } else {
                        0
                    };
                    let end_col = if line == end_line_idx {
                        end - line_start
                    } else {
                        code.lines().nth(line).unwrap().len()
                    };

                    if start_col < end_col {
                        tokens.push(Token {
                            line: line as i64,
                            column_start: start_col as i64,
                            column_end: end_col as i64,
                            class: class_stack.last().cloned().unwrap_or_default(),
                        });
                    }
                }
            }
            HighlightEvent::HighlightEnd => {
                class_stack.pop();
            }
        }
    }

    tokens
}
