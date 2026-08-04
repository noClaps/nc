use std::io::{self, Write, stdin};

use tree_sitter_highlight::{HighlightConfiguration, Highlighter, HtmlRenderer};

fn main() {
    let code = io::read_to_string(stdin()).unwrap();
    println!("{}", highlight(code));
}

const CAPTURES: [&str; 28] = [
    "attribute",
    "boolean",
    "comment",
    "constant",
    "constructor",
    "emphasis",
    "emphasis.strong",
    "enum",
    "function",
    "keyword",
    "label",
    "link_text",
    "link_uri",
    "number",
    "operator",
    "preproc",
    "property",
    "punctuation",
    "punctuation.bracket",
    "punctuation.delimiter",
    "punctuation.list_marker",
    "string",
    "string.escape",
    "tag",
    "text.literal",
    "title",
    "type",
    "variable",
];

fn highlight(code: String) -> String {
    let mut config = HighlightConfiguration::new(
        tree_sitter_nc::LANGUAGE.into(),
        "nc",
        tree_sitter_nc::HIGHLIGHTS_QUERY,
        "",
        "",
    )
    .unwrap();
    config.configure(&CAPTURES);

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

    let mut html_renderer = HtmlRenderer::new();
    html_renderer
        .render(highlights, code.as_bytes(), &|h, attr| {
            _ = write!(attr, "class=\"ts-{}\"", CAPTURES[h.0].replace('.', "-"));
        })
        .unwrap();
    html_renderer.lines().collect::<String>().trim().to_string()
}
