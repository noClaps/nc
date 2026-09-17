use std::{env, fs, io::Write};

use tree_sitter_highlight::{HighlightConfiguration, Highlighter, HtmlRenderer};

fn main() {
    let file = env::args().nth(1).unwrap();
    let html = fs::read_to_string(&file)
        .unwrap()
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&#34;", "\"")
        .replace("&#39;", "'")
        .replace("&#43;", "&");
    let mut out = html.clone();
    for (idx, _) in html.match_indices("<code data-language=nc>") {
        let idx = idx + "<code data-language=nc>".len();
        let end_idx = idx + html[idx..].find("</code>").unwrap();
        let code = &html[idx..end_idx];
        out = out.replace(
            &format!("<code data-language=nc>{code}</code>"),
            &format!("<code data-language=nc>{}</code>", highlight(code)),
        );
    }
    fs::write(&file, &out).unwrap();
}

const CAPTURES: [&str; 29] = [
    "attribute",
    "boolean",
    "character",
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

fn highlight(code: &str) -> String {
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
