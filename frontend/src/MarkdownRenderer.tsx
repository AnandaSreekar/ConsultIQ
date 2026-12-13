import React from 'react';
import './markdown.css';

type Props = { source?: string };

function safeHref(value: string) {
  try {
    const url = new URL(value, window.location.origin);
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : undefined;
  } catch {
    return undefined;
  }
}

function inline(source: string): React.ReactNode[] {
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^\)]+\)|https?:\/\/[^\s<]+)/g;
  const pieces = source.split(pattern);
  return pieces.filter(Boolean).map((piece, index) => {
    if (piece.startsWith('**') && piece.endsWith('**')) return <strong key={index}>{piece.slice(2, -2)}</strong>;
    if (piece.startsWith('`') && piece.endsWith('`')) return <code key={index}>{piece.slice(1, -1)}</code>;
    const markdownLink = piece.match(/^\[([^\]]+)\]\(([^\)]+)\)$/);
    const href = markdownLink ? safeHref(markdownLink[2]) : safeHref(piece);
    if (href) return <a key={index} href={href} target="_blank" rel="noreferrer">{markdownLink?.[1] ?? piece}</a>;
    return <React.Fragment key={index}>{piece}</React.Fragment>;
  });
}

function isTableSeparator(line: string) {
  return /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
}

function cells(line: string) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(cell => cell.trim());
}

export function MarkdownRenderer({ source = '' }: Props) {
  const lines = source.replace(/\r\n/g, '\n').split('\n');
  const blocks: React.ReactNode[] = [];
  let index = 0;
  let paragraph: string[] = [];
  const flushParagraph = () => { if (paragraph.length) { blocks.push(<p key={`p-${index}`}>{inline(paragraph.join(' '))}</p>); paragraph = []; } };
  while (index < lines.length) {
    const line = lines[index];
    if (/^\s*```/.test(line)) {
      flushParagraph(); const language = line.trim().slice(3).trim(); const code: string[] = []; index += 1; while (index < lines.length && !/^\s*```/.test(lines[index])) { code.push(lines[index]); index += 1; } blocks.push(<pre key={`code-${index}`}><code data-language={language || undefined}>{code.join('\n')}</code></pre>); index += 1; continue;
    }
    const tableNext = lines[index + 1];
    if (line.includes('|') && tableNext && isTableSeparator(tableNext)) {
      flushParagraph(); const header = cells(line); const rows: string[][] = []; index += 2; while (index < lines.length && lines[index].includes('|') && lines[index].trim()) { rows.push(cells(lines[index])); index += 1; } blocks.push(<div className="markdown-table" key={`table-${index}`}><table><thead><tr>{header.map((cell, cellIndex) => <th key={cellIndex}>{inline(cell)}</th>)}</tr></thead><tbody>{rows.map((row, rowIndex) => <tr key={rowIndex}>{header.map((_, cellIndex) => <td key={cellIndex}>{inline(row[cellIndex] ?? '')}</td>)}</tr>)}</tbody></table></div>); continue;
    }
    const heading = line.match(/^\s*(#{1,6})\s+(.+)$/);
    if (heading) { flushParagraph(); const Tag = `h${heading[1].length}` as React.ElementType; blocks.push(<Tag key={`h-${index}`}>{inline(heading[2])}</Tag>); index += 1; continue; }
    if (/^\s*[-*+]\s+/.test(line)) { flushParagraph(); const items: string[] = []; while (index < lines.length && /^\s*[-*+]\s+/.test(lines[index])) { items.push(lines[index].replace(/^\s*[-*+]\s+/, '')); index += 1; } blocks.push(<ul key={`ul-${index}`}>{items.map((item, itemIndex) => <li key={itemIndex}>{inline(item)}</li>)}</ul>); continue; }
    if (/^\s*\d+[.)]\s+/.test(line)) { flushParagraph(); const items: string[] = []; while (index < lines.length && /^\s*\d+[.)]\s+/.test(lines[index])) { items.push(lines[index].replace(/^\s*\d+[.)]\s+/, '')); index += 1; } blocks.push(<ol key={`ol-${index}`}>{items.map((item, itemIndex) => <li key={itemIndex}>{inline(item)}</li>)}</ol>); continue; }
    if (!line.trim()) { flushParagraph(); index += 1; continue; }
    paragraph.push(line.trim()); index += 1;
  }
  flushParagraph();
  return <div className="markdown-response">{blocks.length ? blocks : <p className="muted">No response content.</p>}</div>;
}
