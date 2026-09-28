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

const CAPTURES: [(&str, &str); 29] = [
    ("attribute", "color: light-dark(#63b268, #83d288);"),
    ("boolean", "color: #ff732e;"),
    ("character", "color: #ff732e;"),
    ("comment", "color: #666;"),
    ("constant", "color: light-dark(#6997ef, #99c7ff);"),
    ("constructor", "color: light-dark(#e88845, #ff9f5b);"),
    ("emphasis", "font-style: italic;"),
    ("emphasis.strong", "font-weight: bold;"),
    ("enum", "color: light-dark(#e88845, #ff9f5b);"),
    ("function", "color: light-dark(#9f69df, #bf89ff);"),
    ("keyword", "color: light-dark(#ef5b58, #ff6b68);"),
    ("label", "color: light-dark(#6997ef, #99c7ff);"),
    ("link_text", "color: #ff732e;"),
    ("link_uri", "color: #3984f2;"),
    ("number", "color: #ff732e;"),
    ("operator", "color: light-dark(#444, #aaa);"),
    ("preproc", "color: light-dark(#ef5b58, #ff6b68);"),
    ("property", "color: light-dark(#63b268, #83d288);"),
    ("punctuation", "color: #666;"),
    ("punctuation.bracket", "color: #666;"),
    ("punctuation.delimiter", "color: #666;"),
    ("punctuation.list_marker", "color: #666;"),
    ("string", "color: light-dark(#e88845, #ff9f5b);"),
    ("string.escape", "color: light-dark(#444, #aaa);"),
    ("tag", "color: light-dark(#ef5b58, #ff6b68);"),
    ("text.literal", "color: light-dark(#e88845, #ff9f5b);"),
    ("title", "font-weight: 700;"),
    ("type", "color: light-dark(#e88845, #ff9f5b);"),
    ("variable", "color: light-dark(#444, #ccc);"),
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
    config.configure(&CAPTURES.map(|c| c.0));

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
            _ = write!(attr, "style=\"{}\"", CAPTURES[h.0].1);
        })
        .unwrap();
    html_renderer.lines().collect::<String>().trim().to_string()
}
