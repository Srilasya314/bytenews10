import os
from django.conf import settings
from nltk.tokenize import sent_tokenize
from gtts import gTTS
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.text_rank import TextRankSummarizer

def generate_summary(text, num_sentences=3):
    parser = PlaintextParser.from_string(text, Tokenizer("english"))
    summarizer = TextRankSummarizer()
    summary = summarizer(parser.document, num_sentences)
    # Join the selected sentences into a single string
    return ' '.join([str(sentence) for sentence in summary])

def text_to_speech(text, article_id):
    filename = f"audio/article_{article_id}.mp3"
    full_path = os.path.join(settings.MEDIA_ROOT, filename)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    gTTS(text=text, lang='en').save(full_path)
    return f"/media/{filename}"
