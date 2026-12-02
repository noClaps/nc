use std::{env, fs, io::Write};

use tree_sitter_highlight::{HighlightConfiguration, Highlighter, HtmlRenderer};

const OPEN_TAG: &str = "<code class=\"language-nc\">";
const CLOSE_TAG: &str = "</code>";

fn main() {
    let mut config = HighlightConfiguration::new(
        tree_sitter_nc::LANGUAGE.into(),
        "nc",
        tree_sitter_nc::HIGHLIGHTS_QUERY,
        "",
        "",
    )
    .unwrap();
    config.configure(&CAPTURES.map(|c| c.0));

    let mut highlighter = Highlighter::new();

    for file in env::args().skip(1) {
        let html = fs::read_to_string(&file).unwrap();
        let out = highlight_html(&html, &config, &mut highlighter);
        fs::write(&file, out).unwrap();
    }
}

fn highlight_html(
    html: &str,
    config: &HighlightConfiguration,
    highlighter: &mut Highlighter,
) -> String {
    let mut out = String::with_capacity(html.len());
    let mut rest = html;

    while let Some(start) = rest.find(OPEN_TAG) {
        out.push_str(&rest[..start]);
        let after_open = &rest[start + OPEN_TAG.len()..];
        let Some(end) = after_open.find(CLOSE_TAG) else {
            out.push_str(&rest[start..]);
            return out;
        };

        let raw_code = unescape_html(&after_open[..end]);
        out.push_str(OPEN_TAG);
        out.push_str(&highlight(&raw_code, config, highlighter));
        out.push_str(CLOSE_TAG);

        rest = &after_open[end + CLOSE_TAG.len()..];
    }

    out.push_str(rest);
    out
}

fn unescape_html(input: &str) -> String {
    input
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#34;", "\"")
        .replace("&#39;", "'")
        .replace("&apos;", "'")
        .replace("&amp;", "&")
}

const CAPTURES: [(&str, &str); 29] = [
    ("attribute", "color: light-dark(#3b8c42, #83d288);"),
    ("boolean", "color: light-dark(#d95816, #ff7e3d);"),
    ("character", "color: light-dark(#d95816, #ff7e3d);"),
    ("comment", "color: light-dark(#6b7c85, #788d96); font-style: italic;"),
    ("constant", "color: light-dark(#2e6fd9, #99c7ff);"),
    ("constructor", "color: light-dark(#c76720, #ff9f5b);"),
    ("emphasis", "font-style: italic;"),
    ("emphasis.strong", "font-weight: bold;"),
    ("enum", "color: light-dark(#c76720, #ff9f5b);"),
    ("function", "color: light-dark(#7c43c7, #bf89ff);"),
    ("keyword", "color: light-dark(#d63f3c, #ff6b68);"),
    ("label", "color: light-dark(#2e6fd9, #99c7ff);"),
    ("link_text", "color: light-dark(#d95816, #ff7e3d);"),
    ("link_uri", "color: light-dark(#2568cf, #66a3ff);"),
    ("number", "color: light-dark(#d95816, #ff7e3d);"),
    ("operator", "color: light-dark(#425259, #9fb2ba);"),
    ("preproc", "color: light-dark(#d63f3c, #ff6b68);"),
    ("property", "color: light-dark(#3b8c42, #83d288);"),
    ("punctuation", "color: light-dark(#5c6e76, #81969f);"),
    ("punctuation.bracket", "color: light-dark(#5c6e76, #81969f);"),
    ("punctuation.delimiter", "color: light-dark(#5c6e76, #81969f);"),
    ("punctuation.list_marker", "color: light-dark(#5c6e76, #81969f);"),
    ("string", "color: light-dark(#b85d19, #ff9f5b);"),
    ("string.escape", "color: light-dark(#425259, #9fb2ba);"),
    ("tag", "color: light-dark(#d63f3c, #ff6b68);"),
    ("text.literal", "color: light-dark(#b85d19, #ff9f5b);"),
    ("title", "font-weight: 700;"),
    ("type", "color: light-dark(#b85d19, #ff9f5b);"),
    ("variable", "color: light-dark(#243136, #d4e0e4);"),
];

fn highlight(
    code: &str,
    config: &HighlightConfiguration,
    highlighter: &mut Highlighter,
) -> String {
    let highlights = highlighter
        .highlight(config, code.as_bytes(), None, |_| None)
        .unwrap();

    let mut html_renderer = HtmlRenderer::new();
    html_renderer
        .render(highlights, code.as_bytes(), &|h, attr| {
            _ = write!(attr, "style=\"{}\"", CAPTURES[h.0].1);
        })
        .unwrap();
    html_renderer.lines().collect::<String>().trim_end().to_string()
}
