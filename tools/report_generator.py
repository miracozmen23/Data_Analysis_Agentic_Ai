from dataclasses import dataclass
from typing import List, Dict, Any, Tuple, Optional
import datetime as dt
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
)
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from tools.utils import clean_text
try:
    import pandas as _pd
except Exception:
    _pd = None

@dataclass
class ReportGenerator:
    llm: Any = None  

    @staticmethod
    def _register_ttf_fonts():
        registered = []

        try:
            import matplotlib.font_manager as fm
            try:
                mat_path = fm.findfont("DejaVu Sans", fallback_to_default=True)
            except TypeError:
                mat_path = fm.findfont("DejaVu Sans")
            if mat_path and os.path.exists(mat_path):
                name = os.path.splitext(os.path.basename(mat_path))[0]
                try:
                    if name not in pdfmetrics.getRegisteredFontNames():
                        pdfmetrics.registerFont(TTFont(name, mat_path))
                    if name not in registered:
                        registered.append(name)
                except Exception:
                    pass
        except Exception:
            pass

        candidates = [
            os.path.join(os.getcwd(), "fonts", "DejaVuSans.ttf"),
            os.path.join(os.getcwd(), "fonts", "DejaVuSans-Bold.ttf"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "C:\\Windows\\Fonts\\DejaVuSans.ttf",
            "C:\\Windows\\Fonts\\DejaVuSans-Bold.ttf",
            "C:\\Windows\\Fonts\\Arial.ttf",
        ]
        for path in candidates:
            try:
                if path and os.path.exists(path) and path.lower().endswith(".ttf"):
                    name = os.path.splitext(os.path.basename(path))[0]
                    if name not in pdfmetrics.getRegisteredFontNames():
                        pdfmetrics.registerFont(TTFont(name, path))
                    if name not in registered:
                        registered.append(name)
            except Exception:
                continue

        return registered

    def build_pdf(
        self,
        out_path: str,
        project_title: str,
        user_topic: str,
        csv_profile: Dict[str, Any],
        plot_paths: List[str],
        web_summaries: List[Tuple[str, str, str]],
        report_focus: Optional[str] = None,
        export_html: bool = False,
        anomaly_examples: Optional[Any] = None,  
    ) -> str:

        registered_fonts = []
        try:
            registered_fonts = self._register_ttf_fonts()
        except Exception:
            registered_fonts = []

        preferred_font = None
        for pref in ("DejaVuSans", "DejaVuSans-Bold", "NotoSans-Regular", "FreeSans", "Arial"):
            if pref in registered_fonts or pref in pdfmetrics.getRegisteredFontNames():
                preferred_font = pref
                break

        html_path = None
        if export_html:
            try:
                from weasyprint import HTML
                html_path = out_path.replace(".pdf", ".html")
                html_parts = []
                html_parts.append(f"<h1>{project_title}</h1>")
                html_parts.append(f"<p><small>{dt.datetime.now().strftime('%d %B %Y %H:%M')}</small></p>")
                html_parts.append(f"<h3>Konu: {user_topic}</h3>")
                if report_focus:
                    html_parts.append(f"<h4>Rapor Odak: {report_focus}</h4>")
                if csv_profile:
                    html_parts.append("<h2>Veri Özeti</h2>")
                    html_parts.append(f"<pre>{csv_profile}</pre>")
                if plot_paths:
                    for p in plot_paths:
                        html_parts.append(f'<img src="{p}" style="max-width:800px; width:100%;"/>')
                html_parts.append("<h2>Web Araştırma (Özetler)</h2>")
                for title, url, summ in web_summaries:
                    html_parts.append(f"<h3><a href='{url}'>{title}</a></h3>")
                    html_parts.append(f"<p>{summ or '(Özet üretilemedi)'}</p>")
                if anomaly_examples:
                    html_parts.append("<h2>Anomali Örnekleri</h2>")
                    html_parts.append("<pre>" + str(anomaly_examples) + "</pre>")

                with open(html_path, "w", encoding="utf-8") as fh:
                    fh.write("<html><body>" + "\n".join(html_parts) + "</body></html>")

                HTML(html_path).write_pdf(out_path)
                return out_path
            except Exception:
                pass  

        # ReportLab PDF üretim aşaması
        doc = SimpleDocTemplate(out_path, pagesize=A4, leftMargin=1.8*cm, rightMargin=1.8*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
        story = []

        styles = getSampleStyleSheet()
        base_font = preferred_font if preferred_font else styles["Normal"].fontName

        styles.add(ParagraphStyle(name="Section", fontSize=14, leading=18, spaceAfter=8, spaceBefore=8, textColor=colors.HexColor("#222222"), fontName=base_font))
        styles.add(ParagraphStyle(name="Small", fontSize=9, leading=12, textColor=colors.HexColor("#555555"), fontName=base_font))
        styles["Title"].fontName = base_font
        styles["Normal"].fontName = base_font

        # Başlık
        story.append(Paragraph(f"<b>{project_title}</b>", styles["Title"]))
        story.append(Paragraph(dt.datetime.now().strftime("%d %B %Y %H:%M"), styles["Small"]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"Konu: <b>{user_topic}</b>", styles["Normal"]))
        story.append(Spacer(1, 12))

        # Rapor odak (kısa)
        if report_focus:
            intro_map = {
                "enerji": "Bu rapor, enerji sektörü bağlamında analizler ve güncel bilgiler sunar.",
                "iot": "Bu rapor IoT verileri ve cihaz performansını inceler.",
                "perakende": "Bu rapor perakende satış verileri ve mevsimselliği inceler.",
            }
            intro_text = intro_map.get(report_focus, "")
            if intro_text:
                story.append(Paragraph("Rapor Odak", styles["Section"]))
                story.append(Paragraph(intro_text, styles["Normal"]))
                story.append(Spacer(1, 8))

        # CSV Özeti 
        story.append(Paragraph("Veri Analizi Özeti", styles["Section"]))
        keyvals = [
            ["Satir Sayisi", str(csv_profile.get("satir_sayisi", "-"))],
            ["Kolon Sayisi", str(csv_profile.get("kolon_sayisi", "-"))],
        ]
        tbl = Table(keyvals, hAlign="LEFT", colWidths=[4*cm, 10*cm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f0f0f0")),
            ("BOX", (0,0), (-1,-1), 0.25, colors.black),
            ("INNERGRID", (0,0), (-1,-1), 0.25, colors.black),
            ("ALIGN", (0,0), (-1,-1), "LEFT"),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 6))

        # Eksik ve anomali kısa özet
        miss = csv_profile.get("eksik_deger_sayimi", {})
        anoms = csv_profile.get("anomali_sayilari", {})
        if miss:
            story.append(Paragraph("Eksik Değerler", styles["Small"]))
            miss_items = list(miss.items())[:10]
            miss_tbl = Table([[k, str(v)] for k,v in miss_items], hAlign="LEFT", colWidths=[9*cm, 9*cm])
            miss_tbl.setStyle(TableStyle([("BOX",(0,0),(-1,-1),0.25,colors.black)]))
            story.append(miss_tbl)
            story.append(Spacer(1,6))
        if anoms:
            story.append(Paragraph("Anomali Sayıları (z>3)", styles["Small"]))
            an_items = list(anoms.items())[:10]
            an_tbl = Table([[k, str(v)] for k,v in an_items], hAlign="LEFT", colWidths=[9*cm,9*cm])
            an_tbl.setStyle(TableStyle([("BOX",(0,0),(-1,-1),0.25,colors.black)]))
            story.append(an_tbl)
            story.append(Spacer(1,8))

        # Grafikler
        if plot_paths:
            story.append(Paragraph("Grafikler", styles["Section"]))
            for p in plot_paths:
                try:
                    story.append(RLImage(p, width=16*cm, height=9*cm))
                    story.append(Spacer(1, 6))
                except Exception:
                    continue

        story.append(PageBreak())

        # Web araştırma özetleri
        story.append(Paragraph("Web Araştırması (Özet)", styles["Section"]))
        for title, url, summ in web_summaries:
            story.append(Paragraph(f"<b>{title}</b>", styles["Normal"]))
            story.append(Paragraph(clean_text(url), styles["Small"]))
            story.append(Spacer(1, 4))
            short_summ = (summ[:1500] + "...") if summ and len(summ) > 1500 else (summ or "(Özet üretilemedi)")
            story.append(Paragraph(short_summ, styles["Normal"]))
            story.append(Spacer(1, 8))

        # Anomali örnekleri 
        has_examples = False
        try:
            if anomaly_examples is None:
                has_examples = False
            elif _pd is not None and isinstance(anomaly_examples, _pd.DataFrame):
                has_examples = not anomaly_examples.empty
            elif isinstance(anomaly_examples, list):
                has_examples = len(anomaly_examples) > 0
            else:
                has_examples = bool(anomaly_examples)
        except Exception:
            has_examples = bool(anomaly_examples)

        if has_examples:
            story.append(PageBreak())
            story.append(Paragraph("Örnek Satırlar", styles["Section"]))

            rows = []
            headers = []
            df_examples = None
            if _pd is not None and isinstance(anomaly_examples, _pd.DataFrame):
                df_examples = anomaly_examples
            else:
                try:
                    if isinstance(anomaly_examples, list):
                        df_examples = _pd.DataFrame(anomaly_examples) if _pd is not None else None
                except Exception:
                    df_examples = None

            if df_examples is not None and not df_examples.empty:
                max_cols = min(6, len(df_examples.columns))
                headers = list(df_examples.columns[:max_cols])
                rows = [headers]
                for _, r in df_examples.head(10).iterrows():
                    row = [str(r[c]) for c in headers]
                    rows.append(row)
            else:
                try:
                    if isinstance(anomaly_examples, list) and anomaly_examples:
                        headers = list(anomaly_examples[0].keys())[:6]
                        rows = [headers]
                        for ex in anomaly_examples[:10]:
                            rows.append([str(ex.get(h, "")) for h in headers])
                except Exception:
                    rows = []

            if rows:
                a_tbl = Table(rows, hAlign="LEFT")
                a_tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f0f0f0")),
                    ("BOX", (0,0), (-1,-1), 0.25, colors.black),
                    ("INNERGRID", (0,0), (-1,-1), 0.25, colors.black),
                ]))
                story.append(a_tbl)
                story.append(Spacer(1, 8))

        doc.build(story)
        return out_path
