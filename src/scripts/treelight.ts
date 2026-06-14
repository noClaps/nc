import { highlight } from "@klado/treelight";
import {
  definePlugin,
  InlineStyleAnnotation,
} from "@astrojs/starlight/expressive-code";

type Style = {
  color?: string;
  font_style?: "italic" | "normal" | "oblique";
  font_weight?: number;
};

const styles: Record<string, Style> = {
  attribute: { color: "#83d288" },
  boolean: { color: "#ff732e" },
  comment: { color: "#666" },
  constant: { color: "#99c7ff" },
  constructor: { color: "#ff9f5b" },
  emphasis: { font_style: "italic" },
  "emphasis.strong": { font_weight: 700 },
  enum: { color: "#ff9f5b" },
  function: { color: "#bf89ff" },
  keyword: { color: "#ff6b68" },
  label: { color: "#99c7ff" },
  link_text: { color: "#ff732e" },
  link_uri: { color: "#3984f2" },
  number: { color: "#ff732e" },
  operator: { color: "#aaa" },
  preproc: { color: "#ff6b68" },
  property: { color: "#83d288" },
  punctuation: { color: "#666" },
  "punctuation.bracket": { color: "#666" },
  "punctuation.delimiter": { color: "#666" },
  "punctuation.list_marker": { color: "#666" },
  string: { color: "#ff9f5b" },
  "string.escape": { color: "#aaa" },
  tag: { color: "#ff6b68" },
  "text.literal": { color: "#ff9f5b" },
  title: { font_weight: 700 },
  type: { color: "#ff9f5b" },
  variable: { color: "#ccc" },
};

export function pluginTreelight() {
  return definePlugin({
    name: "Treelight",
    hooks: {
      performSyntaxAnalysis: ({ codeBlock }) => {
        if (codeBlock.language !== "nc") return;
        const tokens = highlight(codeBlock.code, Object.keys(styles));

        for (const token of tokens) {
          codeBlock.getLine(token.line)?.addAnnotation(
            new InlineStyleAnnotation({
              inlineRange: {
                columnStart: token.columnStart,
                columnEnd: token.columnEnd,
              },
              color: styles[token.class]?.color,
              italic: styles[token.class]?.font_style === "italic",
              bold: (styles[token.class]?.font_weight ?? 400) > 400,
            }),
          );
        }
      },
    },
  });
}
