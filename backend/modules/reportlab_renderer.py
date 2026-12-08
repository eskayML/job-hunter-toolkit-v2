# reportlab_renderer.py - Publication-Grade Times-Roman ATS Resume Fallback
import re
from html import escape
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.enums import TA_CENTER

_PAGE_W, _PAGE_H = letter
_MARGIN_X = 0.42 * inch
_MARGIN_Y = 0.32 * inch
_DARK = HexColor("#0a0a0a")
_RULE = HexColor("#111111")


def _clean_display_url(url: str) -> str:
    if not url:
        return ""
    u = url.replace("https://", "").replace("http://", "").rstrip("/")
    if u.startswith("www."):
        u = u[4:]
    return u


def _plain(text) -> str:
    return escape(str(text), quote=False)


def _bullet(text: str) -> str:
    return re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', _plain(text))


def _styles():
    base = dict(fontName="Times-Roman", fontSize=9.5, textColor=_DARK, leading=12.5, spaceAfter=2)
    return {
        "name": ParagraphStyle("name", fontName="Times-Bold", fontSize=17, textColor=_DARK, alignment=TA_CENTER, spaceAfter=4),
        "target_role": ParagraphStyle("target_role", fontName="Times-Bold", fontSize=10.5, textColor=_DARK, alignment=TA_CENTER, spaceBefore=2, spaceAfter=4),
        "contact": ParagraphStyle("contact", fontName="Times-Roman", fontSize=8.8, textColor=_DARK, alignment=TA_CENTER, spaceBefore=2, spaceAfter=4),
        "section": ParagraphStyle("section", fontName="Times-Bold", fontSize=10.4, textColor=_DARK, spaceBefore=4, spaceAfter=1, textTransform="uppercase"),
        "job_title": ParagraphStyle("job_title", fontName="Times-Bold", fontSize=9.5, textColor=_DARK, leading=12.5),
        "job_meta": ParagraphStyle("job_meta", fontName="Times-Italic", fontSize=9.0, textColor=_DARK, leading=12.5),
        "bullet": ParagraphStyle("bullet", **{**base, "leftIndent": 12, "bulletIndent": 4, "spaceAfter": 1}),
        "body": ParagraphStyle("body", **base),
    }


def build_reportlab_pdf(data: dict, contact: dict, out_path: str) -> None:
    '''Compiles resume using ReportLab fallback matching Times-Roman ATS standard.'''
    doc = SimpleDocTemplate(
        out_path,
        pagesize=letter,
        leftMargin=_MARGIN_X,
        rightMargin=_MARGIN_X,
        topMargin=_MARGIN_Y,
        bottomMargin=_MARGIN_Y,
    )
    st = _styles()
    story = []

    # Name & Target Role
    name = contact.get("name", "").upper()
    story.append(Paragraph(_plain(name), st["name"]))
    target_role = data.get("target_role", "").upper()
    story.append(Paragraph(_plain(target_role), st["target_role"]))

    # Contact line with clean display links
    row1_items = [p for p in [contact.get("location"), contact.get("email"), contact.get("phone"), _clean_display_url(contact.get("linkedin", ""))] if p]
    row2_items = [p for p in [_clean_display_url(contact.get("github", "")), _clean_display_url(contact.get("huggingface", "")), _clean_display_url(contact.get("portfolio", ""))] if p]
    row1 = "  |  ".join(map(_plain, row1_items))
    row2 = "  |  ".join(map(_plain, row2_items))
    story.append(Paragraph(f"{row1}<br/>{row2}" if row2 else row1, st["contact"]))

    def add_section(title: str):
        story.append(Paragraph(title, st["section"]))
        story.append(HRFlowable(width="100%", thickness=0.8, color=_RULE, spaceBefore=1, spaceAfter=3))

    # Summary
    if data.get("summary"):
        add_section("Professional Summary")
        story.append(Paragraph(_plain(data["summary"]), st["body"]))

    # Skills
    skills = data.get("skills", [])
    if skills:
        add_section("Technical Skills")
        if isinstance(skills, dict):
            for cat, items in list(skills.items())[:6]:
                cat_name = cat.replace("_", " ").title()
                items_str = ", ".join(items) if isinstance(items, list) else str(items)
                story.append(Paragraph(f"<b>{_plain(cat_name)}:</b> {_plain(items_str)}", st["body"]))
        else:
            skills_str = ", ".join(skills) if isinstance(skills, list) else str(skills)
            story.append(Paragraph(_plain(skills_str), st["body"]))

    # Experience
    experience = data.get("experience", [])
    if experience:
        add_section("Professional Experience")
        avail_w = _PAGE_W - 2 * _MARGIN_X
        for job in experience[:4]:
            t_str = f"<b>{_plain(job.get('title', ''))}</b> -- <i><b>{_plain(job.get('company', ''))}</b></i>"
            title_p = Paragraph(t_str, st["job_title"])
            dates = job.get("dates", f"{job.get('start', '')} – {job.get('end', '')}")
            dates_p = Paragraph(_plain(dates), st["job_meta"])

            tbl = Table([[title_p, dates_p]], colWidths=[avail_w * 0.72, avail_w * 0.28])
            tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(tbl)
            for bullet in job.get("bullets", [])[:3]:
                story.append(Paragraph(f"• {_bullet(bullet)}", st["bullet"]))
            story.append(Spacer(1, 2))

    # Projects
    projects = data.get("projects", [])
    if projects:
        add_section("Key Projects")
        avail_w = _PAGE_W - 2 * _MARGIN_X
        for p in projects[:2]:
            pname_p = Paragraph(f"<b>{_plain(p.get('name', ''))}</b>", st["job_title"])
            purl = p.get("url", "")
            purl_p = Paragraph(_plain(purl), st["job_meta"])
            tbl = Table([[pname_p, purl_p]], colWidths=[avail_w * 0.65, avail_w * 0.35])
            tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(tbl)
            for bullet in p.get("bullets", [])[:2]:
                story.append(Paragraph(f"• {_bullet(bullet)}", st["bullet"]))
            story.append(Spacer(1, 2))

    # Education
    education = data.get("education", [])
    if education:
        add_section("Education")
        avail_w = _PAGE_W - 2 * _MARGIN_X
        for edu in education:
            inst = f"<b>{_plain(edu.get('institution', ''))}</b><br/>{_plain(edu.get('degree', ''))}"
            if edu.get("notes"):
                inst += f" — <b>{_plain(edu['notes'])}</b>"
            inst_p = Paragraph(inst, st["body"])
            year_p = Paragraph(_plain(edu.get("year", "")), st["job_meta"])
            tbl = Table([[inst_p, year_p]], colWidths=[avail_w * 0.75, avail_w * 0.25])
            tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(tbl)

    certifications = data.get("certifications", [])
    if certifications:
        add_section("Certifications")
        for certification in certifications:
            story.append(Paragraph(f"• {_bullet(certification)}", st["bullet"]))

    doc.build(story)
