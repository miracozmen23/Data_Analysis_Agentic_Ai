# -*- coding: utf-8 -*-
import os
import io
import re
import time
import math
import textwrap
import datetime as dt
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import requests
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  
import matplotlib.pyplot as plt
from duckduckgo_search import DDGS
import streamlit as st

from tools.llm import LLMWrapper
from tools.csv_analyzer import CSVAnalyzer
from tools.web_scraper import WebScraper
from tools.report_generator import ReportGenerator
from tools.utils import ensure_dir, clean_text

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak
)
from reportlab.lib.units import cm

# Streamlit 
st.set_page_config(page_title="Data Analysis and Web Search Agent", layout="wide")
st.title("")
st.caption("CSV analizi + web araştırma + PDF rapor")

with st.sidebar:
    st.header("Ayarlar")
    summarizer_model = st.text_input(
        "HF Özetleme Modeli",
        value="sshleifer/distilbart-cnn-12-6",
        help="CPU'da çalışabilen hafif bir model."
    )
    min_text_len = st.number_input("Min içerik uzunluğu (karakter)", value=200, min_value=50, max_value=10000, step=50)
    min_title_len = st.number_input("Min başlık uzunluğu (karakter)", value=10, min_value=3, max_value=200, step=1)
    max_web_results = st.slider("Maks. web sonuç sayısı", 1, 10, 5)
    topic = st.text_input("Araştırma konusu/anahtar kelime", value="")
    generate_pdf = st.checkbox("PDF raporu üret", value=True)

uploaded = st.file_uploader("CSV dosyanızı yükleyin", type=["csv"]) 

if "state" not in st.session_state:
    st.session_state.state = {}
if "csv_profile" not in st.session_state:
    st.session_state.csv_profile = {}
if "plot_paths" not in st.session_state:
    st.session_state.plot_paths = []
if "web_summaries" not in st.session_state:
    st.session_state.web_summaries = []

col1, col2 = st.columns([1,1])

analyzer = CSVAnalyzer()
scraper = WebScraper()
scraper.domain_whitelist = None 
scraper.min_text_len = int(min_text_len)
scraper.min_title_len = int(min_title_len)

llm = LLMWrapper(summarizer_model=summarizer_model, device=None) 
reporter = ReportGenerator(llm=llm)

csv_profile: Dict[str, Any] = {}
plot_paths: List[str] = []
web_items: List[Dict[str, str]] = []
web_summaries: List[Tuple[str, str, str]] = []

with col1:
    st.subheader("1) Veri Analizi")
    if uploaded is not None:
        with st.spinner("CSV yükleniyor ve analiz ediliyor..."):
            analyzer.load(uploaded)
            # Anomali işaretleme 
            analyzer.mark_anomalies(z_thresh=3.0)
            csv_profile = analyzer.profile()
            plot_paths = analyzer.make_plots(max_cols=4)
        st.session_state.csv_profile = csv_profile
        st.session_state.plot_paths = plot_paths
        st.success("Analiz tamamlandı.")
        st.write("**Genel Bilgiler**")
        st.json({k: v for k, v in csv_profile.items() if k != "ornek_kayitlar" and k != "sayisal_ozet"})
        st.write("**Örnek Kayıtlar**")
        st.dataframe(pd.DataFrame(csv_profile.get("ornek_kayitlar", [])))
    else:
        st.info("Başlamak için bir CSV yükleyin.")

with col2:
    st.subheader("2) Web Araştırması")
    do_search = st.button("Web'de Ara ve Özetle")
    if do_search and topic:
        with st.spinner("Aranıyor..."):
            try:
                web_items = scraper.search(topic, max_results=max_web_results)
            except Exception as e:
                st.error(f"Arama hatası: {e}")
                web_items = []
        if not web_items:
            st.warning("Sonuç bulunamadı veya erişim sorunu yaşandı.")
        else:
            st.write("**Bulunan Kaynaklar**")
            st.table(pd.DataFrame(web_items))

            with st.spinner("İçerik çekiliyor ve özetleniyor..."):
                for it in web_items:
                    text = scraper.fetch_article_text(it["url"]) or ""
                    if not text:
                        # kalite sağlamayan kaynak atlandı
                        continue
                    summary = llm.summarize(text) if text else ""
                    web_summaries.append((it["title"], it["url"], summary))
            st.session_state.web_summaries = web_summaries
            st.success("Özetler hazır.")

            for title, url, summ in web_summaries:
                with st.expander(title):
                    st.caption(url)
                    st.write(summ or "(Özet üretilemedi)")

st.markdown("---")

if generate_pdf and uploaded is not None and (st.session_state.web_summaries or st.session_state.csv_profile):
    if st.button("📄 PDF Raporu Oluştur"):
        with st.spinner("PDF hazırlanıyor..."):
            ensure_dir("reports")
            out_path = os.path.join("reports", f"rapor_{int(time.time())}.pdf")
            _safe_web_summaries = []
            raw_ws = st.session_state.get("web_summaries", []) or []
            for item in raw_ws:
                try:
                    title, url, summary = item
                except Exception:
                    title = item.get("title", "")
                    url = item.get("url", "")
                    summary = item.get("summary", "") if isinstance(item, dict) else ""

                # eğer özet yoksa, hızlıca sayfadan kısa bir snippet çek
                if not summary:
                    try:
                        text_snip = scraper.fetch_article_text(url, max_chars=2000) or ""
                        summary = (text_snip[:800] + "...") if text_snip else "(Özet üretilemedi)"
                    except Exception:
                        summary = "(Özet üretilemedi)"
                _safe_web_summaries.append((title or "(Başlıksız)", url or "", summary))

            # Eğer hiçbir web ögesi yoksa 
            if not _safe_web_summaries:
                st.warning("PDF için web özetleri bulunamadı — PDF'e web özetleri eklenmeyecek.")

            final_path = reporter.build_pdf(
                out_path=out_path,
                project_title="Veri Analizi ve Web Araştırma Raporu",
                user_topic=topic,
                csv_profile=st.session_state.csv_profile or {},
                plot_paths=st.session_state.plot_paths or [],
                web_summaries=_safe_web_summaries,
                anomaly_examples=(analyzer.get_anomaly_examples(n=10) if analyzer and hasattr(analyzer, "get_anomaly_examples") else None),
            )

            with open(final_path, "rb") as f:
                st.download_button(
                    label="PDF Raporu İndir",
                    data=f.read(),
                    file_name=os.path.basename(final_path),
                    mime="application/pdf"
                )
            st.success("PDF hazır.")
else:
    st.caption("İpucu: PDF için önce CSV analizi ve/veya web özetlerini oluşturun.")
