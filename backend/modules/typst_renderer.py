# typst_renderer.py - Publication-Grade Harvard Standard ATS 1-Page Resume Compiler in Typst
import json
import os
from urllib.parse import urlsplit

HAS_TYPST = False
try:
    import typst
    HAS_TYPST = True
except ImportError:
    HAS_TYPST = False


def _escape_typst(text: str) -> str:
    """Render untrusted text as a Typst string, outside markup parsing."""
    if not text:
        return ""
    return f"#text({_typst_string(text)})"


def _typst_string(text) -> str:
    safe = "".join(character if character.isprintable() else " " for character in str(text))
    return json.dumps(safe, ensure_ascii=False)


def _link(url: str, label: str) -> str:
    try:
        valid = urlsplit(url).scheme.lower() in {"http", "https", "mailto"}
    except ValueError:
        valid = False
    display = _escape_typst(label)
    return f"#link({_typst_string(url)})[{display}]" if valid else display


def _clean_display_url(url: str) -> str:
    '''Strips protocol, www, and trailing slashes for clean display.'''
    if not url:
        return ""
    u = url.replace("https://", "").replace("http://", "").rstrip("/")
    if u.startswith("www."):
        u = u[4:]
    return u


def _format_contact(contact: dict) -> str:
    '''Builds a clean, tight, single or double-row contact bar in standard Harvard style.'''
    loc = _escape_typst(contact.get("location", ""))
    email = contact.get("email", "")
    phone = _escape_typst(contact.get("phone", ""))
    linkedin = contact.get("linkedin", "")
    github = contact.get("github", "")
    portfolio = contact.get("portfolio", "")

    items = []
    if loc:
        items.append(loc)
    if email:
        items.append(_link(f"mailto:{email}", email))
    if phone:
        items.append(phone)
    if linkedin:
        items.append(_link(linkedin, _clean_display_url(linkedin)))
    if github:
        items.append(_link(github, _clean_display_url(github)))
    if portfolio:
        items.append(_link(portfolio, _clean_display_url(portfolio)))

    if len(items) > 4:
        r1 = "  |  ".join(items[:3])
        r2 = "  |  ".join(items[3:])
        return f"{r1} \\\n{r2}"
    return "  |  ".join(items)


def _format_skills(skills_raw) -> str:
    '''Formats technical skills into compact bold category lines.'''
    if isinstance(skills_raw, dict):
        lines = []
        for cat, items in list(skills_raw.items())[:4]:
            cat_name = cat.replace("_", " ").title()
            items_str = ", ".join(items) if isinstance(items, list) else str(items)
            lines.append(f"*{_escape_typst(cat_name)}:* {_escape_typst(items_str)}")
        return " \\\n".join(lines)
    elif isinstance(skills_raw, list):
        return _escape_typst(", ".join(skills_raw))
    return _escape_typst(str(skills_raw))


def _generate_typst_markup(data: dict, contact: dict, font_size: float = 9.4, margin_y: float = 0.30, margin_x: float = 0.35, list_spacing: float = 1.8, sec_gap: float = 3.0, stroke_w: float = 0.5) -> str:
    '''Generates crisp, optimal Harvard-format Typst markup with zero wasteful gaps.'''
    name = _escape_typst(contact.get("name", "").upper())
    target_role = _escape_typst(data.get("target_role", "").upper())
    contact_block = _format_contact(contact)

    # 1. Summary
    summary = data.get("summary", "").strip()
    summary_code = f'#section("Professional Summary")\n{_escape_typst(summary)}\n' if summary else ""

    # 2. Skills
    skills_str = _format_skills(data.get("skills", []))
    skills_code = f'#section("Technical Skills")\n{skills_str}\n' if skills_str else ""

    # 3. Professional Experience (Preserves full 3-4 bullets per job)
    exp_blocks = []
    for exp in data.get("experience", []):
        title = _escape_typst(exp.get("title", ""))
        comp = _escape_typst(exp.get("company", ""))
        dates = exp.get("dates", "")
        if not dates and "start" in exp and "end" in exp:
            dates = f"{exp['start']} – {exp['end']}"
        dates = _escape_typst(dates)
        bullets = exp.get("bullets", [])[:4]

        bullet_lines = [f"  - {_escape_typst(b)}" for b in bullets]
        b_rendered = "\n".join(bullet_lines)

        exp_blocks.append(f"""#grid(
  columns: (1fr, auto),
  align: (left + horizon, right + horizon),
  [#text(weight: "bold")[{title}] -- #text(style: "italic", fill: rgb("#111111"))[{comp}]],
  [#text(weight: "bold", style: "italic", size: {font_size - 0.5}pt)[{dates}]]
)
#v(1pt)
{b_rendered}""")
    exp_code = "\n#v(2.5pt)\n".join(exp_blocks)

    # 4. Key Projects
    proj_blocks = []
    for proj in data.get("projects", []):
        pname = _escape_typst(proj.get("name", ""))
        purl = proj.get("url", "")
        ptech = _escape_typst(proj.get("tech", ""))
        tech_badge = f' | #text(style: "italic", size: {font_size - 0.5}pt)[{ptech}]' if ptech else ""
        purl_code = f'#text(style: "italic", size: {font_size - 0.5}pt)[{_link(purl, _clean_display_url(purl))}]' if purl else ""
        pbullets = proj.get("bullets", [])[:2]
        pbullet_lines = [f"  - {_escape_typst(b)}" for b in pbullets]
        pb_rendered = "\n".join(pbullet_lines)

        proj_blocks.append(f"""#grid(
  columns: (1fr, auto),
  align: (left + horizon, right + horizon),
  [#text(weight: "bold")[{pname}]{tech_badge}],
  [{purl_code}]
)
#v(1pt)
{pb_rendered}""")
    proj_code = "\n#v(2.5pt)\n".join(proj_blocks)
    proj_sec = f'#section("Key Projects")\n{proj_code}\n' if proj_blocks else ""

    # 5. Education
    edu_blocks = []
    for edu in data.get("education", []):
        degree = _escape_typst(edu.get("degree", ""))
        inst = _escape_typst(edu.get("institution", ""))
        year = _escape_typst(edu.get("year", ""))
        notes = _escape_typst(edu.get("notes", ""))
        notes_str = f" -- *{notes}*" if notes else ""
        edu_blocks.append(f"""#grid(
  columns: (1fr, auto),
  align: (left + horizon, right + horizon),
  [#text(weight: "bold")[{inst}] \\ {degree}{notes_str}],
  [#text(weight: "bold", style: "italic", size: {font_size - 0.5}pt)[{year}]]
)""")
    edu_code = "\n".join(edu_blocks)
    edu_sec = f'#section("Education")\n{edu_code}\n' if edu_blocks else ""

    certs = data.get("certifications", [])
    certs_code = f'#section("Certifications")\n' + "\n".join([f"  - {_escape_typst(c)}" for c in certs]) + "\n" if certs else ""

    return f"""// Optimal Harvard Standard 1-Page ATS Resume (Times New Roman / Garamond)
#set page(
  paper: "us-letter",
  margin: (x: {margin_x}in, top: {margin_y}in, bottom: {margin_y}in)
)
#set text(
  font: ("Garamond", "Times New Roman", "Liberation Serif"),
  size: {font_size}pt,
  fill: rgb("#0a0a0a")
)
#set par(leading: 0.38em, justify: false)
#set list(marker: "•", body-indent: 4pt, spacing: {list_spacing}pt, tight: true)

#let section(title) = {{
  v({sec_gap}pt)
  text(weight: "bold", size: {font_size + 0.6}pt, tracking: 0.6pt)[#upper(title)]
  v(1.0pt)
  line(length: 100%, stroke: {stroke_w}pt + rgb("#111111"))
  v(1.8pt)
}}

#align(center)[
  #text(size: 15pt, weight: "bold", tracking: 0.6pt)[{name}]
  #v(2.0pt)
  #text(size: 9.6pt, weight: "bold", tracking: 0.8pt, fill: rgb("#1f2937"))[{target_role}]
  #v(2.0pt)
  #text(size: 8.5pt, fill: rgb("#222222"))[
    {contact_block}
  ]
]
#v(1.0pt)

{summary_code}
{skills_code}
#section("Professional Experience")
{exp_code}

{proj_sec}
{edu_sec}
{certs_code}
"""


def build_typst_pdf(data: dict, contact: dict, out_path: str, out_png: str = None) -> None:
    '''Compiles resume data to 1-page Harvard ATS PDF with adaptive budget fitting.'''
    if not HAS_TYPST:
        raise RuntimeError("Typst library is not installed.")

    dir_name = os.path.dirname(out_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)

    layouts = [
        {"font_size": 9.4, "margin_y": 0.30, "margin_x": 0.35, "list_spacing": 1.8, "sec_gap": 2.8, "stroke_w": 0.5},
        {"font_size": 9.0, "margin_y": 0.26, "margin_x": 0.32, "list_spacing": 1.5, "sec_gap": 2.4, "stroke_w": 0.5},
        {"font_size": 8.6, "margin_y": 0.22, "margin_x": 0.30, "list_spacing": 1.3, "sec_gap": 2.0, "stroke_w": 0.4},
    ]

    try:
        import pypdf
        has_pypdf = True
    except ImportError:
        has_pypdf = False

    for i, cfg in enumerate(layouts):
        typst_code = _generate_typst_markup(data, contact, **cfg)
        typst.compile(typst_code.encode("utf-8"), output=out_path)
        try:
            if has_pypdf:
                reader = pypdf.PdfReader(out_path)
                if len(reader.pages) == 1 or i == len(layouts) - 1:
                    if out_png:
                        png_data = typst.compile(typst_code.encode("utf-8"), format="png", ppi=200)
                        first_page = png_data[0] if isinstance(png_data, list) else png_data
                        with open(out_png, "wb") as f:
                            f.write(first_page)
                    return
            else:
                return
        except Exception:
            return
