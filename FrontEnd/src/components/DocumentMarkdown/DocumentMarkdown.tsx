import type { ReactNode } from "react";
import "./DocumentMarkdown.css";

// Markdown simples montado só com elementos React: nenhum HTML do texto é interpretado.
type Block =
  | { type: "heading"; level: number; text: string }
  | { type: "paragraph"; lines: string[] }
  | { type: "rule" }
  | { type: "code"; text: string }
  | { type: "quote"; label: string | null; lines: string[] }
  | { type: "list"; ordered: boolean; items: string[] }
  | { type: "checklist"; items: { done: boolean; text: string }[] };

const FENCE = /^\s*```/;
const HEADING = /^(#{1,3})\s+(.*)$/;
const RULE = /^\s*(-{3,}|\*{3,})\s*$/;
const CHECK = /^\s*[-*] \[([ xX])\]\s+(.*)$/;
const BULLET = /^\s*[-*]\s+(.*)$/;
const ORDERED = /^\s*\d+[.)]\s+(.*)$/;
const QUOTE = /^>\s?(.*)$/;
const ALERT = /^\[!([^\]]+)\]\s*(.*)$/;
const INLINE = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)/g;

function startsBlock(line: string) {
  return [FENCE, HEADING, RULE, BULLET, ORDERED, QUOTE].some((pattern) => pattern.test(line));
}

function parse(source: string): Block[] {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  const blocks: Block[] = [];
  let i = 0;
  const collect = (pattern: RegExp) => {
    const matches: RegExpMatchArray[] = [];
    let match: RegExpMatchArray | null;
    while (i < lines.length && (match = lines[i].match(pattern))) {
      matches.push(match);
      i++;
    }
    return matches;
  };

  while (i < lines.length) {
    const line = lines[i];
    const heading = line.match(HEADING);
    if (!line.trim()) {
      i++;
    } else if (FENCE.test(line)) {
      const code: string[] = [];
      for (i++; i < lines.length && !FENCE.test(lines[i]); i++) code.push(lines[i]);
      i++;
      blocks.push({ type: "code", text: code.join("\n") });
    } else if (heading) {
      blocks.push({ type: "heading", level: heading[1].length, text: heading[2] });
      i++;
    } else if (RULE.test(line)) {
      blocks.push({ type: "rule" });
      i++;
    } else if (CHECK.test(line)) {
      blocks.push({ type: "checklist", items: collect(CHECK).map((m) => ({ done: m[1] !== " ", text: m[2] })) });
    } else if (BULLET.test(line)) {
      blocks.push({ type: "list", ordered: false, items: collect(BULLET).map((m) => m[1]) });
    } else if (ORDERED.test(line)) {
      blocks.push({ type: "list", ordered: true, items: collect(ORDERED).map((m) => m[1]) });
    } else if (QUOTE.test(line)) {
      const quoted = collect(QUOTE).map((m) => m[1]);
      const alert = quoted[0].match(ALERT);
      if (alert) quoted[0] = alert[2];
      blocks.push({ type: "quote", label: alert ? alert[1] : null, lines: quoted.filter(Boolean) });
    } else {
      const paragraph: string[] = [];
      while (i < lines.length && lines[i].trim() && !startsBlock(lines[i])) paragraph.push(lines[i++]);
      blocks.push({ type: "paragraph", lines: paragraph });
    }
  }
  return blocks;
}

function inline(text: string): ReactNode[] {
  return text.split(INLINE).map((part, index) => {
    if (index % 2 === 0) return part;
    if (part.startsWith("**")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
    return <em key={index}>{part.slice(1, -1)}</em>;
  });
}

function lines(texts: string[]) {
  return texts.map((text, index) => <span key={index}>{index > 0 && <br />}{inline(text)}</span>);
}

function renderBlock(block: Block, key: number) {
  switch (block.type) {
    case "heading": {
      const Heading = (["h2", "h3", "h4"] as const)[block.level - 1];
      return <Heading key={key}>{inline(block.text)}</Heading>;
    }
    case "paragraph":
      return <p key={key}>{lines(block.lines)}</p>;
    case "rule":
      return <hr key={key} />;
    case "code":
      return <pre key={key}><code>{block.text}</code></pre>;
    case "quote":
      return block.label ? (
        <aside key={key} role="note" className="document-markdown__alert">
          <strong>{block.label}</strong>
          <p>{lines(block.lines)}</p>
        </aside>
      ) : (
        <blockquote key={key}>{lines(block.lines)}</blockquote>
      );
    case "list": {
      const List = block.ordered ? "ol" : "ul";
      return <List key={key}>{block.items.map((item, index) => <li key={index}>{inline(item)}</li>)}</List>;
    }
    case "checklist":
      return (
        <ul key={key} className="document-markdown__checklist">
          {block.items.map((item, index) => (
            <li key={index}>
              <label><input type="checkbox" checked={item.done} readOnly disabled /> {inline(item.text)}</label>
            </li>
          ))}
        </ul>
      );
  }
}

export function DocumentMarkdown({ source }: { source: string }) {
  return <div className="document-markdown">{parse(source).map(renderBlock)}</div>;
}
