"""Offline keyword search (BM25) over Offline-Ark's Markdown knowledge pages. No AI model needed."""
import math, os, re

WORD = re.compile(r"[a-zäöüßáéíóúñ0-9]+", re.I)


def tokens(text):
    return [t.lower() for t in WORD.findall(text)]


def split_sections(text, name):
    """Split a Markdown page into (page title, heading, body) sections."""
    title = name
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if m:
        t = re.search(r"^title:\s*(.+)$", m.group(1), re.M)
        if t:
            title = t.group(1).strip().strip("\"'")
        text = text[m.end():]
    out, head, buf = [], title, []
    for line in text.splitlines():
        h = re.match(r"#{1,3}\s+(.*)", line)
        if h:
            if "".join(buf).strip():
                out.append((title, head, "\n".join(buf).strip()))
            head, buf = h.group(1).strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        out.append((title, head, "\n".join(buf).strip()))
    return out


def load_sections(content_dir):
    sections = []
    for fn in sorted(os.listdir(content_dir)):
        if fn.endswith(".md") and not fn.startswith("_"):
            with open(os.path.join(content_dir, fn), encoding="utf-8") as f:
                for title, head, body in split_sections(f.read(), fn[:-3]):
                    sections.append({"file": fn, "page": title, "heading": head, "text": body})
    return sections


class Index:
    def __init__(self, sections, k1=1.5, b=0.75):
        self.sections, self.k1, self.b = sections, k1, b
        self.docs = [tokens(s["heading"] + " " + s["heading"] + " " + s["text"]) for s in sections]
        self.avg = (sum(map(len, self.docs)) / len(self.docs)) if self.docs else 0
        self.df = {}
        for d in self.docs:
            for t in set(d):
                self.df[t] = self.df.get(t, 0) + 1

    def search(self, query, k=3):
        q, n, scored = tokens(query), len(self.docs), []
        for i, d in enumerate(self.docs):
            score = 0.0
            for t in set(q):
                f = d.count(t)
                if not f:
                    continue
                idf = math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                score += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / (self.avg or 1)))
            if score > 0:
                scored.append((score, i))
        scored.sort(reverse=True)
        return [dict(self.sections[i], score=round(s, 3)) for s, i in scored[:k]]
