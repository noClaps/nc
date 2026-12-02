use std::{env, error::Error, fs, io::Write, process};

use tree_sitter_highlight::{HighlightConfiguration, Highlighter, HtmlRenderer};

const OPEN_TAG: &str = "<code class=\"language-nc\">";
const CLOSE_TAG: &str = "</code>";

/// Maps tree-sitter-nc highlight capture names to compact semantic CSS classes
/// styled in `static/style.css`.
const CAPTURES: [(&str, &str); 29] = [
    ("attribute", "hl-property"),
    ("boolean", "hl-literal"),
    ("character", "hl-literal"),
    ("comment", "hl-comment"),
    ("constant", "hl-constant"),
    ("constructor", "hl-constant"),
    ("emphasis", "hl-em"),
    ("emphasis.strong", "hl-strong"),
    ("enum", "hl-constant"),
    ("function", "hl-function"),
    ("keyword", "hl-keyword"),
    ("label", "hl-constant"),
    ("link_text", "hl-literal"),
    ("link_uri", "hl-constant"),
    ("number", "hl-literal"),
    ("operator", "hl-operator"),
    ("preproc", "hl-keyword"),
    ("property", "hl-property"),
    ("punctuation", "hl-punctuation"),
    ("punctuation.bracket", "hl-punctuation"),
    ("punctuation.delimiter", "hl-punctuation"),
    ("punctuation.list_marker", "hl-punctuation"),
    ("string", "hl-string"),
    ("string.escape", "hl-escape"),
    ("tag", "hl-keyword"),
    ("text.literal", "hl-string"),
    ("title", "hl-title"),
    ("type", "hl-type"),
    ("variable", "hl-variable"),
];

fn main() {
    if let Err(err) = run() {
        eprintln!("treelight error: {err}");
        process::exit(1);
    }
}

fn run() -> Result<(), Box<dyn Error>> {
    let mut config = HighlightConfiguration::new(
        tree_sitter_nc::LANGUAGE.into(),
        "nc",
        tree_sitter_nc::HIGHLIGHTS_QUERY,
        "",
        "",
    )?;
    config.configure(&CAPTURES.map(|c| c.0));

    let mut highlighter = Highlighter::new();

    for file in env::args().skip(1) {
        let html = fs::read_to_string(&file)
            .map_err(|e| format!("failed to read '{file}': {e}"))?;
        let out = highlight_html(&html, &config, &mut highlighter)?;
        if out != html {
            fs::write(&file, out)
                .map_err(|e| format!("failed to write '{file}': {e}"))?;
        }
    }

    Ok(())
}

fn highlight_html(
    html: &str,
    config: &HighlightConfiguration,
    highlighter: &mut Highlighter,
) -> Result<String, Box<dyn Error>> {
    let mut out = String::with_capacity(html.len());
    let mut rest = html;

    while let Some(start) = rest.find(OPEN_TAG) {
        out.push_str(&rest[..start]);
        let after_open = &rest[start + OPEN_TAG.len()..];
        let Some(end) = after_open.find(CLOSE_TAG) else {
            out.push_str(&rest[start..]);
            return Ok(out);
        };

        let raw_code = unescape_html(&after_open[..end]);
        out.push_str(OPEN_TAG);
        out.push_str(&highlight(&raw_code, config, highlighter)?);
        out.push_str(CLOSE_TAG);

        rest = &after_open[end + CLOSE_TAG.len()..];
    }

    out.push_str(rest);
    Ok(out)
}

fn unescape_html(input: &str) -> String {
    input
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&#34;", "\"")
        .replace("&#39;", "'")
        .replace("&#x27;", "'")
        .replace("&apos;", "'")
        .replace("&amp;", "&")
}

fn highlight(
    code: &str,
    config: &HighlightConfiguration,
    highlighter: &mut Highlighter,
) -> Result<String, Box<dyn Error>> {
    let highlights = highlighter.highlight(config, code.as_bytes(), None, |_| None)?;

    let mut html_renderer = HtmlRenderer::new();
    html_renderer.render(highlights, code.as_bytes(), &|h, attr| {
        _ = write!(attr, "class=\"{}\"", CAPTURES[h.0].1);
    })?;

    Ok(html_renderer
        .lines()
        .collect::<String>()
        .trim_end()
        .to_string())
}
