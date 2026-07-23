from dataclasses import dataclass, field
from typing import Any, Optional, List
from transformers import pipeline
from tools.utils import clean_text

@dataclass
class LLMWrapper:
    summarizer_model: str = "sshleifer/distilbart-cnn-12-6"
    device: Optional[int] = None  
    _summarizer: Any = field(default=None, init=False, repr=False)

    def _ensure_summarizer(self):
        if self._summarizer is None:
            self._summarizer = pipeline(
                task="summarization",
                model=self.summarizer_model,
                tokenizer=self.summarizer_model,
                device=self.device if self.device is not None else None,
            )

    def summarize(self, text: str, min_len: int = 60, max_len: int = 200) -> str:
        text = clean_text(text)
        if not text:
            return ""
        self._ensure_summarizer()
        chunks = self._split_for_summarization(text)
        partial_summaries = []
        for ch in chunks:
            try:
                out = self._summarizer(ch, min_length=min_len, max_length=max_len, truncation=True)
                partial_summaries.append(out[0]["summary_text"])  
            except Exception as e:
                partial_summaries.append("")
        merged = " ".join([s for s in partial_summaries if s])
        if len(chunks) > 1:
            try:
                out = self._summarizer(merged, min_length=60, max_length=160, truncation=True)
                merged = out[0]["summary_text"]  
            except Exception:
                pass
        return clean_text(merged)

    @staticmethod
    def _split_for_summarization(text: str, max_tokens: int = 900) -> List[str]:
        chunks = []
        words = text.split()
        buf = []
        count = 0
        for w in words:
            buf.append(w)
            count += 1
            if count >= max_tokens:
                chunks.append(" ".join(buf))
                buf = []
                count = 0
        if buf:
            chunks.append(" ".join(buf))
        return chunks
