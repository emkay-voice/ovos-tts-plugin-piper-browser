"""ovos-tts-plugin-piper-browser: Piper voices made on the phone itself (issue #3).

On a device ovos-tts-plugin-piper runs Piper with onnxruntime and espeak-ng.
Neither installs in Pyodide, so this plugin hands the sentence to
web/piper.js in the same worker, which runs both as WebAssembly, and gets
a WAV back. Nothing leaves the phone except the one download of the voice
(from rhasspy's piper-voices on Hugging Face) the first time it is used.

Chosen like any TTS plugin (`tts.module`). Until the chosen voice has
downloaded, `tts.fallback_module` speaks (emkay_mobile/speech.py). Its config, as the device
plugin's: `voice` (a piper-voices name, e.g. "da_DK-talesyntese-medium");
without one, the voice for OVOS' language in VOICES below. The chosen voice
speaks its own language only: a sentence in another language (its speak
message's `lang`) gets that language's voice from VOICES.
"""
import html
import re

from ovos_plugin_manager.templates.tts import TTS
from ovos_utils import classproperty

PLUGIN = "ovos-tts-plugin-piper-browser"

#: one voice per language Emkay has intents for (medium quality, ~63 MB
#: each, where piper-voices has one); a language without one here falls
#: back to the TTS plugin in `tts.fallback_module`. English is Alan, the
#: voice OpenVoiceOS speaks with by default (its public Piper servers) and
#: Mycroft's own before it ("low" is its sample rate, 16 kHz; the
#: download is ~63 MB like the others)
VOICES = {
    "en-us": "en_GB-alan-low",
    "en-gb": "en_GB-alan-low",
    "da-dk": "da_DK-talesyntese-medium",
    "de-de": "de_DE-thorsten-medium",
    "es-es": "es_ES-davefx-medium",
    "fr-fr": "fr_FR-siwis-medium",
    "it-it": "it_IT-paola-medium",
    "nl-nl": "nl_NL-pim-medium",
    "pt-pt": "pt_PT-tugão-medium",
    "pt-br": "pt_BR-faber-medium",
    "ca-es": "ca_ES-upc_ona-medium",
    "eu-es": "eu_ES-antton-medium",
    "sv-se": "sv_SE-nst-medium",
    "nb-no": "no_NO-talesyntese-medium",
}


#: SSML's <prosody rate> as Piper's speed (its length_scale is divided by it):
#: "say … slowly" in Emkay Blocks (emkay-voice/blocks#3), or a percentage
RATES = {"x-slow": 0.6, "slow": 0.8, "medium": 1.0, "default": 1.0, "fast": 1.25, "x-fast": 1.5}


def ssml_speed(sentence: str):
    """The sentence without its markup, and the speed its <prosody rate> asks for (1.0: none)."""
    speed = 1.0
    found = re.search(r"""<prosody[^>]*\brate\s*=\s*["']([^"']+)["']""", sentence or "")
    if found:
        rate = found.group(1).strip().lower()
        if rate.endswith("%"):
            try:
                speed = float(rate[:-1]) / 100
            except ValueError:
                speed = 1.0
        else:
            speed = RATES.get(rate, 1.0)
    plain = html.unescape(re.sub(r"<[^>]*>", "", sentence or "")).replace("  ", " ").strip()
    return plain, max(0.3, min(3.0, speed))


def voice_for(lang: str):
    lang = (lang or "en-us").lower()
    return VOICES.get(lang) or next((v for k, v in VOICES.items() if k.split("-")[0] == lang.split("-")[0]), None)


#: the same language under two codes: piper-voices names Norwegian "no", OVOS "nb"
_SAME = {"nb": "no", "nn": "no"}


def voice_lang(voice: str) -> str:
    """The language a piper-voices voice speaks: "da_DK-talesyntese-medium" -> "da"."""
    short = (voice or "").split("_")[0].split("-")[0].lower()
    return _SAME.get(short, short)


class PiperBrowserTTS(TTS):
    """Piper in the page's worker (web/piper.js)."""

    def __init__(self, config=None, *args, **kwargs):
        # <prosody rate> is kept for get_tts (OVOS takes away the tags a TTS doesn't list)
        kwargs.setdefault("ssml_tags", ["speak", "prosody"])
        super().__init__(config=config, audio_ext="wav", *args, **kwargs)

    def chosen_voice(self, lang: str):
        """(voice, speaker) for a sentence in ``lang``. The voice chosen in the
        settings speaks its own language only: a sentence in another language
        (the language teacher's "dog" inside a Danish sentence) gets that
        language's voice, or the Danish voice would read the English word."""
        chosen = self.config.get("voice")
        if chosen and voice_lang(chosen) == voice_lang(lang):
            return chosen, int(self.config.get("speaker", 0))
        return voice_for(lang), 0

    def get_tts(self, sentence, wav_file, lang=None, voice=None):
        import js
        from pyodide.ffi import run_sync
        lang = lang or self.lang
        sentence, speed = ssml_speed(sentence)
        speaker = 0
        if not voice or voice == "default":
            voice, speaker = self.chosen_voice(lang)
        if not voice:
            raise ValueError(f"no Piper voice for {lang}")
        if not run_sync(js.emkayPiper.ready(voice)) and not self.config.get("wait_for_download"):
            # downloading now; speech.py lets tts.fallback_module say this one.
            # With "wait_for_download" (no network to fall back on, e.g.
            # Emkay's local only mode) synth() below waits for the voice.
            raise RuntimeError(f"the Piper voice {voice} is still downloading")
        data = run_sync(js.emkayPiper.synth(sentence, voice, speaker,
                                            speed * float(self.config.get("speed", 1.0))))
        with open(wav_file, "wb") as f:
            f.write(data.to_bytes())
        return wav_file, None   # no phonemes: speech.py makes visemes from the text

    @classproperty
    def available_languages(cls) -> set:
        return set(VOICES)
