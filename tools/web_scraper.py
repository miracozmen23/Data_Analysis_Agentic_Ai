from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
import wikipedia
from urllib.parse import urlparse
from tools.utils import clean_text

try:
    from langdetect import detect as lang_detect
    LANGDETECT_AVAILABLE = True
except Exception:
    LANGDETECT_AVAILABLE = False

@dataclass
class WebScraper:
    headers: Dict[str, str] = field(default_factory=lambda: {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0 Safari/537.36"
        )
    })
    timeout: int = 12

    # kalite ayarları
    domain_whitelist: Optional[List[str]] = None
    domain_blacklist: Optional[List[str]] = None
    min_text_len: int = 200
    min_title_len: int = 10

    # dil kontrol 
    _turkish_stopwords = {"ve","bir","bu","ile","veya","da","de","için","olarak","gibi","ama","iletişim"}

    def _domain_allowed(self, url: str) -> bool:
        try:
            host = urlparse(url).netloc.lower()
            if self.domain_whitelist:
                return any(wh.lower() in host for wh in self.domain_whitelist)
            if self.domain_blacklist:
                return not any(bl.lower() in host for bl in self.domain_blacklist)
            return True
        except Exception:
            return False

    def _quality_check(self, title: str, text: str) -> bool:
        if not title or len(title.strip()) < max(3, self.min_title_len):
            return False
        if not text or len(text.strip()) < max(50, self.min_text_len):
            return False
        if title.strip() and text.strip() and title.strip() in text.strip() and len(text.strip()) < (self.min_text_len * 2):
            return False
        return True

    def _looks_turkish_heuristic(self, text: str, min_ratio: float = 0.002) -> bool:
        if not text:
            return False
        words = [w.strip(".,!?:;()[]\"'").lower() for w in text.split() if w]
        if not words:
            return False
        hits = sum(1 for w in words if w in self._turkish_stopwords)
        return (hits / len(words)) >= min_ratio

    def _is_turkish(self, text: str) -> bool:
        if not text:
            return False
        if LANGDETECT_AVAILABLE:
            try:
                lang = lang_detect(text[:2000])  
                return lang == "tr"
            except Exception:
                return self._looks_turkish_heuristic(text)
        else:
            return self._looks_turkish_heuristic(text)

    # DuckDuckGo arama (temel)
    def search_duckduckgo(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        try:
            with DDGS() as ddgs:
                results = ddgs.text(query, region="tr-tr", safesearch="moderate", max_results=max_results)
                out = []
                for r in results:
                    title = r.get("title") or ""
                    href = r.get("href") or r.get("url") or ""
                    if not href:
                        continue
                    if not self._domain_allowed(href):
                        continue
                    out.append({"title": title, "url": href})
                return out
        except Exception as e:
            print(f"DuckDuckGo hatası: {e}")
            return []

    # Wikipedia fallback 
    def search_wikipedia(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        results = []
        try:
            wikipedia.set_lang("tr")
            titles = wikipedia.search(query, results=max_results)
            for t in titles:
                try:
                    page = wikipedia.page(t)
                    url = page.url
                    if not self._domain_allowed(url):
                        continue
                    results.append({"title": page.title, "url": url})
                except Exception:
                    continue
        except Exception as e:
            print(f"Wikipedia hatası: {e}")
        return results

    # İçerik çekme + kalite kontrol 
    def fetch_article_text(self, url: str, max_chars: int = 8000) -> str:
        if not self._domain_allowed(url):
            return ""
        try:
            r = requests.get(url, headers=self.headers, timeout=self.timeout)
            r.raise_for_status()
        except Exception:
            return ""
        soup = BeautifulSoup(r.text, "lxml")
        for bad in soup(["script", "style", "noscript", "header", "footer", "svg", "form", "nav", "aside"]):
            bad.decompose()
        title_tag = soup.find("title")
        title = clean_text(title_tag.get_text()) if title_tag else ""
        parts = [t.get_text(" ", strip=True) for t in soup.find_all(["p", "h1", "h2", "li"])]
        text = clean_text(" ".join(parts))
        if not text:
            return ""
        text = text[:max_chars]
        if not self._quality_check(title, text):
            return ""
        return text

    # türkçe öncelikli sonuç seçimi 
    def search(self, query: str, max_results: int = 5, prefer_tr_domains: bool = True) -> List[Dict[str, str]]:
        """
        Adımlar:
          1) Normal DDG araması (region='tr-tr')
          2) .tr içeren URL'leri önceliklendir
          3) Eğer yeterli Türkçe sonuç yoksa, sonuçların içeriğini çekip dil filtresi uygula
          4) Hâlâ yetmezse query'ye 'site:.tr' ekleyerek tekrar dene
        """
        # temel arama
        results = self.search_duckduckgo(query, max_results=max_results*2)  
        if not results:
            return self.search_wikipedia(query, max_results=max_results)

        # .tr domainlerini önceliklendir
        tr_hits = [r for r in results if ".tr" in (r["url"] or "").lower()]
        non_tr = [r for r in results if r not in tr_hits]

        selected: List[Dict[str, str]] = []
        # ilk önce .tr olanlardan ekle
        for r in tr_hits:
            if len(selected) >= max_results:
                break
            selected.append(r)

        if len(selected) < max_results:
            for r in non_tr:
                if len(selected) >= max_results:
                    break
                host = urlparse(r["url"]).netloc.lower()
                if "tr.wikipedia.org" in host:
                    selected.append(r)
            for r in non_tr:
                if len(selected) >= max_results:
                    break
                if r in selected:
                    continue
                try:
                    text = self.fetch_article_text(r["url"], max_chars=3000)
                except Exception:
                    text = ""
                if not text:
                    continue
                if self._is_turkish(text):
                    selected.append(r)

        if len(selected) < max_results:
            augmented_query = f"{query} site:.tr"
            try:
                aug_results = self.search_duckduckgo(augmented_query, max_results=max_results)
                for r in aug_results:
                    if len(selected) >= max_results:
                        break
                    text = self.fetch_article_text(r["url"], max_chars=2000)
                    if text and self._is_turkish(text):
                        selected.append(r)
            except Exception:
                pass

        return selected[:max_results]
